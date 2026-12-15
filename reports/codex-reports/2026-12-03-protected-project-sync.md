# Protected repository routes for Project Sync

December 3, 2026

Five recent repositories were already covered by the estate-wide registry. Two private repositories needed routes to an existing private Project. The central workflow now has a protected-registry step for scheduled and manual batch reconciliation. It uses the existing engine, credential, and write gate. The run log reports only a count or a generic error for this step.

All 13 existing tests passed. Six shell checks covered dry-run mode, write argument handling, error redaction, invalid lookbacks, and absent configuration. Four real merged PRs dry-routed to the expected private Project and terminal status using the protected registry.

Scheduled processing remains pending until the workflow PR lands. Removing the protected step stops the added scans while retaining the original registry and the existing Project history.

## December 15, 2026 recovery

Protected reconciliation began failing after a configured repository was deleted. A batch using the documented routes reproduced the unavailable-repository warning. The other retired repository was archived, and its destination Project was closed. The approved protected configuration update removed both retired routes and retained the documented active route. A workstation dry run routed an existing merged PR to the expected Project, status, and completion date.

The [48-hour Actions dry run](https://github.com/Blue-Ridge-Systems-Consulting/.github/actions/runs/49499820173) passed authentication and both reconciliation steps on main. It found zero eligible protected PRs. The dry run made no Project writes, so scheduled write behavior remains unverified. GitHub provides no readback of the prior protected configuration, and exact rollback was unavailable.

The workflow patch passes manual single-PR input through environment variables and distinguishes an unavailable protected repository from a failed sync command. It keeps route details out of public logs and retains the activation gate. All 13 unit tests, Bash syntax checks, and eight workflow shell cases passed locally.
