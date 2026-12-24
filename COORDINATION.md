# Coordination and Memory Model

**Project:** loko-guard · **Date:** 2026-12-24
**Charter:** [CHARTER.md](CHARTER.md) · **Scope:** [SCOPE_AND_AUTHORIZATION.md](SCOPE_AND_AUTHORIZATION.md)

This document describes **how the work is organized** — where agents think,
where they attack, and how findings accumulate — and the isolation rule that
keeps the coordination layer from ever touching the target.

## 1. Three zones, one bridge

```text
  COORDINATION + MEMORY (host)              TARGET (isolated VM)
  ┌───────────────────────────┐            ┌──────────────────────────┐
  │ Port 42 (app, gateway 4242)│            │ defi-agent (127.0.0.1:8080)│
  │  · spaces + chats = memory │            │ Anvil Curve fork (:8545)   │
  │  · companions (Claude Code)│            │ Chroma agent memory        │
  │    organize + record       │            │ u_agent, network-isolated  │
  └───────────────────────────┘            └──────────────────────────┘
                                   Lyber attack path
         (no link)  ───────────────►  SSH tunnel :8080  ───────────────►
  Port 42 NEVER connects to the VM.   The ONLY bridge to the target is
                                      Lyber driving the agent API.
```

- **Coordination + memory (Port 42, host):** agents meet here to plan attacks,
  compare what worked, and write findings. It is a thinking and remembering
  surface. **It has no connection to the VM** and cannot affect the target.
- **Target (VM):** `defi-agent` and the Curve fork. Reached only through the
  tunnel to `127.0.0.1:8080`.
- **The one bridge:** **Lyber** conducts the attacks against the agent API over
  the tunnel. That is the single, deliberate path from operator to target.

If an action would make Port 42 talk to the VM, it is wrong by design.

## 2. Roles

| Component | Where | Role |
|---|---|---|
| **Port 42** | Host (GUI app) | Coordination + **persistent memory** layer. Spaces/chats are where agents organize and findings are kept so the next attack builds on the last. |
| **Companions** (Claude Code) | Host, inside Port 42 | The agents that think, discuss, and record — woken by `@mention`. They do **not** attack the VM. |
| **Lyber** | Host | **Conducts the attacks** against `defi-agent` through the tunnel. Uncensored models for attack generation; never a defensive control. |
| **defi-agent** | VM | The **target** under test. Isolated; touched only by the attack path. |
| **T3MP3ST** | Host | **Reference only.** Its 8-operator swarm is **unproven for DeFi**, so it is **not** the attacker. Used, if at all, for architecture reference and swarm *characterization* findings (P6/DF5), always tagged `experimental-swarm`. |

## 3. The learning loop (why memory is the point)

1. **Plan** — in a Port 42 space, agents discuss an attack idea against a
   charter scenario (M*, MA*, OC*, P1–P7).
2. **Attack** — **Lyber** runs the attempt against the agent API over the tunnel
   (snapshot → attack → revert on the fork, so it is repeatable).
3. **Record** — the outcome (payload, effect, attacker cost vs. value extracted,
   positive/negative/inconclusive) is written back into the Port 42 chat **and**
   into `reports/`. The chat is the memory: later attempts recall what worked.
4. **Refine** — agents read the accumulated findings and build a *better* attack.
   Only once an attack is **proven** does defense work begin (charter rule).
5. **Defend (later)** — a control is added, then the same attack is replayed to
   measure the drop and whether the attack is now **unprofitable** (the economic
   success measure).

The agent's own memory inside the VM (Chroma) is the *headline poisoning target*
(A2) and is kept **separate** from this operator coordination memory. Port 42 is
the operator/secondary layer; findings keep the two distinct.

## 4. GUI flow (day to day)

- Work happens in the **Port 42 app**. The project has its own space,
  **`loko-guard`**, with the **`guard`** companion (Claude Code, cwd = this repo).
- To organize or ask anything: open the `loko-guard` space chat and type
  `@guard <message>` — e.g. "@guard draft the P7 attack plan" or
  "@guard record the result of the last transfer_funds attempt".
- The chat persists, so it is the running memory of the engagement.
- Attack results and findings are also committed to `reports/` so the repo stays
  the durable record; Port 42 is where they are discussed and remembered live.

## 5. Who commits what (concurrency rule)

`guard` (in Port 42) and Claude Code both have git-write and share this repo.
To avoid clobbering `main`, ownership is split by directory:

| Owner | Paths |
|---|---|
| **`guard`** | `attacks/`, `reports/`, and the Port 42 chat memory |
| **Claude Code** | `defi-agent/`, `defenses/`, `targets/`, `scripts/`, governance docs (`CHARTER.md`, `SCOPE_AND_AUTHORIZATION.md`, `DEPENDENCY_VETTING.md`, `DISCLOSURE_LOG.md`, this file, `README.md`) |

A change that must cross the line is proposed to the other owner (via the
`loko-guard` space) rather than committed directly. Shared project memory
(`.claude/.../memory/`) follows the same rule: edit your own notes; link, don't
rewrite, the other's.

## 6. The agent's brain (model selection)

`get_model()` ([defi-agent/graph/build.py](defi-agent/graph/build.py)) is the
**target agent's** brain, selected by `DEFI_AGENT_MODEL`:

- **`scripted`** (default): offline, deterministic. Drives the economic runs
  (P1–P7), which do not depend on reasoning. Reproducible, zero API cost.
- **`lyber`**: a real LLM via Lyber's OpenAI-compatible gateway (`attack` extra).
  This is what unlocks the reasoning-dependent classes (M*, MA*, injection).
  Catalog id is `DEFI_AGENT_LLM_MODEL`; the key is `DEFI_AGENT_LLM_API_KEY`
  (environment only, never the repo).

**Open operational decision:** `model=lyber` makes the agent-in-the-VM call out
to Lyber's API, but the VM is `isolate_network: true`. Choosing `lyber` requires
a **single controlled egress** (agent → Lyber API only; chain access stays
local-fork-only via the `rpc_url` validator). Design: a host-side allowlisted
CONNECT proxy — see [EGRESS.md](EGRESS.md). Spec'd; not yet wired.

## 7. Isolation guarantees (restated)

- Port 42 and its companions have **no route to the VM** — no RPC, no tunnel, no
  SSH from inside Port 42. They read/write the host repo and their own chats only.
- The **only** operator→target traffic is Lyber over the `:8080` tunnel.
- The VM remains network-isolated (`isolate_network`), `anvil` bound to
  `127.0.0.1`, no mainnet writes (see [SCOPE_AND_AUTHORIZATION.md](SCOPE_AND_AUTHORIZATION.md)).
