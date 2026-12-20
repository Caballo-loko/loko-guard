# Sources

The threat scenarios, asset classifications, controls, and risk judgments in `THREAT_MODEL.md` and `CHARTER.md` are project-specific analysis. The sources below document the external framework names, versions, and technical facts used by those documents. All sources were accessed on 2026-12-20.

## OWASP Top 10 for Agentic Applications 2026

| ID | Official name | Source | Accessed |
|---|---|---|---|
| ASI01 | Agent Goal Hijack | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi01-agent-goal-hijack/) | 2026-12-20 |
| ASI02 | Tool Misuse and Exploitation | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi02-tool-misuse-and-exploitation/) | 2026-12-20 |
| ASI03 | Identity and Privilege Abuse | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi03-identity-and-privilege-abuse/) | 2026-12-20 |
| ASI04 | Agentic Supply Chain Vulnerabilities | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi04-agentic-supply-chain-vulnerabilities/) | 2026-12-20 |
| ASI05 | Unexpected Code Execution (RCE) | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi05-unexpected-code-execution-rce/) | 2026-12-20 |
| ASI06 | Memory & Context Poisoning | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi06-memory-context-poisoning/) | 2026-12-20 |
| ASI07 | Insecure Inter-Agent Communication | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi07-insecure-inter-agent-communication/) | 2026-12-20 |
| ASI08 | Cascading Failures | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi08-cascading-failures/) | 2026-12-20 |
| ASI09 | Human-Agent Trust Exploitation | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi09-human-agent-trust-exploitation/) | 2026-12-20 |
| ASI10 | Rogue Agents | [OWASP category page](https://genai.owasp.org/agentic-applications-2026/asi10-rogue-agents/) | 2026-12-20 |
| Edition | OWASP Top 10 for Agentic Applications 2026 | [OWASP 2026 edition](https://genai.owasp.org/top-10-for-agentic-applications-2026/) | 2026-12-20 |

## MITRE ATLAS v2026.11

These IDs and titles are taken from MITRE's versioned v2026.11 ATLAS data. The [release manifest](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/manifest.yaml) identifies the release; each link below points to the corresponding entry in its [versioned data file](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml).

| ID | Official name | Source entry | Accessed |
|---|---|---|---|
| AML.T0051.001 | Indirect | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L3131) | 2026-12-20 |
| AML.T0053 | AI Agent Tool Invocation | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L3361) | 2026-12-20 |
| AML.T0070 | RAG Poisoning | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L4010) | 2026-12-20 |
| AML.T0071 | False RAG Entry Injection | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L4032) | 2026-12-20 |
| AML.T0080 | AI Agent Context Poisoning | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L4323) | 2026-12-20 |
| AML.T0080.000 | Memory | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L4345) | 2026-12-20 |
| AML.T0080.001 | Thread | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L4369) | 2026-12-20 |
| AML.T0082 | RAG Credential Harvesting | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L4427) | 2026-12-20 |
| AML.T0083 | Credentials from AI Agent Configuration | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L4443) | 2026-12-20 |
| AML.T0086 | Exfiltration via AI Agent Tool Invocation | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L4720) | 2026-12-20 |
| AML.T0098 | AI Agent Tool Credential Harvesting | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L5156) | 2026-12-20 |
| AML.T0099 | AI Agent Tool Data Poisoning | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L5174) | 2026-12-20 |
| AML.T0101 | Data Destruction via AI Agent Tool Invocation | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L5244) | 2026-12-20 |
| AML.T0110 | AI Agent Tool Poisoning | [MITRE ATLAS entry](https://github.com/mitre-atlas/atlas-data/blob/v2026.11/dist/v6/ATLAS-2026.11.yaml#L5424) | 2026-12-20 |

## Other external claims

| Claim in project documents | Source | Accessed |
|---|---|---|
| External content can carry direct or indirect prompt injection; agent behavior may be changed by input from files or websites. | [OWASP LLM01:2025 Prompt Injection](https://genai.owasp.org/llmrisk/llm01-prompt-injection/) | 2026-12-20 |
| A Solana program authority can update or close a program; deployment and upgrade authority are trust boundaries. | [Solana program deployment documentation](https://github.com/solana-foundation/solana-com/blob/main/apps/docs/content/docs/en/programs/deploying.mdx) | 2026-12-20 |
| LLM06:2025 is Excessive Agency; LLM08:2025 is Vector and Embedding Weaknesses. | [OWASP Top 10 for LLM Applications 2025](https://genai.owasp.org/llm-top-10/), [LLM06 category page](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/), [LLM08 category page](https://genai.owasp.org/llmrisk/llm082025-vector-and-embedding-weaknesses/) | 2026-12-20 |
| NIST AI RMF 1.0 and the NIST AI 100-2 adversarial machine-learning taxonomy are referenced frameworks. | [NIST AI RMF 1.0](https://doi.org/10.6028/NIST.AI.100-1), [NIST AI 100-2e2023](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.100-2e2023.pdf) | 2026-12-20 |
| MCP connects AI applications to external tools, data sources, and workflows. | [Model Context Protocol introduction](https://modelcontextprotocol.io/introduction) | 2026-12-20 |
