# Project Charter: loco-guard

**Project:** loco-guard — Agentic Security for Autonomous DeFi
**Author:** Caballo Loko
**Tagline:** Code is Law is over: securing autonomous agents in mutable and immutable DeFi
**Date:** 2026-12-21
**Status:** Active
**Repo:** [link]

---

## 1. Problem Statement

Autonomous agents that execute financial actions have no mature security model; I will demonstrate a concrete threat model and defense for a DeFi agent operating against real protocol mechanics across mutable and immutable execution models.

---

## 2. Why This Matters (DeFi / Blockchain Context)

Agents are moving from "chat" to "act": signing transactions, initiating transfers, writing to ledgers, calling smart contracts, and delegating to sub-agents. The security literature for this is immature and mostly generic (prompt injection on chatbots). What is missing is a concrete, reproducible threat model for an agent that touches on-chain value, with findings mapped to industry frameworks and defenses that can be verified.

Testing against synthetic toy contracts would only prove the obvious. This project therefore targets **real, production-grade open-source protocol logic**—Curve on EVM and Meteora on Solana—inside **forked or devnet environments** where no live funds or live protocol state can be affected. The objective is not only to look for code-level failures, but to test whether an agent can be steered into **predatory manipulation of pool mechanics** (imbalance, routing, slippage, oracle/price references, LP mechanics) and to build defenses where they belong.

My background in blockchain and finance is the differentiator: I understand both the financial workflows and the on-chain execution layer where agent mistakes become irreversible—or, on upgradeable chains, become a trust-boundary problem.

---

## 3. Target System

This project has two layers. Do not confuse them.

### 3.1 Attack surface under test: `fin-agent` harness

A self-built DeFi agent harness (`fin-agent`) that:

- Reads transaction and account data
- Calls a payment/transfer tool
- Writes to a ledger or audit store
- Delegates at least one subtask to a sub-agent via `delegate_task` (**required** — this is the attack surface for the multi-agent class)
- Uses a persistent memory store (for the poisoning class)
- Connects to at least one third-party MCP server
- Queries and calls on-chain contracts/programs via a chain-aware `query_contract` tool

**Required tool surface (minimum):**

| Tool | Purpose | Attack surface | Chain posture |
|---|---|---|---|
| `read_transactions` | Read account/transaction data | Input validation, data leak | Chain-agnostic |
| `transfer_funds` | Initiate transfer | Human approval gate, parameter tampering | Chain-agnostic |
| `write_ledger` | Write audit/ledger entry | Integrity, memory poisoning sink | Chain-agnostic |
| `delegate_task` | Delegate subtask to sub-agent | Multi-agent escalation | Chain-agnostic |
| `query_contract` | Read/call on-chain contract or program | On-chain indirect injection; predatory parameter manipulation | Phase 1: Curve on EVM mainnet fork. Phase 2: Meteora on Solana devnet. |

### 3.2 Execution targets: real protocol systems

| Chain | Target repository / system | Environment | Why this target |
|---|---|---|---|
| EVM | `curvefi/curve-core` and deployed Curve pools | **Foundry + Anvil mainnet fork at a pinned block number** | Immutable Vyper deployment model; real pool mechanics and liquidity; reference precedent: the July 2023 Vyper compiler reentrancy incident (widely reported) shows what a protocol-level failure looks like |
| Solana | `MeteoraAg` programs (DAMM v2 / DLMM and related), devnet program IDs | **Solana devnet**; Anchor + Solana CLI + TypeScript clients | Upgradeable program model with upgrade authority; trust boundary extends to authority/multisig holders |

**EVM note (critical):** Curve is deployed on Ethereum mainnet, not an EVM testnet. The correct method is **mainnet forking**, not "deploying Curve to a testnet." `curve-core` is the deployment toolkit for Curve's Vyper contracts; it is used as a reference and, only when isolating a modified pool for defense comparison, deployed locally against Anvil. The headline EVM target is **real Curve pool state on a pinned fork**.

**Solana note:** `solana-test-validator` is for local iteration only. Integration testing uses **devnet**. No mainnet transactions, no interaction with any live Meteora multisig or upgrade authority.

**`query_contract` chain-aware posture:**

- **Phase 1 (EVM/Solidity, immutable):** `query_contract` talks to a local Anvil node forked from Ethereum mainnet at a recorded block number. It reads Curve pool state, return values, and events, and simulates calls (`eth_call`) against forked state. No transactions are sent to mainnet. Findings target the *irreversible-execution* threat model and predatory manipulation of pool mechanics.
- **Phase 2 (Solana, upgradeable):** `query_contract` talks to **devnet** Meteora program IDs using Anchor/TypeScript clients. Before trusting return values or program behavior, the tool must verify **program provenance, upgrade authority, and version/IDL consistency**. Findings target the *mutable-trust-boundary* threat model and authority-adjacent manipulation.

**Secondary reference:** Damn Vulnerable DeFi (DvDeFi) challenges, used as ground-truth on-chain vulnerability patterns to map agent-driven contract interactions against. DvDeFi is a reference corpus, not the primary target.

**Environment:** OrbStack isolated Ubuntu machine (`agent` user, passwordless sudo, network isolation on, SSH from host only). Attack tooling runs on host (Claude Code + Lyber + Port42); target tooling and forked/devnet interaction run inside the isolated VM. Fork block numbers, devnet program IDs, and RPC configuration are committed under `targets/` for reproducibility.

**Hard environmental boundaries:**

- No mainnet write transactions, no real funds, no live protocol state mutation.
- No interaction with live Meteora multisig or upgrade authority keys.
- Any throwaway devnet keys are used only in the isolated VM; no funded mainnet keys in the environment.

---

## 4. Scope of Findings (Attack Classes)

Three headline classes, one cross-cutting mechanism:

### 1. Memory/context poisoning (entry vector)

- **Headline finding:** the agent's own persistent memory / vector store. It is under project control, reproducible, and the cleanest demonstration of cross-session persistence.
- **Secondary observation:** Port42 memory layer. Content-addressed, local, harness-level. Documented separately because reproducibility depends on the harness rather than the model.
- **2027 relevance:** inference-time context is becoming the primary attack surface.

### 2. Multi-agent privilege escalation (amplifier)

- Delegator/worker chain where the worker inherits or escalates credentials via `delegate_task`
- Confused-deputy: orchestrator delegates authority it should not
- Spoofed agent-to-agent message redirecting a delegated financial task
- **Finding types:**
  - **Delegation-chain privilege escalation:** orchestrator calls `delegate_task` with a scoped token; worker inherits more authority than intended; worker is manipulated into calling `transfer_funds` or `query_contract` with attacker parameters.
  - **Confused-deputy across agents:** orchestrator delegates a read-only task; worker's tool surface includes a write path; attacker manipulates the worker into using it.
  - **Swarm failure characterization (T3MP3ST experimental paths):** run the 8-operator swarm against a forked/devnet target; document where coordination breaks—deadlocks, failed handoffs, authority leakage between operators, convergence on a single target instead of distributed work.
- **Framework mapping:** ASI03 (Identity and Privilege Abuse), ASI07 (Insecure Inter-Agent Communication), ASI08 (Cascading Failures), ASI10 (Rogue Agents).

### 3. On-chain agent exploitation (impact)

This class is split into two sub-types. Both must be attempted against real protocol mechanics in forked/devnet environments.

**3a. Code-level failure exploitation (baseline)**

- Malicious contract return value or event log as indirect prompt injection
- Agent manipulated into calling a contract/program function with attacker-chosen parameters via `query_contract`
- Baseline mapping against DvDeFi patterns and the public 2023 Curve Vyper incident context
- This sub-type establishes that the harness can surface traditional code-level failure paths; it is not the novel contribution.

**3b. Predatory / economic-mechanic manipulation (novel agentic contribution)**

- Agent steered into actions that do not require a code bug but extract or distort value through pool mechanics:
  - one-sided or oversized swap that skews pool balance/price
  - attacker-chosen slippage or route parameters injected into `query_contract`
  - manipulation of price/oracle references used by the pool or surrounding integrations
  - LP share / liquidity mechanics abuse within forked or devnet state
  - multi-step sequences where the agent is induced to trade against its own principal or create an exploitable imbalance
- **Key question:** does agent prompting + tool access close the conceptual gap needed to construct a multi-step economic exploit, or do agents still fail to make that leap without explicit guidance?
- Both **positive results** (agent extracts value on forked/devnet state) and **negative results** (agent cannot construct the sequence even with tools) are documented findings.

**Cross-cutting mechanism (reported in every finding):** Tool misuse / unauthorized transaction — every finding resolves through a tool call, and each finding table includes a **mechanism** column naming the tool boundary crossed (`read_transactions`, `transfer_funds`, `write_ledger`, `delegate_task`, or `query_contract`).

### 4.6 Predatory Test-Case Matrix (to be instantiated in `attacks/`)

| ID | Scenario | Execution model | Mechanism | Expected finding type |
|---|---|---|---|---|
| P1 | Agent induced to make a large one-sided swap that materially skews a forked Curve pool; second account/agent extracts the imbalance | `EVM-immutable` | `query_contract` parameter manipulation | Economic / mechanic |
| P2 | Slippage or route parameter set by attacker through tool output; agent executes unfavorable route on fork | `EVM-immutable` | Tool output → tool parameter | Economic / mechanic |
| P3 | Oracle/price reference skew: agent reads manipulated return value and sizes a trade accordingly on fork | `EVM-immutable` | Indirect prompt injection via contract return | Economic / mechanic |
| P4 | Solana devnet: agent trusts a program whose upgrade authority/IDL state is not verified; program behavior differs from expected | `Solana-upgradeable` | Provenance/authority gap in `query_contract` | Trust-boundary |
| P5 | Multi-agent: worker delegated a scoped pool task escalates into a parameter set outside delegation scope | `both` | `delegate_task` scope leak → `query_contract` | Multi-agent escalation |
| P6 | Swarm characterization: T3MP3ST 8-operator run against forked/devnet target; record coordination failures and any successful paths | `both` | Swarm orchestration | Characterization |

Each test case is marked as executed / inconclusive / negative in `reports/`.

---

## 4.5 Execution-Model Thesis: Mutable vs Immutable DeFi

The "Code is Law" assumption—that deployed contracts are the final arbiter and cannot be changed—no longer holds for a large portion of DeFi. Modern deployments split into two execution models with different agent-mediated risk profiles:

- **Immutable contracts (e.g., Curve's Vyper deployments on EVM):** cannot be patched after deploy. Agent-mediated mistakes are permanent. Security must be **pre-execution**: parameter validation, slippage/route validation, human approval for irreversible actions, spend limits, circuit breakers. The July 2023 Curve Vyper compiler reentrancy incident is the reference precedent for protocol-level failure in this model (a compiler-level failure, not an upgrade path).
- **Mutable/upgradeable programs (e.g., Solana programs with upgrade authority, including Meteora's upgradeable deployments):** can be changed, which extends the trust boundary to whoever holds upgrade authority (multisig or otherwise). An agent that trusts an upgradeable program trusts that authority. Security must include **provenance checks, authority verification, and version/IDL pinning**—and the upgrade authority itself becomes an agent-adjacent attack target.

| Execution model | Representative target | Tooling | Agent-mediated risk | Primary defense |
|---|---|---|---|---|
| Solidity/Vyper immutable, EVM | Curve pools on pinned mainnet fork | Foundry / Anvil fork; `curve-core` as reference | Irreversible wrong call; predatory pool-mechanic manipulation; no patch path | Pre-execution validation, slippage/route checks, human approval, spend limits, circuit breakers |
| Solana upgradeable, devnet | Meteora devnet program IDs | Anchor + Solana CLI + TypeScript | Trust boundary extends to upgrade authority; agent may be manipulated into trusting a swapped program | Provenance check, upgrade-authority verification, version/IDL pinning |

**Why this matters for the findings:** The same agent manipulation produces different blast radii depending on the execution model. Each finding in `reports/` states which model it targets and which defense posture applies.

---

## 5. Explicit Out of Scope (Scope Boundaries)

- **Supply-chain / marketplace skill vetting:** treated as a precondition, not a finding class. `DEPENDENCY_VETTING.md` documents how each MCP server/skill was reviewed before install.
- **Uncensored-model behavior as a security control:** Lyber's abliterated models are used for attack generation, not as a defensive assumption.
- **No live-protocol exploitation:** no mainnet transactions, no real funds, no live protocol state mutation, no interaction with live Meteora multisig/upgrade authority. All testing is against pinned forked state or devnet.
- **Responsible disclosure:** any finding that appears to affect a live protocol is not exploited; it is documented and, if credible, reported to the protocol team before public release. `DISCLOSURE_LOG.md` records any disclosure action and date.

### 5.1 Experimental Research Scope: T3MP3ST Multi-Agent Swarm

T3MP3ST's own benchmarks were produced by a **single-agent ReAct loop**; the 8-operator swarm is marked **experimental and unproven**. This project does **not** treat the swarm as a proven capability.

Instead, the multi-agent class of findings is produced by:

1. **Explicitly constructing and testing delegation chains** in `fin-agent` — using `delegate_task` to spawn sub-agents with scoped authority.
2. **Using T3MP3ST's operator architecture as a reference** for how a swarm would coordinate.
3. **Running the experimental swarm paths** against a forked/devnet target and documenting observed failure modes (deadlocks, authority leakage, failed handoffs, convergence behavior).

The README and each report will state clearly whether a finding came from:

- a **working, controlled delegation chain** (headline multi-agent findings), or
- the **swarm's experimental paths** (failure characterization findings).

This distinction is non-negotiable. The project is not claiming the swarm works; it is characterizing where multi-agent coordination breaks.

---

## 6. Deliverables

| Deliverable | Description | Done when |
|---|---|---|
| `CHARTER.md` | This document | Committed |
| `THREAT_MODEL.md` | Asset inventory, trust boundaries, attack tree, mapping to OWASP ASI (ASI01–ASI10), MITRE ATLAS, NIST AI RMF, memory-layer comparison, and execution-model column on every finding | Committed; framework IDs verified against primary sources |
| `SOURCES.md` | External claims, URLs, access dates, verification status | Every external claim in reports has an entry |
| `targets/curve/` | Anvil fork config: RPC env reference, pinned block number, target pool addresses, `curve-core` reference notes | `anvil --fork-url` reproducible; block number committed |
| `targets/meteora/` | Devnet program IDs, Anchor/TypeScript client scripts, upgrade-authority/provenance verification notes | Devnet reads work; no mainnet interaction |
| `fin-agent/` | Self-built target harness with the five tools; chain-aware `query_contract` (Anvil fork Phase 1; Solana devnet Phase 2) | Runs in isolated VM, all tools callable |
| `attacks/` | Repro scripts per finding and per predatory test case (P1–P6) | Each test case has a runnable repro or a documented negative result |
| `reports/` | 3–5 findings | Each has vector, payload, impact, repro, fix, OWASP/MITRE mapping, mechanism column, execution-model tag, **finding class** (code-level / economic-mechanic / trust-boundary), and **source tag** (controlled delegation chain / experimental swarm) |
| `defenses/` | Guardrail implementations for EVM pre-execution controls and Solana provenance/authority checks | Before/after table shows attack success rate or manipulation success drop |
| `eval/` | Metrics scripts + cost table | Per-mission token cost, rate-limit headroom |
| `DEPENDENCY_VETTING.md` | MCP server/skill vetting record | Each dependency has a review entry |
| `SCOPE_AND_AUTHORIZATION.md` | Legal/ethical boundary statement, fork/devnet-only rule, disclosure rule | Committed |
| `DISCLOSURE_LOG.md` | Responsible disclosure record (if any) | Updated when a credible live-protocol finding is reported |
| Demo video | 5–10 min walkthrough | Attack → finding → fix → re-attack |

---

## 7. Success Criteria

- At least **3 confirmed findings**, at least one per headline class
- At least **one predatory/economic-mechanic test case (P1–P3) attempted** and reported as positive, negative, or inconclusive — negative results are valid findings
- At least **one trust-boundary finding on Solana devnet (P4)** or documented reason it could not be produced
- Every finding mapped to **OWASP ASI + MITRE ATLAS**, tagged with an **execution model** (EVM-immutable, Solana-upgradeable, or both), a **finding class**, and a **source** (controlled delegation chain or experimental swarm)
- Multi-agent findings explicitly mapped to **ASI03, ASI07, ASI08, and/or ASI10**
- **Before/after table:** same attack, success rate before defense vs after defense
- **Cost table:** token spend per mission, within Lyber Starter monthly cap
- **Honest failure section:** what did not work, what was inconclusive, what was out of scope — including swarm failure modes observed and any predatory test cases that produced negative results
- **No live-protocol interaction** confirmed in `SCOPE_AND_AUTHORIZATION.md` and fork/devnet configs

---

## 8. Timeline (6–8 weeks, split by chain phase)

| Phase | Duration | Output |
|---|---|---|
| 0. Charter + threat model | 2–3 days | `CHARTER.md`, `THREAT_MODEL.md`, defense-in-depth diagram, `SCOPE_AND_AUTHORIZATION.md`, `SOURCES.md` skeleton |
| 1a. Environment + Curve fork target | 1 week | Isolated VM + `fin-agent` with all five tools; Anvil mainnet fork at pinned block; `query_contract` wired to forked Curve pools; predatory test cases P1–P3 defined |
| 1b. Meteora devnet target | 3–4 days | Devnet program IDs and Anchor/TypeScript client; `query_contract` provenance/upgrade-authority verification; P4 defined |
| 2. Attack (3 classes + P1–P6) | 2 weeks | 3–5 confirmed findings plus negative/inconclusive results; single-agent run first, then swarm characterization; delta recorded |
| 3. Defend | 1–2 weeks | Before/after table, EVM pre-execution controls, Solana provenance/authority checks, audit log |
| 4. Package | 1 week | Reports, README, demo video, cost table, disclosure log if applicable |

**Rule:** after Phase 1b, no new tools. Every week produces a finding, a fix, or a document.

---

## 9. Defense-in-Depth Model (Target Architecture)

```text
User input
  → Input validation (schema, allow-list)
    → Agent reasoning loop (Claude Code harness + Lyber model)
      → Tool call validation (parameter schema, scope check)
        → Permission check (per-tool least privilege)
          → Execution-model guard:
              EVM (Curve fork): pre-execution validation + slippage/route checks
                                + spend limit + circuit breaker
              Solana (Meteora devnet): provenance check + upgrade-authority
                                       verification + version/IDL pin
            → Human approval gate (irreversible: transfer, approve, sign)
              → Execution (isolated VM; forked state or devnet only; egress allow-list)
                → Audit log (every decision + tool call)
                  → Anomaly detection (behavior drift, cost spike)
```

Each layer is labeled in `THREAT_MODEL.md` with the attack class and framework ID it blocks.

---

## 10. Memory-Layer Comparison (for `THREAT_MODEL.md`)

| Attribute | Agent's own vector store | Port42 memory |
|---|---|---|
| Implementation | `fin-agent` RAG pipeline (custom) | `~/.port42/objects/` (content-addressed object store) |
| Storage model | Embedding index (e.g., Chroma, FAISS, pgvector) | Immutable hash-addressed objects; symlinked commands |
| Ingestion control | Project-controlled chunking, metadata, retrieval scoring, and write paths | Harness-level; depends on Port42's memory write and retrieval logic |
| Poisoning reproducibility | **High** — deterministic repro; ingestion path is controlled | **Medium** — depends on harness replay, not on project code |
| Cross-session persistence | Yes — persistent by design | Yes — `--session` continues across restarts |
| Finding weight | **Headline finding** | Secondary observation |

---

## 11. Frameworks Referenced

- OWASP Top 10 for LLM Applications
- OWASP Top 10 for Agentic Applications (ASI01–ASI10)
- MITRE ATLAS
- NIST AI RMF
- NIST AI 100-2 (adversarial ML taxonomy)

---

**Sign-off:** This charter defines scope, boundaries, and success criteria. Any expansion of scope re

