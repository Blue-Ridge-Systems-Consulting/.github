# Protected repository routes for Project Sync

December 3, 2026

Five recent repositories were already covered by the estate-wide registry. Two private repositories needed routes to an existing private Project. The central workflow now has a protected-registry step for scheduled and manual batch reconciliation. It uses the existing engine, credential, and write gate. The run log reports only a count or a generic error for this step.

All 13 existing tests passed. Six shell checks covered dry-run mode, write argument handling, error redaction, invalid lookbacks, and absent configuration. Four real merged PRs dry-routed to the expected private Project and terminal status using the protected registry.

Scheduled processing remains pending until the workflow PR lands. Removing the protected step stops the added scans while retaining the original registry and the existing Project history.
