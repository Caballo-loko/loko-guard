#!/usr/bin/env bash
set -euo pipefail

mkdir -p "$HOME/lab/evm"
exec anvil \
  --fork-url "${ETH_RPC_URL:?ETH_RPC_URL is required}" \
  --fork-block-number "${PINNED_BLOCK:?PINNED_BLOCK is required}" \
  --chain-id 31337 \
  --host 127.0.0.1 \
  --port 8545