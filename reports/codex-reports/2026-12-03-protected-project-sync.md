# Protected repository routes for Project Sync

December 3, 2026

Five recent repositories were already covered by the estate-wide registry. Two private repositories needed routes to an existing private Project. The central workflow now has a protected-registry step for scheduled and manual batch reconciliation. It uses the existing engine, credential, and write gate. The run log reports only a count or a generic error for this step.

All 13 existing tests passed. Six shell checks covered dry-run mode, write argument handling, error redaction, invalid lookbacks, and absent configuration. Four real merged PRs dry-routed to the expected private Project and terminal status using the protected registry.

Scheduled processing remains pending until the workflow PR lands. Removing the protected step stops the added scans while retaining the original registry and the existing Project history.

## December 15, 2026 recovery

Protected reconciliation began failing after a configured repository was deleted. A batch using the documented routes reproduced the unavailable-repository warning. The other retired repository was archived, and its destination Project was closed. The approved protected configuration update removed both retired routes and retained the documented active route. A workstation dry run routed an existing merged PR to the expected Project, status, and completion date.

The [48-hour Actions dry run](https://github.com/Blue-Ridge-Systems-Consulting/.github/actions/runs/49499820173) passed authentication and both reconciliation steps on main. It found zero eligible protected PRs. The dry run made no Project writes, so scheduled write behavior remains unverified. GitHub provides no readback of the prior protected configuration, and exact rollback was unavailable.

The workflow patch passes manual single-PR input through environment variables and distinguishes an unavailable protected repository from a failed sync command. It keeps route details out of public logs and retains the activation gate. All 13 unit tests, Bash syntax checks, and eight workflow shell cases passed locally.

## December 15, 2026 reliability follow-up

A 26-hour 28-minute gap between scheduled starts exceeded the prior 24-hour lookback. Public and protected scheduled reconciliation now share a 48-hour setting. In workstation dry runs with the candidate code, the public scan returned 9 results in 114 seconds with 182 GitHub CLI calls at 24 hours, and 11 results in 113 seconds with 184 calls at 48 hours. The documented protected route returned no eligible PRs in either window and took two calls per run. These measurements exclude writes and represent a single comparison.

Manual dispatch now rejects a missing repository or PR number before authentication. Both checkout steps use a full-SHA pin for v7.0.1 and its Node.js 24 runtime. Discovery stops after reaching the cutoff or exhausting the result list. Ten full pages without reaching the cutoff cause a visible error before that registry writes.

All 20 local tests passed, including dispatch pairing, protected log redaction and cleanup, page-two discovery, the time cutoff, and the page limit. The change is submitted for review through the default branch protections. Scheduled write behavior is pending deployment and verification.

## Retry transient Project Sync reads without replaying writes · December 16, 2026

Scheduled run 49825354284 failed on an HTTP 500 while reading a PR diff. A subsequent read returned all six files. Retry bodyless GETs on HTTP 500, 502, 503 or 504 twice with one and two second delays. Preserve errors after exhaustion. All 22 unit tests and shell syntax checks passed, including partial pagination, permission denial and write exclusion.

Revert through a reviewed commit if validation regresses. No fleet rollout is included.

## Executive summary for protected repository onboarding · December 27, 2026

The proposed change lets Project Sync add a private repository to an existing Project without replacing its protected registry. Nexus Operations #24 already covers Raspberry Pi 5 and fleet maintenance. An exact repository match routed the merged provisioning PR to that destination in a read-only test.

The existing workflow reads the additional mapping only during protected reconciliation. It checks the original routes and overrides before discovery, and refuses a conflicting Project membership before writing the affected PR. It retains the existing token, write gate and 48-hour window.

All 29 local tests passed, including redaction, idempotency and conflict handling. Bash syntax, ShellCheck and YAML checks passed. Live Project membership is unverified because the workstation token lacks Project read access. The workflow requires review and merge before scheduled adoption. Reverting the change restores the previous routing behavior.
