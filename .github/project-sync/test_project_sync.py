#!/usr/bin/env python3
import importlib.util
import sys
import unittest
from unittest.mock import Mock, patch
import subprocess
from pathlib import Path


MODULE_PATH = Path(__file__).with_name("project_sync.py")
SPEC = importlib.util.spec_from_file_location("project_sync", MODULE_PATH)
SYNC = importlib.util.module_from_spec(SPEC)
assert SPEC.loader
sys.modules[SPEC.name] = SYNC
SPEC.loader.exec_module(SYNC)


def registry():
    return {
        "repository_owners": ["owensreo", "Blue-Ridge-Systems-Consulting"],
        "explicit_overrides": {},
        "projects": [
            {
                "key": "cloudflare",
                "owner": "owensreo",
                "number": 30,
                "repositories": ["owensreo/cloudflare-zero-trust-policy"],
                "labels": ["cloudflare"],
                "keywords": ["workers"],
                "paths": ["terraform/"],
            },
            {
                "key": "operations",
                "owner": "owensreo",
                "number": 24,
                "repositories": ["Blue-Ridge-Systems-Consulting/.github"],
                "labels": ["operations"],
                "keywords": ["project sync"],
                "paths": [".github/project-sync/"],
            },
        ],
    }


def pr(repo="Blue-Ridge-Systems-Consulting/.github", body="", labels=None):
    return {
        "repository_url": f"https://api.github.com/repos/{repo}",
        "body": body,
        "title": "Generic maintenance",
        "labels": labels or [],
    }


class ProtectedRouteTests(unittest.TestCase):
    def setUp(self):
        self.public = SYNC.load_registry(MODULE_PATH.with_name("routes.json"))
        self.protected = dict(self.public, projects=[])
        self.repo = "Blue-Ridge-Systems-Consulting/private-example"
        self.additions = {self.repo: "nexus-operations"}

    def test_existing_project_and_private_routes_are_preserved(self):
        previous = dict(self.public["projects"][0], repositories=["owensreo/private-fixture"])
        self.protected["projects"].append(previous)
        for _ in range(2):
            SYNC.add_protected_routes(self.protected, self.public, self.additions)
        self.assertEqual(SYNC.configured_repositories(self.protected),
                         [self.repo, "owensreo/private-fixture"])
        self.assertNotIn(self.repo, SYNC.configured_repositories(self.public))
        route = SYNC.route_pr(pr(self.repo, labels=[{"name": "arm64"}]), self.protected)
        self.assertEqual(route.signal, "repository")
        self.assertEqual(SYNC.project_identity(route.project), ("owensreo", 24))

    def test_duplicate_and_conflicting_destinations(self):
        SYNC.add_protected_routes(self.protected, self.public, self.additions)
        self.assertEqual(len(self.protected["projects"]), 1)
        with self.assertRaises(ValueError):
            SYNC.add_protected_routes(self.protected, self.public, {self.repo: "nexus-arm"})
        self.assertEqual(SYNC.configured_repositories(self.protected), [self.repo])

    def test_invalid_and_public_routes_fail_closed(self):
        for additions in ({}, [], {"outside/fixture": "nexus-operations"},
                          {self.repo: "unknown"}, {self.repo: None},
                          {"Blue-Ridge-Systems-Consulting/.github": "nexus-operations"}):
            with self.subTest(additions=additions), self.assertRaises(ValueError):
                SYNC.add_protected_routes(self.protected, self.public, additions)

    def test_other_repositories_do_not_inherit_public_routing_signals(self):
        SYNC.add_protected_routes(self.protected, self.public, self.additions)
        result = SYNC.route_pr(pr("owensreo/other"), self.protected, changed_paths=["scripts/setup.sh"])
        self.assertIsNone(result.project)

    def test_conflicting_override_is_rejected(self):
        self.protected["explicit_overrides"] = {self.repo: "owensreo#23"}
        with self.assertRaises(ValueError):
            SYNC.add_protected_routes(self.protected, self.public, self.additions)

    def test_conflicting_membership_prevents_writes(self):
        self.protected["projects"].append(dict(self.public["projects"][0], repositories=[]))
        SYNC.add_protected_routes(self.protected, self.public, self.additions)
        item = dict(pr(self.repo), number=1, merged_at="2026-12-27T04:58:56Z")
        client = Mock()
        with patch.object(SYNC, "fetch_linked_issues", return_value=[]), \
                patch.object(SYNC, "inventory_project_memberships", return_value=({}, [("owensreo", 2)], [])), \
                patch.object(SYNC, "fetch_changed_paths", return_value=[]):
            with self.assertRaises(SYNC.ApiError):
                SYNC.process_pr(client, self.protected, item, dry_run=False)
        client.api.assert_not_called()


class ReadRetryTests(unittest.TestCase):
    failure = subprocess.CompletedProcess([], 1, '[0]', 'gh: Server Error (HTTP 500)')

    @patch.object(SYNC.time, 'sleep')
    @patch.object(SYNC.subprocess, 'run')
    def test_retry_discards_partial_pages(self, run, sleep):
        run.side_effect = [self.failure, self.failure, subprocess.CompletedProcess([], 0, '[1][2]', '')]
        self.assertEqual(SYNC.GitHub().api('repos/a/b/pulls/26/files', paginate=True), [1, 2])
        self.assertEqual([c.args[0] for c in sleep.call_args_list], [1, 2])

    @patch.object(SYNC.time, 'sleep')
    def test_exhaustion_and_nonretryable_requests(self, sleep):
        for kwargs, result, attempts in [
            ({}, self.failure, 3),
            ({'method': 'PATCH'}, self.failure, 1),
            ({'body': {}}, self.failure, 1),
            ({}, subprocess.CompletedProcess([], 1, '', 'gh: Forbidden (HTTP 403)'), 1),
        ]:
            with self.subTest(kwargs=kwargs), patch.object(SYNC.subprocess, 'run', return_value=result) as run:
                with self.assertRaises(SYNC.ApiError):
                    SYNC.GitHub().api('example', **kwargs)
                self.assertEqual(run.call_count, attempts)


class ProjectCacheTests(unittest.TestCase):
    def test_project_reads_reused_until_destination_mutates(self):
        client = SYNC.GitHub()
        a = "users/owensreo/projectsV2/3/items?per_page=100"
        b = "users/owensreo/projectsV2/4/items?per_page=100"
        reply = subprocess.CompletedProcess([], 0, stdout="[]", stderr="")
        with patch.object(SYNC.subprocess, "run", return_value=reply) as run:
            client.api(a, paginate=True)
            client.api(b, paginate=True)
            client.api(a, paginate=True)
            self.assertEqual(run.call_count, 2)
            client.api("users/owensreo/projectsV2/3/items", method="POST", body={})
            client.api(b, paginate=True)
            client.api(a, paginate=True)
            self.assertEqual(run.call_count, 4)


class RoutingTests(unittest.TestCase):
    def test_existing_membership_wins(self):
        result = SYNC.route_pr(pr(), registry(), membership_projects=[("owensreo", 30)])
        self.assertEqual(result.project["key"], "cloudflare")
        self.assertEqual(result.signal, "existing-project-membership")

    def test_explicit_override_wins_over_repository(self):
        item = pr(body="Project-Sync-Project: owensreo#30")
        result = SYNC.route_pr(item, registry())
        self.assertEqual(result.project["key"], "cloudflare")
        self.assertEqual(result.signal, "explicit-override")

    def test_full_repository_mapping(self):
        result = SYNC.route_pr(pr(), registry())
        self.assertEqual(result.project["key"], "operations")
        self.assertEqual(result.signal, "repository")

    def test_owner_is_part_of_repository_identity(self):
        result = SYNC.route_pr(pr("owensreo/.github"), registry())
        self.assertIsNone(result.project)
        self.assertEqual(result.signal, "routing-review")

    def test_ambiguous_labels_require_review(self):
        data = registry()
        data["projects"][1]["labels"].append("cloudflare")
        result = SYNC.route_pr(pr("owensreo/unmapped", labels=[{"name": "cloudflare"}]), data)
        self.assertIsNone(result.project)
        self.assertEqual(set(result.candidates), {"cloudflare", "operations"})

    def test_container_repository_is_configured_for_fanout(self):
        data = registry()
        data["fanout_repositories"] = ["owensreo/blue-ridge-nexus-containers"]
        self.assertIn("owensreo/blue-ridge-nexus-containers", data["fanout_repositories"])


class IdempotencyTests(unittest.TestCase):
    def test_existing_pr_node_is_reused(self):
        pull = {"node_id": "PR_node", "html_url": "https://github.com/o/r/pull/1", "title": "Work"}
        items = [{"node_id": "ITEM", "content": {"node_id": "PR_node", "title": "Work"}}]
        self.assertEqual(SYNC.find_existing_item(items, pull, []), items[0])

    def test_unique_title_fallback_is_reused(self):
        pull = {"node_id": "PR_node", "html_url": "https://github.com/o/r/pull/1", "title": "Work"}
        items = [{"node_id": "ITEM", "content_type": "DraftIssue", "content": {"node_id": "OTHER", "title": " work "}}]
        self.assertEqual(SYNC.find_existing_item(items, pull, []), items[0])

    def test_same_title_other_pull_request_is_not_reused(self):
        pull = {"node_id": "PR_A", "html_url": "https://github.com/o/a/pull/1", "title": "Brand README"}
        items = [{"content_type": "PullRequest", "content": {"node_id": "PR_B", "title": "Brand README"}}]
        self.assertIsNone(SYNC.find_existing_item(items, pull, []))

    def test_duplicate_titles_are_not_guessed(self):
        pull = {"node_id": "PR_node", "html_url": "https://github.com/o/r/pull/1", "title": "Work"}
        items = [
            {"node_id": "A", "content_type": "DraftIssue", "content": {"node_id": "A1", "title": "Work"}},
            {"node_id": "B", "content_type": "DraftIssue", "content": {"node_id": "B1", "title": "Work"}},
        ]
        self.assertIsNone(SYNC.find_existing_item(items, pull, []))


class FetchTests(unittest.TestCase):
    def test_archived_repositories_are_not_scanned(self):
        class ArchivedClient:
            def api(self, path, **kwargs):
                if path.count("/") != 2:
                    raise AssertionError("Archived PRs must not be scanned")
                return {"archived": True}
        since = SYNC.dt.datetime(2026, 10, 18, tzinfo=SYNC.dt.timezone.utc)
        pulls, warnings = SYNC.fetch_recent_prs(ArchivedClient(), registry(), since)
        self.assertEqual(pulls, [])
        self.assertEqual(len(warnings), 2)
        self.assertTrue(all("Skipped archived repository" in w for w in warnings))

    def test_fetch_uses_configured_repositories_and_skips_missing_results(self):
        class FakeClient:
            def __init__(self):
                self.paths = []

            def api(self, path, **kwargs):
                self.paths.append(path)
                if path.count("/") == 2:
                    return {"archived": False}
                if path == "repos/Blue-Ridge-Systems-Consulting/.github/pulls?state=closed&sort=updated&direction=desc&per_page=100&page=1":
                    raise SYNC.ApiError("GitHub API GET ... failed: HTTP 404")
                if path == "repos/owensreo/cloudflare-zero-trust-policy/pulls?state=closed&sort=updated&direction=desc&per_page=100&page=1":
                    return [
                        {
                            "number": 9,
                            "merged_at": "2026-10-18T05:00:00Z",
                            "html_url": "https://github.com/owensreo/cloudflare-zero-trust-policy/pull/9",
                        }
                    ]
                raise AssertionError(f"unexpected API path: {path}")

        client = FakeClient()
        since = SYNC.dt.datetime(2026, 10, 18, 4, tzinfo=SYNC.dt.timezone.utc)
        pulls, warnings = SYNC.fetch_recent_prs(client, registry(), since)

        self.assertEqual([pull["number"] for pull in pulls], [9])
        self.assertEqual(len(warnings), 1)
        self.assertTrue(any("repos/Blue-Ridge-Systems-Consulting/.github/pulls?" in path for path in client.paths))
        self.assertTrue(any("repos/owensreo/cloudflare-zero-trust-policy/pulls?" in path for path in client.paths))

    def test_fetch_finds_recent_merge_on_second_page(self):
        since = SYNC.dt.datetime(2026, 10, 18, 4, tzinfo=SYNC.dt.timezone.utc)
        repository = "example/project"
        first_page = [{"updated_at": "2026-10-18T06:00:00Z"}] * SYNC.PR_PAGE_SIZE
        merged = {
            "number": 9,
            "merged_at": "2026-10-18T04:30:00Z",
            "updated_at": "2026-10-18T04:30:00Z",
            "html_url": "https://github.com/example/project/pull/9",
        }
        client = Mock()
        client.api.side_effect = [{"archived": False}, first_page, [merged]]

        pulls, warnings = SYNC.fetch_recent_prs(
            client, {"projects": [{"repositories": [repository]}]}, since
        )

        self.assertEqual([pull["number"] for pull in pulls], [9])
        self.assertEqual(warnings, [])
        self.assertTrue(client.api.call_args.args[0].endswith("&page=2"))
        self.assertEqual(client.api.call_count, 3)

    def test_full_page_older_than_cutoff_stops_pagination(self):
        client = Mock()
        client.api.return_value = [{"updated_at": "2026-10-18T03:59:59Z"}] * SYNC.PR_PAGE_SIZE
        since = SYNC.dt.datetime(2026, 10, 18, 4, tzinfo=SYNC.dt.timezone.utc)

        SYNC.recent_closed_prs(client, "example/project", since)

        client.api.assert_called_once()

    def test_pagination_bound_fails_instead_of_silently_truncating(self):
        client = Mock()
        client.api.return_value = [{"updated_at": "2026-10-18T04:00:00Z"}] * SYNC.PR_PAGE_SIZE
        since = SYNC.dt.datetime(2026, 10, 18, 4, tzinfo=SYNC.dt.timezone.utc)

        with patch.object(SYNC, "MAX_PR_PAGES", 2):
            with self.assertRaisesRegex(SYNC.ApiError, "page limit reached"):
                SYNC.recent_closed_prs(client, "example/project", since)

        self.assertEqual(client.api.call_count, 2)


if __name__ == "__main__":
    unittest.main()
