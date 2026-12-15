import os
from pathlib import Path
import subprocess
import tempfile
import unittest


SCRIPTS = Path(__file__).resolve().parent


class DispatchTests(unittest.TestCase):
    def test_inputs_must_be_paired(self):
        cases = [
            ("", "", 0),
            ("", "0", 0),
            ("example/project", "123", 0),
            ("example/project", "", 1),
            ("", "123", 1),
            ("example/project", "1.5", 1),
        ]
        for repo, pr_number, expected in cases:
            with self.subTest(repo=repo, pr_number=pr_number):
                run = subprocess.run(
                    ["bash", SCRIPTS / "validate-dispatch.sh"],
                    env={"PATH": os.defpath, "TARGET_REPOSITORY": repo, "PR_NUMBER": pr_number},
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(run.returncode, expected, run.stdout + run.stderr)
                if expected:
                    self.assertIn("Provide both a repository and a positive PR number", run.stdout)


class ProtectedTests(unittest.TestCase):
    def run_protected(self, mode, *, routes='{"example":true}', hours="48", writes="false"):
        with tempfile.TemporaryDirectory() as scratch:
            engine = Path(scratch) / "python3"
            engine.write_text(
                """#!/usr/bin/env bash
set -euo pipefail
[[ ! -v PRIVATE_ROUTES && "$2" == --registry && "$4" == --recent-hours ]]
[[ $(< "$3") == '{"example":true}' && "$5" == "$RECENT_HOURS" ]]
if [[ "$APPLY_WRITES" == true ]]; then
  [[ "$#" == 6 && "$6" == --write ]]
else
  [[ "$#" == 5 ]]
fi
case "$MODE" in
  unavailable) echo "Warning: Skipped unavailable repository PRIVATE_FIXTURE" ;;
  failed) echo "PRIVATE_FIXTURE" >&2; exit 2 ;;
  success) echo "Result: PRIVATE_FIXTURE" ;;
esac
""",
                encoding="utf-8",
            )
            engine.chmod(0o700)
            run = subprocess.run(
                ["bash", SCRIPTS / "reconcile-protected.sh"],
                env={
                    "PATH": f"{scratch}:{os.defpath}",
                    "TMPDIR": scratch,
                    "MODE": mode,
                    "PRIVATE_ROUTES": routes,
                    "RECENT_HOURS": hours,
                    "APPLY_WRITES": writes,
                },
                capture_output=True,
                text=True,
            )
            self.assertEqual(list(Path(scratch).iterdir()), [engine])
            output = run.stdout + run.stderr
            self.assertNotIn("PRIVATE_FIXTURE", output)
            self.assertNotIn(routes or '{"example":true}', output)
            return run.returncode, output

    def test_success_reports_count_with_or_without_write_flag(self):
        for writes in ("false", "true"):
            with self.subTest(writes=writes):
                code, output = self.run_protected("success", writes=writes)
                self.assertEqual(code, 0, output)
                self.assertIn("processed 1 merged pull request", output)

    def test_failures_are_distinguished_without_printing_details(self):
        for mode, message in [
            ("failed", "command failed"),
            ("unavailable", "configured repository is unavailable"),
        ]:
            with self.subTest(mode=mode):
                code, output = self.run_protected(mode)
                self.assertEqual(code, 1, output)
                self.assertIn(message, output)

    def test_absent_registry_and_invalid_lookback(self):
        code, output = self.run_protected("failed", routes="")
        self.assertEqual(code, 0, output)
        self.assertIn("No protected repository routes configured", output)
        code, output = self.run_protected("failed", hours="169")
        self.assertEqual(code, 1, output)
        self.assertIn("expects a lookback from 1 to 168 hours", output)
