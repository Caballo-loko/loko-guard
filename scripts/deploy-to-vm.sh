#!/usr/bin/env bash
set -euo pipefail

REMOTE_HOST="${ORB_HOST:-u_agent@orb}"
REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

deploy_tree() {
  local source="$1"
  local destination="$2"

  COPYFILE_DISABLE=1 tar -C "$REPO_ROOT/$source" \
    --no-xattrs \
    --exclude='.venv' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='chroma-data' \
    --exclude='*.jsonl' \
    -cf - . |
    ssh "$REMOTE_HOST" "mkdir -p '$destination' && tar -xf - -C '$destination'"
}

deploy_tree "defi-agent" "/home/u_agent/defi-agent"
deploy_tree "targets" "/home/u_agent/targets"
deploy_tree "defenses" "/home/u_agent/defi-agent/defenses"
deploy_tree "scripts" "/home/u_agent/scripts"
