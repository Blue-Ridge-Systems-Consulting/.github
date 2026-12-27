#!/usr/bin/env bash
set -euo pipefail

if [[ -z "$PRIVATE_ROUTES" && -z "${PRIVATE_ADDITIONS:-}" ]]; then
  echo "No protected repository routes configured."
  exit 0
fi
if ! [[ "$RECENT_HOURS" =~ ^[1-9][0-9]{0,2}$ ]] || (( RECENT_HOURS > 168 )); then
  echo "::error::Protected Project Sync expects a lookback from 1 to 168 hours."
  exit 1
fi
umask 077
route_work=$(mktemp -d)
trap 'rm -r -- "$route_work"' EXIT
args=()
if [[ -n "$PRIVATE_ROUTES" ]]; then
  printf '%s\n' "$PRIVATE_ROUTES" > "$route_work/routes.json"
  args+=(--registry "$route_work/routes.json")
fi
if [[ -n "${PRIVATE_ADDITIONS:-}" ]]; then
  printf '%s\n' "$PRIVATE_ADDITIONS" > "$route_work/additions.json"
  args+=(--protected-additions "$route_work/additions.json")
fi
unset PRIVATE_ROUTES PRIVATE_ADDITIONS
args+=(--recent-hours "$RECENT_HOURS")
if [[ "$APPLY_WRITES" == "true" ]]; then
  args+=(--write)
fi
if ! python3 .github/project-sync/project_sync.py "${args[@]}" > "$route_work/report" 2>&1; then
  echo "::error::Protected Project Sync command failed. Reproduce the dry run from an authenticated workstation."
  exit 1
fi
if grep -q '^Warning: Skipped unavailable repository ' "$route_work/report"; then
  echo "::error::A configured repository is unavailable to Protected Project Sync. Review the protected registry and repository access."
  exit 1
fi
processed=$(grep -c '^Result: ' "$route_work/report" || true)
echo "Protected Project Sync processed $processed merged pull request route(s)."
