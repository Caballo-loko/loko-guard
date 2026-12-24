#!/usr/bin/env bash
# Run inside the VM. Forks Ethereum mainnet at the block pinned in fork.json.
set -euo pipefail

ENV_FILE="$HOME/.config/loko-guard/env"
FORK_JSON="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)/targets/curve/fork.json"
export PATH="$HOME/.foundry/bin:$PATH"

if [[ -f "$ENV_FILE" ]]; then
  set -a
  # shellcheck disable=SC1090
  source "$ENV_FILE"
  set +a
fi

read -r PINNED_BLOCK CHAIN_ID < <(python3 -c '
import json, sys
c = json.load(open(sys.argv[1]))
print(c["pinnedBlock"], c["chainId"])' "$FORK_JSON")

# --quiet: the startup banner prints the fork URL, which contains the API key.
exec anvil \
  --quiet \
  --fork-url "${ETH_RPC_URL:?set ETH_RPC_URL in $ENV_FILE}" \
  --fork-block-number "$PINNED_BLOCK" \
  --chain-id "$CHAIN_ID" \
  --host 127.0.0.1 \
  --port 8545
