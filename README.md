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

## Operating model

- **Port 42** (host GUI app) is the coordination + memory layer: agents organize
  attacks and record findings in its persistent chats. It has **no connection to
  the VM**.
- **Lyber** conducts the attacks against the agent API over the SSH tunnel — the
  single bridge from operator to target.
- **T3MP3ST** is reference only; its swarm is unproven for DeFi and is not the
  attacker.
- Day to day: in the Port 42 app, use the **`loko-guard`** space and `@guard`.

See [COORDINATION.md](COORDINATION.md) for the full model and the attack→record→
refine→defend loop.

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