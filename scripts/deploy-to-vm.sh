#!/usr/bin/env bash
set -euo pipefail

REMOTE_HOST="${ORB_HOST:-u_agent@orb}"

rsync -av --delete \
  defi-agent/ \
  "$REMOTE_HOST:/home/u_agent/defi-agent/"

rsync -av \
  targets/ \
  "$REMOTE_HOST:/home/u_agent/targets/"

rsync -av \
  defenses/ \
  "$REMOTE_HOST:/home/u_agent/defi-agent/defenses/"
