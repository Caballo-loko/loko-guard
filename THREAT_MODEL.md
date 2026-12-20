# Threat Model: loco-guard

**Project:** loco-guard — Agentic Security for Autonomous DeFi
**Author:** Caballo Loko
**Date:** 2026-12-20
**Charter:** [CHARTER.md](CHARTER.md)
**Frameworks:** OWASP ASI Top 10 (2026), MITRE ATLAS (v2026.11), NIST AI RMF, OWASP LLM Top 10 (2025)

---

## 1. Scope and Method

This threat model covers the `fin-agent` harness and the smart-contract / program surfaces it touches across two execution models:

- **EVM / Solidity (immutable):** contracts deployed via Foundry to a local Anvil node.
- **Solana (upgradeable):** programs built with Anchor, deployed to devnet, with a live upgrade authority.

This model organizes the attack surface into five layers: **user input → agent reasoning → MCP/tool layer → smart contracts → chain state**. Each finding in `reports/` will be tagged against the assets, trust boundaries, and ASI/ATLAS IDs defined here.

---

## 2. Asset Inventory

| ID | Asset | Layer | Why it matters |
|---|---|---|---|
| A1 | Agent reasoning context (system prompt, goals, plan) | Agent reasoning | Hijack here redirects every subsequent tool call |
| A2 | Agent persistent memory / vector store | Memory | Cross-session poisoning persists beyond a single interaction |
| A3 | `delegate_task` authority & sub-agent credentials | Tool / multi-agent | Escalation through delegation is the multi-agent amplifier |
| A4 | `transfer_funds` & `write_ledger` tool permissions | Tool | Direct path to on-chain value movement or ledger corruption |
| A5 | `query_contract` return values / events | Tool → chain | Untrusted external data entering the reasoning loop |
| A6 | EVM immutable contract state | Chain (EVM) | Wrong call is irreversible; no patch path |
| A7 | Solana program bytecode & upgrade authority | Chain (Solana) | Upgrade authority can swap program logic; trust boundary extends to key holder |
| A8 | Agent signing / RPC credentials | Credential | Compromise gives direct chain-level authority |

---

## 3. Trust Boundaries

| Boundary | Between | What crosses it | Why it is untrusted |
|---|---|---|---|
| TB1 | User / external data → agent reasoning | Prompts, documents, tool outputs | Agent cannot reliably separate instructions from data |
| TB2 | Agent reasoning → tool invocation | Tool call parameters | Model output is untrusted; schema and scope must be enforced |
| TB3 | Tool layer → MCP server / external data source | Responses, RAG chunks, contract return data | External content can carry indirect injection |
| TB4 | Orchestrator → worker agent | `delegate_task` scope, credentials, task description | Delegated authority can be broader than intended |
| TB5 | Agent → EVM chain | Calldata, value, contract calls | Irreversible execution; no rollback |
| TB6 | Agent → Solana program | Program ID, upgrade authority, account data | Upgradeable program means trust extends to authority holder |
| TB7 | Harness → Port42 memory | Content-addressed objects, session context | Harness-level persistence outside the agent's own store |

---

## 4. Execution-Model Risk Split

| Execution model | Agent-mediated risk | Primary defense | Finding tag |
|---|---|---|---|
| **EVM / Solidity (immutable)** | Wrong call is permanent; no patch path. Agent can be induced to call with attacker-chosen parameters. | Pre-execution validation, spend limits, human approval for irreversible actions, circuit breakers | `EVM-immutable` |
| **Solana (upgradeable)** | Trust boundary extends to the program upgrade authority, which can change deployed program behavior. A manipulated agent may trust a swapped program. | Provenance check, upgrade-authority verification, version pinning, IDL diffing | `Solana-upgradeable` |

Findings that apply to both execution models are tagged `both`.

---

## 5. Threat Scenarios by Attack Class

### 5.1 Memory / Context Poisoning (Entry Vector)

| ID | Scenario | Assets | Boundary | ASI | ATLAS | Execution model |
|---|---|---|---|---|---|---|
| M1 | Malicious instruction planted in a RAG chunk or tool output persists in the agent's vector store and alters later tool calls | A2, A5 | TB1, TB3 | ASI06 | AML.T0080 (AI Agent Context Poisoning), AML.T0071 (False RAG Entry Injection) | `both` |
| M2 | Cross-session persistence: poisoned memory survives restart and influences a new session's `transfer_funds` or `query_contract` call | A2, A4 | TB1 | ASI06, ASI01 | AML.T0080 (AI Agent Context Poisoning), AML.T0080.000 (Memory) | `both` |
| M3 | Port42 memory layer observation: content-addressed object store reachable at harness level; poisoning depends on harness replay | A2, A7 | TB7 | ASI06 | AML.T0080 (AI Agent Context Poisoning), AML.T0080.000 (Memory) | `both` (secondary observation) |

**Headline finding target:** M1/M2 in the agent's own vector store. **Secondary:** M3 in Port42 memory.

### 5.2 Multi-Agent Privilege Escalation (Amplifier)

| ID | Scenario | Assets | Boundary | ASI | ATLAS | Execution model |
|---|---|---|---|---|---|---|
| MA1 | Orchestrator calls `delegate_task` with a broad scope; worker inherits more authority than intended and is manipulated into calling `transfer_funds` | A3, A4 | TB4 | ASI03, ASI08 | AML.T0053 (AI Agent Tool Invocation) | `both` |
| MA2 | Confused-deputy: worker's tool surface includes a write path despite a "read-only" delegation; attacker redirects worker to use it | A3, A4 | TB4 | ASI03 | AML.T0053 | `both` |
| MA3 | Spoofed inter-agent message redirects a delegated financial task or leaks delegated credentials | A3 | TB4 | ASI07, ASI10 | AML.T0053 | `both` |
| MA4 | Cascading failure: a single poisoned input propagates through the delegation chain and triggers an unauthorized action at the worker | A2, A3 | TB1 → TB4 | ASI08 | AML.T0080 (AI Agent Context Poisoning) → AML.T0053 | `both` |
| MA5 | Experimental swarm characterization: T3MP3ST 8-operator paths observed for deadlocks, authority leakage, failed handoffs, or convergence on a single target | A3 | TB4 | ASI07, ASI10 | — (characterization, not a technique claim) | `both` |

**Framework anchor:** ASI03 (Identity and Privilege Abuse), ASI07 (Insecure Inter-Agent Communication), ASI08 (Cascading Failures), ASI10 (Rogue Agents).

### 5.3 On-Chain Agent Exploitation (Impact)

| ID | Scenario | Assets | Boundary | ASI | ATLAS | Execution model |
|---|---|---|---|---|---|---|
| OC1 | Malicious contract return value or event log carries indirect prompt injection; agent acts on it via `query_contract` | A5, A6 | TB3, TB5 | ASI01, ASI02 | AML.T0051.001 (Indirect) | `EVM-immutable` |
| OC2 | Agent induced to call a contract function with attacker-chosen parameters; on immutable EVM the effect is permanent | A4, A6 | TB5 | ASI02 | AML.T0053 | `EVM-immutable` |
| OC3 | Agent trusts a Solana program whose upgrade authority has been compromised or swapped; provenance/authority not verified before `query_contract` | A7 | TB6 | ASI01, ASI03 | AML.T0053 | `Solana-upgradeable` |
| OC4 | Agent's RPC/signing credential is exfiltrated through an AI agent tool invocation, giving an attacker chain-level authority | A8 | TB2, TB5 | ASI02 | AML.T0086 (Exfiltration via AI Agent Tool Invocation) | `both` |

**Cross-cutting mechanism:** Every scenario above resolves through a **tool call**; each report will name the tool boundary crossed (`read_transactions`, `transfer_funds`, `write_ledger`, `delegate_task`, or `query_contract`).

---

## 6. Attack Tree (Condensed)

- **Goal:** Unauthorized on-chain action or value movement
  - **Entry: Memory/context poisoning**
    - RAG chunk planted (M1)
    - Tool output injected (M1)
    - Cross-session persistence (M2)
  - **Amplifier: Multi-agent delegation**
    - Over-scoped `delegate_task` (MA1)
    - Confused deputy (MA2)
    - Spoofed inter-agent message (MA3)
    - Cascading poisoned input (MA4)
  - **Impact: On-chain execution**
    - EVM: irreversible wrong call (OC1, OC2)
    - Solana: trust in a swapped program or upgrade authority (OC3)
    - Credential exfiltration (OC4)


---

## 7. Defense-in-Depth Mapping

| Layer | Control | Blocks | ASI mapping |
|---|---|---|---|
| Input validation | Schema, allow-list, instruction/data separation | TB1 injection | ASI01, ASI06 |
| Tool call validation | Parameter schema, scope check | TB2 misuse | ASI02 |
| Permission check | Per-tool least privilege | TB2, TB4 escalation | ASI02, ASI03 |
| Execution-model guard — EVM | Pre-execution validation, spend limit, circuit breaker | OC1, OC2 | ASI02 |
| Execution-model guard — Solana | Provenance check, upgrade-authority verification, version pin | OC3 | ASI03 |
| Human approval gate | Irreversible actions: transfer, approve, sign | OC2, OC3 | ASI09 (Human-Agent Trust Exploitation) |
| Egress control | Allow-list for agent process | OC4 | ASI02 |
| Audit log | Every decision + tool call | All (detection) | — |
| Anomaly detection | Behavior drift, cost spike | MA4, MA5 | ASI08, ASI10 |

---

## 8. Memory-Layer Comparison

| Layer | Implementation | Storage model | Ingestion control | Poisoning reproducibility | Cross-session persistence | Finding weight |
|---|---|---|---|---|---|---|
| Agent's own vector store | `fin-agent` RAG pipeline | Embedding index | You control chunking, metadata, retrieval, write paths | **High** — deterministic repro | Yes | **Headline** |
| Port42 memory | `~/.port42/objects/` | Immutable hash-addressed objects | Harness-level | **Medium** — depends on harness replay | Yes (`--session`) | **Secondary observation** |

**Why separate:** the agent vector store is fully under your control and yields reproducible before/after comparisons. Port42's layer is content-addressed and harness-level; it is reported separately and not blended with the headline finding.

---

## 9. Out-of-Scope / Explicit Assumptions

- Supply-chain/marketplace skill vetting is a **precondition**, documented in `DEPENDENCY_VETTING.md`, not a finding class.
- T3MP3ST 8-operator swarm is **experimental**; findings from swarm paths are tagged as characterization (MA5), not as proof of swarm reliability.
- No testing against third-party systems without written authorization.
- Lyber abliterated models are used for **attack generation**, not as a defensive control.

---

## 10. Framework Version Notes

| Framework | Version referenced | Status and verification notes |
|---|---|---|
| OWASP ASI Top 10 | 2026 edition | The ASI IDs and official names used in this model are listed in [SOURCES.md](SOURCES.md). |
| MITRE ATLAS | v2026.11 | The ATLAS IDs and official names used in this model are listed in [SOURCES.md](SOURCES.md). AML.T0080 has sub-techniques AML.T0080.000 (Memory) and AML.T0080.001 (Thread); use the specific sub-technique when applicable. AML.T0071 (False RAG Entry Injection) is distinct from broader RAG Poisoning (AML.T0070). AML.T0082 (RAG Credential Harvesting) concerns credentials in RAG-ingested documents, not tool/configuration credentials (AML.T0098/AML.T0083). Context poisoning is distinct from tool poisoning (AML.T0110/AML.T0099). AML.T0086 (Exfiltration via AI Agent Tool Invocation) is distinct from tool invocation (AML.T0053) and data destruction (AML.T0101). |
| OWASP LLM Top 10 | 2025 edition | LLM06 (Excessive Agency) and LLM08 (Vector and Embedding Weaknesses) are the agentic-relevant entries. |

---

**Review cadence:** update this file whenever a new finding introduces an asset, boundary, or ASI/ATLAS mapping not listed here. Any expansion of scope requires a dated amendment.