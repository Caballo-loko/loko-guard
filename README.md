# loko-guard

An authorized agentic-security lab for testing a self-built DeFi agent against
EVM forks and Solana devnet targets.

## Layout

- `defi-agent/`: target harness source; deploy and run only inside the OrbStack VM.
- `attacks/`: host-side attack and reproduction scripts.
- `defenses/`: guardrail implementations deployed with the target.
- `eval/`: metrics and before/after verification.
- `reports/`: findings and machine-readable raw output.
- `targets/`: pinned fork and devnet configuration templates.
- `scripts/`: VM bootstrap, deployment, fork startup, and SSH tunnel helpers.

Operator tooling runs on the host. The target agent and its state must run only
inside the isolated VM as user `u_agent`.