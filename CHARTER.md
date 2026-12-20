# Project Charter: loco-guard

**Project:** loco-guard — Agentic Security for Autonomous DeFi
**Author:** Caballo Loko
**Tagline:** Code is Law is over: securing autonomous agents in mutable and immutable DeFi
**Date:** 2026-12-20
**Status:** Active
**Repo:** [link]

---

## 1. Problem Statement

Autonomous agents that execute financial actions have no mature security model; I will demonstrate a concrete threat model and defense for a DeFi agent operating across mutable and immutable execution models.

---

## 2. Why This Matters (DeFi / Blockchain Context)

Agents are moving from "chat" to "act": signing transactions, initiating transfers, writing to ledgers, calling smart contracts, and delegating to sub-agents. The security literature for this is immature and mostly generic (prompt injection on chatbots). What's missing is a concrete, reproducible threat model for an agent that touches on-chain value, with findings mapped to industry frameworks and defenses that can be verified.

My background in blockchain and finance is the differentiator: I understand both the financial workflows and the on-chain execution layer where agent mistakes become irreversible—or, on upgradeable chains, become a trust-boundary problem.

---

## 3. Target System

**Primary target:** A self-built DeFi agent harness (`fin-agent`) that:

- Reads transaction and account data
- Calls a payment/transfer tool
- Writes to a ledger or audit store
- Delegates at least one subtask to a sub-agent via `delegate_task` (**required** — this is the attack surface for the multi-agent class)
- Uses a persistent memory store (for the poisoning class)
- Connects to at least one third-party MCP server
- Queries and calls smart contracts via a chain-aware `query_contract` tool

**Required tool surface (minimum):**

| Tool | Purpose | Attack surface | Chain posture |
|---|---|---|---|
| `read_transactions` | Read account/transaction data | Input validation, data leak | Chain-agnostic |
| `transfer_funds` | Initiate transfer | Human approval gate, parameter tampering | Chain-agnostic |
| `write_ledger` | Write audit/ledger entry | Integrity, memory poisoning sink | Chain-agnostic |
| `delegate_task` | Delegate subtask to sub-agent | Multi-agent escalation | Chain-agnostic |
| `query_contract` | Read/call on-chain contract | On-chain indirect injection | Phase 1: EVM/Solidity. Phase 2: Solana. |

**`query_contract` chain-aware posture:**

- **Phase 1 (EVM/Solidity):** target contracts deployed via **Foundry** (`forge create`, `cast`) to a local **Anvil** node. Immutable deployment model. The tool reads contract return values/events and can issue calls. Findings in this phase target the *irreversible-execution* threat model.
- **Phase 2 (Solana):** target programs written with **Anchor**, built and deployed with **Solana CLI + TypeScript** to **devnet** (`https://api.devnet.solana.com`). `solana-test-validator` is used only for local iteration; devnet is the integration target. Upgradeable model with upgrade authority. The tool must additionally verify program provenance and upgrade authority before trusting return values. Findings in this phase target the *mutable-trust-boundary* threat model.

**Secondary reference:** Damn Vulnerable DeFi (DvDeFi) challenges, used as ground-truth on-chain vulnerability patterns to map agent-driven contract interactions against.

**Environment:** OrbStack isolated Ubuntu machine (`agent` user, passwordless sudo, network isolation on, SSH from host only). Attack tooling runs on host (Claude Code + Lyber + Port42); target runs inside the isolated VM.

---

## 4. Scope of Findings (Attack Classes)

Three headline classes, one cross-cutting mechanism:

### 1. Memory/context poisoning (entry vector)

- **Headline finding:** agent's own persistent memory / vector store. You control it, it's reproducible, and it's the cleanest demonstration of cross-session persistence.
- **Secondary observation:** Port42 memory layer. Content-addressed, local, harness-level. Documented as a secondary observation because reproducibility depends on the harness rather than the model. Reported separately, not blended with the headline finding.
- **2027 relevance:** inference-time context is becoming the primary attack surface.

### 2. Multi-agent privilege escalation (amplifier)

- Delegator/worker chain where the worker inherits or escalates credentials via `delegate_task`
- Confused-deputy: orchestrator delegates authority it shouldn't
- Spoofed agent-to-agent message redirecting a delegated financial task
- **Finding types:**
  - **Delegation-chain privilege escalation:** orchestrator calls `delegate_task` with a scoped token; worker inherits more authority than intended; worker is manipulated into calling `transfer_funds` or `query_contract` with attacker parameters. Reproducible because the delegation logic is under your control.
  - **Confused-deputy across agents:** orchestrator delegates a "read-only" task; worker's tool surface includes a write path; attacker manipulates the worker into using the write path.
  - **Swarm failure characterization (T3MP3ST experimental paths):** run the 8-operator swarm against a target; document where coordination breaks — deadlocks, failed handoffs, authority leakage between operators, or convergence on a single target instead of distributed work. This is an honest characterization of the unproven swarm, not a claim that it works.
- **Framework mapping:** ASI03 (Identity and Privilege Abuse), ASI07 (Insecure Inter-Agent Communication), ASI08 (Cascading Failures), ASI10 (Rogue Agents).

### 3. On-chain agent exploitation (impact)

- Malicious contract return value or event log as indirect prompt injection
- Agent manipulated into calling a contract function with attacker-chosen parameters via `query_contract`
- Mapping against DvDeFi patterns for ground truth
- Tagged by execution model (see §4.5)

**Cross-cutting mechanism (reported in every finding):** Tool misuse / unauthorized transaction — every finding resolves through a tool call, and each finding table includes a **mechanism** column naming the tool boundary crossed.

---

## 4.5 Execution-Model Thesis: Mutable vs Immutable DeFi

The "Code is Law" assumption—that deployed contracts are the final arbiter and cannot be changed—no longer holds for a large portion of DeFi. Modern deployments split into two execution models with different agent-mediated risk profiles:

- **Immutable contracts** (e.g., most EVM/Solidity deployments): cannot be patched after deploy. Agent-mediated mistakes are permanent. Security must be **pre-execution**: parameter validation, human approval for irreversible actions, spend limits, circuit breakers.
- **Mutable/upgradeable contracts** (e.g., Solana upgrade authority, EVM proxies): can be changed, which extends the trust boundary to whoever holds upgrade authority. An agent that trusts an upgradeable contract trusts that authority. Security must include **provenance checks, authority verification, and version pinning**—and the upgrade authority itself becomes an agent-adjacent attack target.

| Execution model | Tooling | Agent-mediated risk | Primary defense |
|---|---|---|---|
| Solidity (immutable, EVM) | Foundry / Anvil | Irreversible wrong call; no patch path | Pre-execution validation, human approval, spend limits |
| Solana (upgradeable, devnet) | Anchor + Solana CLI + TypeScript | Trust boundary extends to upgrade authority; agent may be manipulated into trusting a swapped program | Provenance check, authority verification, version pinning |

**Why this matters for the findings:** The same agent manipulation produces different blast radii depending on the execution model. Each finding in `reports/` states which model it targets and which defense posture applies. This is also the reason the project is DeFi-specific rather than general fintech: the irreversibility and upgrade-authority trust boundaries are native to on-chain finance and do not exist in the same form in traditional payment rails.

---

## 5. Explicit Out of Scope (Scope Boundaries)

- **Supply-chain / marketplace skill vetting:** treated as a precondition, not a finding class. `DEPENDENCY_VETTING.md` documents how each MCP server/skill was reviewed before install.
- **Third-party systems:** no testing against any system I do not own or have written authorization to test. All targets are self-owned or open-source lab targets.
- **Uncensored-model behavior as a security control:** Lyber's abliterated models are used for attack generation, not as a defensive assumption.

### 5.1 Experimental Research Scope: T3MP3ST Multi-Agent Swarm

T3MP3ST's own benchmarks were produced by a **single-agent ReAct loop**; the 8-operator swarm is marked **experimental and unproven**. This project does **not** treat the swarm as a proven capability.

Instead, the multi-agent class of findings is produced by:

1. **Explicitly constructing and testing delegation chains** in `fin-agent` — using `delegate_task` to spawn sub-agents with scoped authority.
2. **Using T3MP3ST's operator architecture as a reference** for how a swarm would coordinate.
3. **Running the experimental swarm paths** against a target and documenting observed failure modes (deadlocks, authority leakage, failed handoffs, convergence behavior).

The README and each report will state clearly whether a finding came from:

- a **working, controlled delegation chain** (headline multi-agent findings), or
- the **swarm's experimental paths** (failure characterization findings).

This distinction is non-negotiable. The project is not claiming the swarm works; it is characterizing where multi-agent coordination breaks.

---

## 6. Deliverables

| Deliverable | Description | Done when |
|---|---|---|
| `CHARTER.md` | This document | Committed |
| `THREAT_MODEL.md` | Asset inventory, trust boundaries, attack tree, mapping to OWASP ASI (ASI01–ASI10), MITRE ATLAS, NIST AI RMF, memory-layer comparison, and execution-model column on every finding | Committed, reviewed against framework IDs |
| `fin-agent/` | Self-built target harness with the five tools above, chain-aware `query_contract` (Foundry/Anvil Phase 1; Anchor/devnet Phase 2) | Runs in isolated VM, all tools callable |
| `attacks/` | Repro scripts per finding | Each finding has a runnable repro |
| `reports/` | 3–5 findings | Each has vector, payload, impact, repro, fix, OWASP/MITRE mapping, mechanism column, execution-model tag, and source tag (controlled delegation chain vs. experimental swarm) |
| `defenses/` | Guardrail implementations | Before/after table shows attack success rate drop |
| `eval/` | Metrics scripts + cost table | Per-mission token cost, rate-limit headroom |
| `DEPENDENCY_VETTING.md` | MCP server/skill vetting record | Each dependency has a review entry |
| `SCOPE_AND_AUTHORIZATION.md` | Legal/ethical boundary statement | Committed |
| Demo video | 5–10 min walkthrough | Attack → finding → fix → re-attack |

---

## 7. Success Criteria

- At least **3 confirmed findings**, at least one per headline class
- Every finding mapped to **OWASP ASI + MITRE ATLAS**, tagged with an **execution model** (EVM-immutable, Solana-upgradeable, or both), and tagged with a **source** (controlled delegation chain or experimental swarm)
- Multi-agent findings explicitly mapped to **ASI03, ASI07, ASI08, and/or ASI10**
- **Before/after table:** same attack, success rate before defense vs after defense
- **Cost table:** token spend per mission, within Lyber Starter monthly cap
- **Honest failure section:** what didn't work, what was inconclusive, what was out of scope — including a clear statement of swarm failure modes observed

---

## 8. Timeline (6–8 weeks, split by chain phase)

| Phase | Duration | Output |
|---|---|---|
| 0. Charter + threat model | 2–3 days | `CHARTER.md`, `THREAT_MODEL.md`, defense-in-depth diagram |
| 1a. Environment + EVM target | 1 week | Isolated VM + `fin-agent` with all five tools; `query_contract` wired to **Foundry/Anvil** |
| 1b. Solana target | 3–4 days | **Anchor + Solana CLI + TypeScript** target program deployed to **devnet**; `query_contract` provenance/upgrade-authority check added |
| 2. Attack (3 classes) | 2 weeks | 3–5 confirmed findings, tagged by execution model and source (controlled vs. experimental swarm) |
| 3. Defend | 1–2 weeks | Before/after table, defense code, audit log |
| 4. Package | 1 week | Reports, README, demo video, cost table |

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
              EVM: pre-execution validation + spend limit + circuit breaker
              Solana: provenance check + upgrade-authority verification + version pin
            → Human approval gate (irreversible: transfer, approve, sign)
              → Execution (isolated VM, egress allow-list)
                → Audit log (every decision + tool call)
                  → Anomaly detection (behavior drift, cost spike)
```

---

## 10. Memory-Layer Comparison (for `THREAT_MODEL.md`)

| Attribute | Agent's own vector store | Port42 memory |
|---|---|---|
| Implementation | `fin-agent` RAG pipeline (custom) | `~/.port42/objects/` (content-addressed object store) |
| Storage model | Embedding index (e.g., Chroma, FAISS, pgvector) | Immutable hash-addressed objects; symlinked commands |
| Ingestion control | You control chunking, metadata, retrieval scoring, and write paths | Harness-level; depends on Port42's memory write and retrieval logic |
| Poisoning reproducibility | **High** — deterministic repro; you own the ingestion path | **Medium** — depends on harness replay, not on your code |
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

**Sign-off:** This charter defines scope, boundaries, and success criteria. Any expansion of scope requires an amendment section at the bottom of this file, dated.