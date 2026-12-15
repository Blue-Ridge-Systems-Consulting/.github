#!/usr/bin/env bash
set -euo pipefail

repository=${TARGET_REPOSITORY:-}
pr_number=${PR_NUMBER:-0}
if [[ -z "$repository" && "$pr_number" == 0 ]]; then
  exit 0
fi
if [[ -z "$repository" || ! "$pr_number" =~ ^[1-9][0-9]*$ ]]; then
  echo "::error::Provide both a repository and a positive PR number for single-PR sync, or leave both blank for batch sync."
  exit 1
fi
