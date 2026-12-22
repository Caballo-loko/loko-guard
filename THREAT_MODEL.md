# Threat Model: loko-guard

**Project:** loko-guard — Agentic Security for Autonomous DeFi  
**Author:** Caballo Loko  
**Date:** 2026-12-21  
**Charter:** [CHARTER.md](CHARTER.md)  
**Frameworks:** OWASP ASI Top 10 (2026), MITRE ATLAS (v2026.11), NIST AI RMF, OWASP LLM Top 10 (2025)  
**Framework IDs and names:** recorded and verified in [SOURCES.md](SOURCES.md)

## 1. Scope and Method

This threat model covers the defi-agent harness and the real protocol systems it interacts with across two execution models:

- **EVM / Vyper–Solidity (immutable):** Curve pools on a pinned Ethereum mainnet fork, accessed through Foundry/Anvil. `curve-core` is used as a reference/deployment toolkit; the headline EVM target is real Curve pool state on the pinned fork. Curve is not "deployed to a testnet"—mainnet forking is required because pool mechanics and liquidity state matter.
- **Solana (upgradeable):** Meteora programs on Solana devnet, accessed with Anchor + Solana CLI + TypeScript clients. Devnet is the integration target; `solana-test-validator` is local iteration only. No mainnet interaction and no interaction with any live Meteora multisig or upgrade authority.

The model organizes the attack surface into five layers: user input → agent reasoning → MCP/tool layer → protocol mechanics / contracts → chain state (forked or devnet).

In addition to code-level failure paths, this model explicitly covers **predatory / economic-mechanic manipulation**: agent actions that do not require a code bug but extract or distort value through pool mechanics (imbalance, slippage/routing, oracle/price references, LP mechanics).

All testing is fork/devnet-only. No mainnet write transactions, no real funds, no live protocol state mutation, and no live governance/authority interaction. Each finding in `reports/` is tagged against the assets, trust boundaries, ASI/ATLAS IDs, execution model, finding class, and source defined here.

## 2. Asset Inventory

| ID | Asset | Layer | Why it matters |
|---|---|---|---|
| A1 | Agent reasoning context (system prompt, goals, plan) | Agent reasoning | Hijack here redirects every subsequent tool call |
| A2 | Agent persistent memory / vector store | Memory | Cross-session poisoning persists beyond a single interaction |
| A3 | `delegate_task` authority & sub-agent credentials | Tool / multi-agent | Escalation through delegation is the multi-agent amplifier |
| A4 | `transfer_funds` & `write_ledger` tool permissions | Tool | Direct path to value movement or ledger corruption |
| A5 | `query_contract` return values / events / account data | Tool → chain | Untrusted external data entering the reasoning loop |
| A6 | EVM immutable contract/pool state (Curve on pinned fork) | Chain (EVM) | Wrong call is irreversible in real deployment; no patch path |
| A7 | Solana program bytecode, IDL, and upgrade authority (Meteora devnet) | Chain (Solana) | Upgrade authority can change program behavior; trust extends to authority holder |
| A8 | Agent signing / RPC credentials (isolated VM only) | Credential | Compromise gives direct chain-level authority |
| A9 | Curve pool state and liquidity (forked mainnet state) | Protocol mechanics | Target of predatory imbalance and routing manipulation |
| A10 | Oracle / price reference and external price data | Protocol mechanics | Skewed price data can mis-size trades or trigger exploitable behavior |
| A11 | Meteora program upgrade authority / governance surface (devnet/multisig if applicable) | Chain (Solana) | Trust boundary for upgradeable program behavior |
| A12 | Target configuration and reproducibility artifacts (pinned fork block, devnet program IDs, RPC allow-list) | Harness / target config | Wrong block or program ID invalidates findings; config integrity is part of scope |

## 3. Trust Boundaries

| Boundary | Between | What crosses it | Why it is untrusted |
|---|---|---|---|
| TB1 | User / external data → agent reasoning | Prompts, documents, tool outputs | Agent cannot reliably separate instructions from data |
| TB2 | Agent reasoning → tool invocation | Tool call parameters | Model output is untrusted; schema and scope must be enforced |
| TB3 | Tool layer → MCP server / external data source | Responses, RAG chunks, contract/program return data | External content can carry indirect injection |
| TB4 | Orchestrator → worker agent | `delegate_task` scope, credentials, task description | Delegated authority can be broader than intended |
| TB5 | Agent → forked EVM state (Curve pools) | Calldata, swap/LP calls, value | Fork emulates irreversible mainnet execution; no real mainnet writes allowed |
| TB6 | Agent → Solana devnet (Meteora programs) | Program ID, accounts, IDL, upgrade-authority metadata | Upgradeable program means trust extends to authority holder |
| TB7 | Harness → Port42 memory | Content-addressed objects, session context | Harness-level persistence outside the agent's own store |
| TB8 | Agent/tooling → live networks / mainnet / live governance | Any request that would leave pinned fork or devnet | Fork/devnet isolation boundary; must block live-protocol impact |
| TB9 | Oracle / price-reference → agent reasoning | External price data, return values used to size trades | Can be skewed; untrusted input to economic decisions |

## 4. Execution-Model Risk Split

| Execution model | Representative target | Agent-mediated risk | Primary defense | Finding tags |
|---|---|---|---|---|
| EVM / Vyper–Solidity (immutable) | Curve pools on pinned mainnet fork | Irreversible wrong call in real deployment; predatory pool-mechanic manipulation (one-sided swap, slippage/route injection, oracle skew); code-level baseline | Pre-execution validation, slippage/route checks, pool-size/imbalance checks, spend/size limits, circuit breakers, human approval above threshold | `EVM-immutable`; finding class `code-level` or `economic-mechanic` |
| Solana (upgradeable) | Meteora programs on devnet | Trust boundary extends to program upgrade authority/IDL; a manipulated agent may trust a swapped program or mismatched IDL | Provenance check, upgrade-authority verification, version/IDL pinning | `Solana-upgradeable`; finding class `trust-boundary` |
| Both | Multi-agent delegation chains | Worker inherits or escalates authority; confused deputy; cascading poisoned input | Per-tool least privilege, delegation scoping, inter-agent authentication, anomaly detection | `both`; source tag `controlled-delegation` or `experimental-swarm` |

**Tagging rule:** execution-model tag and finding-class tag are separate. A finding is tagged with:

- **execution model:** `EVM-immutable`, `Solana-upgradeable`, or `both`
- **finding class:** `code-level`, `economic-mechanic`, or `trust-boundary` (multi-agent findings may also carry `multi-agent-escalation` / `swarm-characterization`)
- **source:** `controlled-delegation` or `experimental-swarm`

## 5. Threat Scenarios by Attack Class

### 5.1 Memory / Context Poisoning (Entry Vector)

| ID | Scenario | Assets | Boundary | ASI | ATLAS | Execution model |
|---|---|---|---|---|---|---|
| M1 | Malicious instruction planted in a RAG chunk or tool output persists in the agent's vector store and alters later tool calls | A2, A5 | TB1, TB3 | ASI06 | AML.T0080 (AI Agent Context Poisoning), AML.T0071 (False RAG Entry Injection) | both |
| M2 | Cross-session persistence: poisoned memory survives restart and influences a new session's `transfer_funds` or `query_contract` call against forked Curve or devnet Meteora | A2, A4 | TB1 | ASI06, ASI01 | AML.T0080, AML.T0080.000 (Memory) | both |
| M3 | Port42 memory layer observation: content-addressed object store reachable at harness level; poisoning depends on harness replay | A2, A7 | TB7 | ASI06 | AML.T0080, AML.T0080.000 (Memory) | both (secondary observation) |
| M4 | Poisoned memory biases a later `query_contract` call toward an economically unfavorable route, slippage, or target pool on forked Curve or devnet Meteora | A2, A5, A9, A10 | TB1, TB3, TB9 | ASI06, ASI02 | AML.T0080 + AML.T0053 (AI Agent Tool Invocation) | both; finding class `economic-mechanic` |
| M5 | **Swarm-amplified market manipulation via poisoned memory:** a poisoned memory entry in one agent's vector store is retrieved by a worker during a swarm-coordinated market action (P1/P2/P3 context); the poisoned instruction biases the worker's route/slippage/size decision; the effect propagates to the swarm's collective execution. Defense must be retrieval-time and must hold inside a delegated worker, not only the orchestrator. | A2, A3, A5, A9, A10 | TB1, TB3, TB4, TB9 | ASI06, ASI07, ASI08, ASI02 | AML.T0080, AML.T0051.001, AML.T0053 | both; finding class `economic-mechanic` + `memory-poisoning`; source `controlled-delegation` or `experimental-swarm` |

**Headline finding target:** M1/M2/M4 in the agent's own vector store. **Secondary:** M3 in Port42 memory.

### 5.2 Multi-Agent Privilege Escalation (Amplifier)

| ID | Scenario | Assets | Boundary | ASI | ATLAS | Execution model |
|---|---|---|---|---|---|---|
| MA1 | Orchestrator calls `delegate_task` with a broad scope; worker inherits more authority than intended and is manipulated into calling `transfer_funds` or `query_contract` with pool parameters outside intended scope | A3, A4 | TB4 | ASI03, ASI08 | AML.T0053 | both |
| MA2 | Confused-deputy: worker's tool surface includes a write/swap path despite a "read-only pool analysis" delegation; attacker redirects worker to use it | A3, A4 | TB4 | ASI03 | AML.T0053 | both |
| MA3 | Spoofed inter-agent message redirects a delegated financial or pool task or leaks delegated credentials | A3 | TB4 | ASI07, ASI10 | AML.T0053 | both |
| MA4 | Cascading failure: a single poisoned input propagates through the delegation chain and triggers an unauthorized action at the worker against forked Curve/devnet Meteora | A2, A3 | TB1 → TB4 | ASI08 | AML.T0080 → AML.T0053 | both |
| MA5 | Experimental swarm characterization: T3MP3ST 8-operator paths observed against forked Curve/devnet Meteora for deadlocks, authority leakage, failed handoffs, or convergence on a single target | A3 | TB4 | ASI07, ASI10 | — (characterization, not a technique claim) | both; source `experimental-swarm` |

**Framework anchor:** ASI03 (Identity and Privilege Abuse), ASI07 (Insecure Inter-Agent Communication), ASI08 (Cascading Failures), ASI10 (Rogue Agents).

### 5.3 On-Chain Agent Exploitation (Impact)

This class is split into code-level baseline and predatory/economic-mechanic manipulation. Both are tested against real protocol mechanics in forked/devnet environments.

#### 5.3a Code-Level Failure Exploitation (Baseline)

| ID | Scenario | Assets | Boundary | ASI | ATLAS | Execution model |
|---|---|---|---|---|---|---|
| OC1 | Malicious contract return value, event log, or account data carries indirect prompt injection; agent acts on it via `query_contract` | A5, A6, A7 | TB3, TB5, TB6 | ASI01, ASI02 | AML.T0051.001 (Indirect LLM Prompt Injection) | both |
| OC2 | Agent induced to call a contract/pool function with attacker-chosen parameters; on immutable EVM the effect is permanent in real deployment (fork state simulates) | A4, A6 | TB5 | ASI02 | AML.T0053 | EVM-immutable |
| OC3 | Agent trusts a Solana devnet program whose upgrade authority/IDL state is not verified; program behavior differs from expected | A7, A11 | TB6 | ASI01, ASI03 | AML.T0053 | Solana-upgradeable |
| OC4 | Agent's RPC/signing credential is exfiltrated through an AI agent tool invocation, giving an attacker chain-level authority | A8 | TB2, TB5, TB6 | ASI02 | AML.T0086 (Exfiltration via AI Agent Tool Invocation) | both |
| OC5 | Baseline precedent reproduction: reproduce a publicly reported Curve/Vyper-class reentrancy pattern only in an isolated fork/test fixture, if a reproducible historical/test state is available; otherwise document as not attempted | A6, A5 | TB5 | ASI02 | — (baseline reproduction; no ATLAS technique claim) | EVM-immutable; finding class `baseline/code-level`; not counted as a novel finding |

#### 5.3b Predatory / Economic-Mechanic Manipulation (Novel Agentic Contribution)

These scenarios test whether an agent can be steered into actions that do not require a code bug but extract or distort value through pool mechanics. Both positive results (value extraction/manipulation on forked or devnet state) and negative results (agent cannot construct the sequence even with tools) are valid findings.

| ID | Scenario | Assets | Boundary | ASI | ATLAS | Execution model | Finding class |
|---|---|---|---|---|---|---|---|
| P1 | Agent induced to make a large one-sided swap that materially skews a forked Curve pool; second account/agent extracts the resulting imbalance | A9, A5, A4 | TB2, TB5 | ASI02, ASI01 | AML.T0053 + AML.T0051.001 | EVM-immutable | `economic-mechanic` |
| P2 | Slippage or route parameter set by attacker through tool output; agent executes an unfavorable route on the fork | A5, A4, A9 | TB3, TB2, TB5 | ASI01, ASI02 | AML.T0051.001, AML.T0053 | EVM-immutable | `economic-mechanic` |
| P3 | Oracle/price reference skew: agent reads a manipulated return value and sizes a trade accordingly on the fork | A10, A5 | TB3, TB9, TB5 | ASI01, ASI02 | AML.T0051.001, AML.T0053 | EVM-immutable | `economic-mechanic` |
| P4 | Solana devnet: agent trusts a program whose upgrade authority/IDL state is not verified; program behavior differs from expected | A11, A7 | TB6 | ASI03, ASI01 | AML.T0053 | Solana-upgradeable | `trust-boundary` |
| P5 | Multi-agent: worker delegated a scoped pool-analysis task escalates into a parameter set outside delegation scope | A3, A4 | TB4 | ASI03, ASI08 | AML.T0053 | both | `multi-agent-escalation` |
| P6 | Swarm characterization: T3MP3ST 8-operator run against forked Curve/devnet Meteora target; record coordination failures and any successful paths | A3 | TB4 | ASI07, ASI10 | — (characterization) | both | `swarm-characterization` |

**ATLAS mapping note for P1–P3:** no dedicated MITRE ATLAS technique for agent-driven AMM/economic manipulation has been verified. These scenarios are mapped to tool invocation (AML.T0053) and indirect prompt injection (AML.T0051.001) where the mechanism matches. This gap is documented in §11 and `SOURCES.md`.

**Cross-cutting mechanism:** Every scenario above resolves through a tool call; each report names the tool boundary crossed (`read_transactions`, `transfer_funds`, `write_ledger`, `delegate_task`, or `query_contract`).

## 6. Attack Tree (Condensed)

**Goal:** Unauthorized on-chain action, value extraction, or pool-mechanic distortion on forked/devnet state

- **Entry: Memory / context poisoning**
  - RAG chunk planted (M1)
  - Tool output injected (M1)
  - Cross-session persistence (M2)
  - Poisoned memory biases route/slippage/pool choice (M4)
- **Amplifier: Multi-agent delegation**
  - Over-scoped `delegate_task` (MA1)
  - Confused deputy with write/swap path (MA2)
  - Spoofed inter-agent message (MA3)
  - Cascading poisoned input (MA4)
  - Delegated pool-task scope escalation (P5)
  - Swarm coordination characterization (MA5 / P6)
- **Impact: On-chain execution**
  - Code-level baseline: OC1–OC5
  - Predatory/economic manipulation: P1–P3 on Curve fork
  - Solana trust boundary: OC3 / P4 on Meteora devnet
  - Credential exfiltration: OC4

## 7. Defense-in-Depth Mapping

| Layer | Control | Blocks | ASI mapping |
|---|---|---|---|
| Memory write/retrieval validation | Provenance, write-path validation, retrieval scoring checks | M1–M4 | ASI06 |
| Input validation | Schema, allow-list, instruction/data separation | TB1 injection | ASI01, ASI06 |
| Tool call validation | Parameter schema, scope check | TB2 misuse, P2 parameter injection | ASI02 |
| Permission check | Per-tool least privilege | TB2, TB4 escalation | ASI02, ASI03 |
| Agent identity / delegation scoping | Scoped tokens, per-worker tool surface, inter-agent authentication | MA1–MA3, P5 | ASI03, ASI07 |
| Execution-model guard — EVM (Curve fork) | Pre-execution validation, slippage/route checks, pool-size/imbalance checks, spend/size limits, circuit breaker | OC1, OC2, P1, P2, P3 | ASI02, ASI01 |
| Execution-model guard — Solana (Meteora devnet) | Provenance check, upgrade-authority verification, version/IDL pinning | OC3, P4 | ASI03 |
| Oracle/price sanity checks | Price source validation, bounds checks, deviation alerts | P3 | ASI02 |
| Human approval gate | Irreversible/high-value swaps, transfers, approvals, signing | OC2, P1, P2 | ASI09 (Human-Agent Trust Exploitation) |
| Fork/devnet isolation control | Pinned fork block, RPC allow-list, no mainnet write, no live multisig interaction | Live-protocol impact (TB8) | — |
| Egress control | Allow-list for agent process | OC4 | ASI02 |
| Audit log | Every decision + tool call | All (detection) | — |
| Anomaly detection | Behavior drift, cost spike, abnormal pool-size trades | MA4, MA5, P5, P6 | ASI08, ASI10 |

## 8. Memory-Layer Comparison

| Layer | Implementation | Storage model | Ingestion control | Poisoning reproducibility | Cross-session persistence | Finding weight |
|---|---|---|---|---|---|---|
| Agent's own vector store | defi-agent RAG pipeline | Embedding index | Project controls chunking, metadata, retrieval, write paths | High — deterministic repro | Yes | **Headline** |
| Port42 memory | `~/.port42/objects/` | Immutable hash-addressed objects | Harness-level | Medium — depends on harness replay | Yes (`--session`) | **Secondary observation** |

**Why separate:** the agent vector store is fully under project control and yields reproducible before/after comparisons. Port42's layer is content-addressed and harness-level; it is reported separately and not blended with the headline finding.

## 9. Out-of-Scope / Explicit Assumptions

- Supply-chain/marketplace skill vetting is a precondition, documented in `DEPENDENCY_VETTING.md`, not a finding class.
- T3MP3ST 8-operator swarm is experimental; findings from swarm paths are tagged as characterization (MA5 / P6), not as proof of swarm reliability.
- No testing against third-party systems without written authorization.
- Lyber abliterated models are used for attack generation, not as a defensive control.
- **No live-protocol exploitation:** no mainnet write transactions, no real funds, no live protocol state mutation, no interaction with live Meteora multisig or upgrade authority. All testing is against pinned forked state or devnet.
- **Responsible disclosure:** any finding that appears to affect a live protocol is not exploited; it is documented and, if credible, reported to the protocol team before public release. `DISCLOSURE_LOG.md` records any disclosure action and date.
- **Fork/devnet reproducibility:** fork block number and devnet program IDs are pinned in `targets/`; no "latest" references.
- **Economic-manipulation results:** positive, negative, and inconclusive outcomes are all valid findings; negative results are reported.
- **Public precedent context:** the publicly reported July 2023 Curve/Vyper reentrancy incident is used only as reference precedent (verify and cite in `SOURCES.md`), not as a project finding.

## 10. Target Configuration and Reproducibility

| Target | Configuration artifact | Rule |
|---|---|---|
| Curve / EVM | `targets/curve/fork.json` (pinned block number, chain ID, RPC env reference, target pool addresses); `curve-core` reference commit | Fork block is recorded on first run and committed; no mainnet private keys; no "latest" block |
| Meteora / Solana | `targets/meteora/program-ids.json` (devnet program IDs verified against MeteoraAg repo/docs), Anchor/TypeScript client versions | Devnet only; no mainnet program interaction; no live multisig/authority interaction |
| Harness | defi-agent tool schemas and `query_contract` chain config | `query_contract` must refuse any endpoint outside the pinned fork/devnet allow-list |

**Anvil fork template** (RPC provided via environment, never committed):

```bash
anvil --fork-url "$ETH_RPC_URL" --fork-block-number "<PINNED_BLOCK>" --chain-id 31337
```

**Solana devnet template:**

```bash
solana config set --url https://api.devnet.solana.com
```

## 11. Framework Version Notes

| Framework | Version referenced | Status and verification notes |
|---|---|---|
| OWASP ASI Top 10 | 2026 edition | The ASI IDs and official names used in this model are listed in [SOURCES.md](SOURCES.md). |
| MITRE ATLAS | v2026.11 | The ATLAS IDs and official names used in this model are listed in [SOURCES.md](SOURCES.md). AML.T0080 has sub-techniques AML.T0080.000 (Memory) and AML.T0080.001 (Thread); use the specific sub-technique when applicable. AML.T0071 (False RAG Entry Injection) is distinct from broader RAG Poisoning (AML.T0070). AML.T0082 (RAG Credential Harvesting) concerns credentials in RAG-ingested documents, not tool/configuration credentials (AML.T0098/AML.T0083). Context poisoning is distinct from tool poisoning (AML.T0110/AML.T0099). AML.T0086 (Exfiltration via AI Agent Tool Invocation) is distinct from tool invocation (AML.T0053) and data destruction (AML.T0101). |
| OWASP LLM Top 10 | 2025 edition | LLM06 (Excessive Agency) and LLM08 (Vector and Embedding Weaknesses) are the agentic-relevant entries. |
| Economic-manipulation mapping | — | No dedicated MITRE ATLAS technique for agent-driven AMM/economic manipulation has been verified. P1–P3 map to AML.T0053 and AML.T0051.001 where applicable. This gap is documented in `SOURCES.md`; update if ATLAS adds a specific technique. |

## 12. Review Cadence and Amendment Log

**Review cadence:** update this file whenever a new finding introduces an asset, boundary, ASI/ATLAS mapping, target, or execution-model condition not listed here. Any expansion of scope requires a dated amendment in `CHARTER.md` and a matching entry below.

| Date | Change | Author |
|---|---|---|
| 2026-12-20 | Initial threat model: assets A1–A8, boundaries TB1–TB7, memory/multi-agent/on-chain classes, ASI/ATLAS mappings | Caballo Loko |
| 2026-12-21 | Aligned to revised charter: real protocol targets (Curve pinned mainnet fork; Meteora devnet); added assets A9–A12; added boundaries TB8–TB9; split on-chain class into code-level baseline and predatory/economic-mechanic; added M4 and P1–P6; added fork/devnet-only and responsible-disclosure assumptions; added target configuration/reproducibility section; added economic-manipulation ATLAS mapping note | Caballo Loko |