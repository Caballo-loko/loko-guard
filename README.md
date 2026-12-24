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

## Open the isolated target in VS Code

Install the **Remote - SSH** extension, then connect to `u_agent@orb` and open
`/home/u_agent/defi-agent`. From a macOS terminal, this opens that remote folder:

```sh
code --remote ssh-remote+u_agent@orb /home/u_agent/defi-agent
```

OrbStack provides the `orb` SSH host automatically. In the remote VS Code
window, install the recommended Python and Pylance extensions on the SSH host.
The project selects `/home/u_agent/defi-agent/.venv/bin/python`. Run
`uv sync --extra dev` from `/home/u_agent/defi-agent` to install dependencies.
Keep source edits in this host repository and deploy with
`scripts/deploy-to-vm.sh`; the VM folder is a deployed copy, not the Git source
of truth. The deployment script does not delete VM files.

The initial API baseline exposes only `GET /health`. Run it from the VM with
`uv run uvicorn server:app --host 127.0.0.1 --port 8080`; run the focused test
with `uv run --extra dev pytest`.