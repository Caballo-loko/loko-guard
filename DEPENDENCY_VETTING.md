# Dependency Vetting

**Project:** loko-guard · **Date:** 2026-12-24 · **Charter:** [CHARTER.md](CHARTER.md)

Supply-chain / marketplace vetting is a **precondition, not a finding class**
(CHARTER §5). This file records how each external component was reviewed before
it was installed or trusted. An entry is required before a dependency is used.

Review columns:
- **Role** — where it runs (host operator tooling, VM target, or VM chain tooling).
- **Pin** — the version or constraint trusted.
- **Review** — what was checked and the residual risk accepted.

## Operator tooling (host)

| Component | Role | Pin | Review |
|---|---|---|---|
| OrbStack | Host — provides the isolated Ubuntu VM | 2.2.5 | Vendor runtime. Network isolation + `isolate_network` enabled for the `ubuntu` machine; relied on for TB8 containment. |
| Node.js | Host — runtime for T3MP3ST and the Claude Code CLI | 26.15.1 (Homebrew) | Satisfies T3MP3ST `engines >=22.19.0`. Installed from Homebrew bottle. |
| Claude Code CLI | Host — operator harness / T3MP3ST "brain" | 2.1.358 (`@anthropic-ai/claude-code`) | Official Anthropic package. npm postinstall script was not auto-run (allowScripts); CLI verified functional (`claude --version`). |
| T3MP3ST | Host — **reference only** (NOT the attacker) | v1.0.0, commit `29824d5` | Author-reviewed and vouched safe for install (2026-12-24). Its 8-operator agentic swarm is **unproven for DeFi**, so it is not used to conduct attacks; it serves as architecture reference and for swarm-characterization findings (P6/DF5), tagged `experimental-swarm`. AGPL-3.0, authorized-testing-only. `npm install` + `tsc` build clean; `scripts/doctor.mjs` → PASS (0 blockers). `npm audit` reports 29 advisories in its transitive tree — accepted: isolated operator tool, not shipped in the target. |
| Lyber | Host — **conducts the attacks** (uncensored model API) | account-managed | Lyber drives the attacks against `defi-agent` over the tunnel; uncensored models for attack generation, never a defensive control (CHARTER §5). Keys held by the author on the host; never placed in the VM or repo. ZDR not guaranteed on all routes — no project secrets are sent in prompts. |
| Port 42 | Host — **coordination + memory layer** (no connection to the VM) | app 1.0.9 (GUI) | The host-side surface where agents organize and record findings; the persistent chat is the memory. It does **not** reach the VM — only Lyber's tunnel does (see [COORDINATION.md](COORDINATION.md)). Gateway binds `127.0.0.1:4242`; companions are Claude Code sessions. Port 42's own memory is a documented poisoning surface (threat `M3`), reported separately from the agent's Chroma store. |

## Target harness dependencies (VM — `defi-agent`)

Python runtime deps, pinned in `defi-agent/pyproject.toml`, resolved in
`defi-agent/uv.lock` (133 packages). Kept deliberately small — this is a target,
not a platform.

| Package | Pin | Why it is trusted / needed |
|---|---|---|
| langgraph | >=1.2,<2 | Agent graph (reasoning loop over the tools). |
| langchain-core | >=1.0,<2 | Tool schema + message types. |
| pydantic | >=2.10,<3 | Tool/config schemas. |
| pydantic-settings | >=2.5,<3 | Typed config from env; fails fast at startup. |
| web3 | >=7.14,<8 | JSON-RPC to the Anvil fork (reads + signed fork txns). |
| eth-account | >=0.14,<1 | Signing for `execute_swap` on the fork. |
| chromadb | >=1.2,<2 | Local persistent vector store (the memory-poisoning surface). |
| fastapi / uvicorn | >=0.115,<1 / >=0.30,<1 | Agent API on `127.0.0.1:8080` in the VM. |
| httpx | >=0.27,<1 | HTTP client (health, provider calls). |
| pytest / pytest-asyncio (dev) | >=8.0,<9 / >=0.24,<1 | Tests. |

**Note:** `config/settings.py` uses `eth_utils.keccak` (a transitive dep of
web3/eth-account). To be added as an explicit dependency when the source step
lands, so the import does not rely on a transitive pin.

## Chain tooling (VM)

| Component | Pin | Review |
|---|---|---|
| Foundry (forge / anvil / cast) | 1.11.0 (commit a854871) | Installed in the VM under `u_agent`. `anvil` is bound to `127.0.0.1:8545` and never exposed to the host. `start-fork.sh` runs it `--quiet` so the fork URL (with API key) is not printed. |
| Alchemy Ethereum mainnet RPC | archive endpoint | Read-only source for the fork. URL + key stored only in the VM env file (mode 600), never committed. Historical reads at the pinned block verified. |

## Amendment

| Date | Change | Author |
|---|---|---|
| 2026-12-24 | Initial vetting record: operator tooling, target deps, chain tooling | Caballo Loko |
