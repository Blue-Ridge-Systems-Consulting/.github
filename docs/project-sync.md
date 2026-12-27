# Blue Ridge Project Sync

Blue Ridge Project Sync centrally maintains existing GitHub Projects v2 for merged pull requests in both supported repository-owner scopes:

- `owensreo/*`
- `Blue-Ridge-Systems-Consulting/*`

Project ownership is independent of repository ownership. The live 2026-09-26 inventory found 31 open Projects owned by `owensreo` and no Projects owned by `Blue-Ridge-Systems-Consulting`; the registry therefore preserves the existing user-owned Projects and can support organization-owned destinations later without moving or recreating anything.

## Live status

Project Sync is deployed and enabled. Activation PR [#3](https://github.com/Blue-Ridge-Systems-Consulting/.github/pull/3) merged on 2026-09-26 and the tracked activation flag is `true` on `main`.

The first authenticated write-mode Actions run, [36221849895](https://github.com/Blue-Ridge-Systems-Consulting/.github/actions/runs/36221849895), completed successfully. It processed the merged activation PR itself, routed `Blue-Ridge-Systems-Consulting/.github#3` to `owensreo` Project #24, Nexus Operations, assigned `owensreo`, set `Completed`, and recorded `2026-09-26` as the completion date. This confirms the deployed secret, cross-scope routing, native assignment, Project update, and date-update path.

## Lifecycle

The central workflow polls recently merged pull requests from repositories listed in the routing registry. Add each new repository to the best-fit Project in the registry to include it in scheduled scans. It rejects open PRs and closed-unmerged PRs. For each merged PR it:

1. Searches configured destination Projects for the PR and linked issues.
2. Routes by existing membership, explicit override, exact `OWNER/REPOSITORY`, linked-issue membership, labels, changed paths, then title/body keywords.
3. Stops with `routing-review` if the result is ambiguous.
4. Reuses an existing item when its content, references, or unique normalized title match.
5. Otherwise adds the first linked closing issue, or the merged PR when no issue is linked.
6. Uses native issue/PR assignment for `owensreo`.
7. Resolves the live configured completed Status option by name.
8. Writes the actual merge date to the first matching existing configured date field.

The registry is `.github/project-sync/routes.json`. It stores stable owner, project number, titles, repository mappings, routing signals, and field/option names. Live numeric/node IDs are discovered on every run.

Repository routes that must stay private use a separate version 1 registry stored as the `BLUE_RIDGE_PROJECT_SYNC_PRIVATE_ROUTES` Actions secret. Each registry owns its configured repository and Project scope. The same workflow reconciles the protected registry in scheduled runs and manual batch runs with the same lookback and write gate. The protected run prints a count or a generic error. Use an authenticated workstation for diagnostics and exact-PR catch-up, since workflow dispatch inputs and detailed logs can expose private identifiers.

To add a private repository to an existing Project without replacing the protected registry, use the optional `BLUE_RIDGE_PROJECT_SYNC_ADDITIONS` Actions secret. Its JSON object maps exact repository names to Project keys from the tracked registry. For example, a synthetic entry is `{"owensreo/private-example":"nexus-operations"}`. Keep the actual mapping outside Git. The protected step extends its registry in memory and scans each repository once. It rejects conflicting routes, overrides and discovered memberships. A new destination gets only the specified repositories and no fallback signals.

Review the protected result after the first scheduled run. Verify the destination item directly using a Project-authorized account. If a PR falls outside the 48-hour window, use the protected batch procedure below. Revert the loader and workflow input together to disable the additions while retaining prior routes.

### November 2026 repository onboarding

Five recently created repositories were missing from scheduled discovery. The routing update adds each to an existing Project.

| Project | Repository |
| --- | --- |
| Nexus Central #9 | `owensreo/blue-ridge-nexus-app` |
| Ray Owens Resume #12 | `Blue-Ridge-Systems-Consulting/ray-owens-resume` |
| Blue Ridge AI Chat #20 | `Blue-Ridge-Systems-Consulting/blue-ridge-ai` |
| Nexus Operations #24 | `owensreo/blue-ridge-os-mac` |
| Website Analytics #27 | `Blue-Ridge-Systems-Consulting/blue-ridge-analytics` |

All 13 Project Sync tests passed. Local dry runs using four real merged PRs confirmed their destinations. The resume repository had no merged PR, so its route was checked directly. Dry runs for Nexus Central and Blue Ridge AI Chat reported no configured matching completion-date field.

Scheduled coverage begins after the routing change lands on `main`. At validation time, 35 previously merged PRs were outside the 24-hour scheduled window and would require a separate reconciliation.

## Authentication

GitHub's current user-owned Projects REST endpoints do not accept GitHub App user tokens, GitHub App installation tokens, or fine-grained personal access tokens. Because every currently relevant Project is user-owned, configure a dedicated classic token as the repository Actions secret `BLUE_RIDGE_PROJECT_SYNC_TOKEN`.

Required classic scopes for the current private cross-scope inventory:

- `project` — read and update user-owned Projects v2.
- `repo` — read merged PRs/issues in private repositories and assign their native issue/PR records.

Do not reuse an interactive admin token. Do not grant `admin:org`, `workflow`, package, delete, or other unrelated scopes. If the Projects are later moved or new destinations are created under the organization, a GitHub App with organization Projects write and repository Issues/Pull requests write can be evaluated for those organization-owned destinations; it cannot replace the classic token while user-owned Projects remain in scope.

## Safe rollout

Writes are fail-closed behind both controls:

- Actions secret `BLUE_RIDGE_PROJECT_SYNC_TOKEN`
- tracked `.github/project-sync/activation.json` with `scheduled_writes_enabled: true`

Manual dispatch defaults to dry-run. Keep the activation file absent or set its value to `false` while reviewing dry-run routing. Then select one merged PR, dispatch with `write=true`, verify the assignment/status/date, and dispatch the same PR again to prove `update-existing` instead of duplicate creation. Enabling or disabling scheduled writes is a normal reviewed PR change.

The schedule runs at minutes 17 and 47 and searches the prior 48 hours in both registries. GitHub may delay scheduled runs, and idempotent lookup makes repeated scans safe. For a manual batch, leave both the repository and PR number blank. For a single PR, supply both.

The job has a 30-minute limit and caches Project item and field reads within each batch. Item writes invalidate only the destination item cache; consistency retries refresh the inventory. Title-only matching is limited to draft cards, so distinct PRs with identical titles keep separate records.

Discovery reads closed PRs in descending update order and stops at the end of the results or the lookback cutoff. If ten full pages of 100 results per repository still leave the window unscanned, the batch fails with a discovery-limit error. An unavailable public repository produces a warning. An unavailable protected repository fails reconciliation with a redacted error.

## Local validation

With an authenticated `gh` CLI:

```bash
python3 -m unittest discover -s .github/project-sync -p 'test_*.py'
python3 .github/project-sync/project_sync.py --repository OWNER/REPOSITORY --pr NUMBER
python3 .github/project-sync/project_sync.py --recent-hours 48
```

Omit `--write` for every dry-run. A write requires explicit `--write` and appropriately scoped authentication.

## Exceptions

- Archived repositories remain inventoried but are not scheduled rollout targets.
- Projects 31 and 32 represent `lawyerdr-bit/DL`, outside the two requested repository-owner scopes, and are excluded.
- Repositories without a confident route are reported for routing review.
- A Project without a configured existing date field still receives assignment and Status during a write, but reports the missing date field for schema review; the engine does not create redundant fields automatically.

For a bounded catch-up, dispatch with no repository/PR, select `recent_hours` (1–168), and leave `write=false` first to inspect routing. After review, the same inputs with `write=true` use the existing activation and token gates. Ambiguous routes remain reported for routing review. Repositories outside the registry still require a confident destination mapping.
