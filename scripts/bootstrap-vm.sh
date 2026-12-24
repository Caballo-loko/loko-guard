#!/usr/bin/env bash
set -euo pipefail

if [[ "$(whoami)" == "root" ]]; then
  echo "Run this script as the u_agent user." >&2
  exit 1
fi

mkdir -p "$HOME/lab/defi-agent" "$HOME/lab/evm" "$HOME/lab/sol" "$HOME/.config/loko-guard"
chmod 700 "$HOME/.config/loko-guard"
