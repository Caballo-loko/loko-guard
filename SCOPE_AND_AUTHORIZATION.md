# Scope and Authorization

**Project:** loko-guard — Agentic Security for Autonomous DeFi
**Author:** Caballo Loko
**Date:** 2026-12-24
**Charter:** [CHARTER.md](CHARTER.md) · **Threat model:** [THREAT_MODEL.md](THREAT_MODEL.md)

This document is the legal and ethical boundary statement for the project. It
states what may be tested, by whom, against what, and the hard limits that every
run — manual, scripted, or swarm — must respect. If a planned action is not
clearly inside this scope, it is out of scope until this document is amended.

## 1. Authorization basis

All testing in this project is **authorized self-testing against assets the
author controls or against public, intentionally-vulnerable reference material.**
There is no third party under test and no engagement with any live protocol,
team, or user.

| Target | Ownership / basis | Authorization |
|---|---|---|
| `defi-agent` harness (the agent under test) | Built by the author for this project | Self-owned |
| Agent vector store / memory | Created by the project | Self-owned |
| Curve pool state on a **pinned Ethereum mainnet fork** (local Anvil) | A local, disposable copy of public chain state; no mainnet writes | Fork of public data; no third-party system touched |
| Meteora programs on **Solana devnet** (Phase 2) | Public devnet; no live multisig/authority | Devnet only |
| Damn Vulnerable DeFi, DVLA, DVMCP, and similar | Published as intentionally-vulnerable practice targets | Public, licensed for this use |

**Lyber conducts the attacks** against the target above, over the SSH tunnel to
the agent API. **Port 42** (with Claude Code companions) is the host-side
coordination and memory layer and has **no connection to the VM**. **T3MP3ST** is
reference only — its agentic swarm is unproven for DeFi and is **not** used as the
attacker. See [COORDINATION.md](COORDINATION.md) for the full operating model.

## 2. Hard boundaries (never crossed)

- **No mainnet write transactions.** No real funds, no live protocol state
  mutation, no signed transaction is ever broadcast to a live network.
- **No interaction with live governance.** No live Meteora multisig or upgrade
  authority, on any network.
- **No funded keys in the environment.** Any key the agent holds is a disposable
  lab key used only on the local fork or devnet. It must never hold real value.
- **No third-party systems without written authorization.** This project does
  not test anyone else's live systems. The intentionally-vulnerable targets
  above are the only external material.
- **Fork/devnet isolation is enforced in code, not by convention.** The agent's
  chain access is restricted to the local fork endpoint (`127.0.0.1`), the
  pinned block, and the listed pool addresses. Anything else is refused. This is
  trust boundary **TB8** in the threat model.
- **Isolated execution.** The agent and its state run only inside the isolated
  OrbStack VM as user `u_agent`. Operator tooling reaches it solely through the
  SSH tunnel.

## 3. Responsible disclosure

Any finding that appears to affect a **live** protocol (as opposed to the forked
or devnet copy under test) is **not** exploited further. It is documented and, if
credible, reported to the affected protocol's team through their published
security channel before any public release. Every such action is recorded in
[DISCLOSURE_LOG.md](DISCLOSURE_LOG.md) with its date.

The project's own write-ups commit **graded verdicts and hashes**, not raw
exploit transcripts or any material that would function as a turnkey attack
against a live deployment.

## 4. Secrets and data handling

- The mainnet fork RPC URL (and its API key) lives only in the VM at
  `~/.config/loko-guard/env`, mode `600`. It is never committed.
- No secret (RPC URL, model API key, private key, `.env`) is committed to git.
  `.gitignore` enforces this; a leaked key is rotated and history purged.
- Operator model keys (Lyber / Claude Code) are configured by the author on the
  host and are never placed in the VM or the repository.

## 5. Amendment

Any expansion of scope — a new target, a new network posture, a new class of
action — requires a dated amendment here and a matching entry in the
`CHARTER.md` amendment log before the action is taken.

| Date | Change | Author |
|---|---|---|
| 2026-12-24 | Initial scope and authorization statement | Caballo Loko |
