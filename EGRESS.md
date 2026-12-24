# Controlled Egress — the agent's one way out

**Project:** loko-guard · **Date:** 2026-12-24 · **Status:** spec (not yet wired)
**Owner:** Claude Code lane · **See:** [COORDINATION.md](COORDINATION.md) §6, [SCOPE_AND_AUTHORIZATION.md](SCOPE_AND_AUTHORIZATION.md)

## 1. Why this exists

The default agent brain is `scripted` (offline — no egress needed). Selecting
`model=lyber` ([defi-agent/graph/build.py](defi-agent/graph/build.py)) makes the
**target agent, which runs inside the `isolate_network: true` VM**, call a real
LLM over the internet (Lyber's OpenAI-compatible gateway). The VM has no outbound
route today, so this is the one deliberate, bounded hole we open — and nothing
else.

**Invariant we must preserve:** the agent may reach **exactly one** external
host (Lyber's API, TLS/443) and **nothing else**; chain access stays pinned to
the local fork; the VM stays otherwise isolated.

## 2. Design: host-side allowlisted CONNECT proxy

The control plane lives on the **host**, outside the thing being attacked. The VM
gets no general internet — only a route to a tiny forward proxy on the host, and
that proxy refuses every destination but Lyber's API.

```text
  ISOLATED VM                              HOST
  ┌────────────────────────┐              ┌────────────────────────────┐
  │ defi-agent (model=lyber)│  HTTPS_PROXY │ egress proxy (CONNECT only) │
  │  httpx/openai client ───┼──────────────► allowlist = {LYBER_API_HOST}│──► Lyber API :443
  │                         │  host bridge │  deny-by-default + audit log│
  │ chain → 127.0.0.1:8545 ─┼──┐           └────────────────────────────┘    (everything
  │  (NO_PROXY, stays local)│  │ local fork, never leaves the VM                else: DENY)
  └────────────────────────┘  └─ Anvil Curve fork
```

### Properties this buys us
- **TLS passthrough (CONNECT).** The proxy brokers the tunnel by SNI/host; it
  never decrypts. `DEFI_AGENT_LLM_API_KEY` travels inside the TLS session and is
  **never visible to the host or the proxy log**. The key lives only in the VM
  env and at Lyber.
- **Tamper-resistant allowlist.** The proxy is on the host, out of the VM's
  reach. A compromised agent cannot rewrite the allowlist or add a destination —
  it has no other route out.
- **Fail-closed.** Stop the proxy → the brain loses the LLM → the agent halts.
  Good default; also the kill switch.
- **Exfil-resistant.** A poisoned agent trying to POST data to an
  attacker-controlled host is denied (not on the allowlist) and logged.

### This is separate from the attack path
Two distinct, non-overlapping paths, and neither touches the other:
- **Outbound brain egress (this doc):** VM agent → host proxy → Lyber API.
- **Inbound attack path (unchanged):** Lyber drives the agent API from the host
  over the `:8080` SSH tunnel ([scripts/tunnel.sh](scripts/tunnel.sh)).

Port 42 still has **no** route to the VM. Nothing here changes that.

## 3. What gets wired (on approval)

1. **`scripts/egress-proxy`** — a minimal CONNECT proxy: deny-by-default,
   allowlist a single `LYBER_API_HOST`, bind the host's VM-facing bridge
   interface only, append-only audit log of allowed/denied CONNECTs. Kept small
   and reviewable (either ~40 lines of stdlib Python, run with `python3 -I`, or
   `tinyproxy` with `Allow`/`ConnectPort`/`Filter`). Added to
   [DEPENDENCY_VETTING.md](DEPENDENCY_VETTING.md).
2. **VM env** (`~/.config/loko-guard/env`, mode 600): `HTTPS_PROXY` →
   the host proxy; **`NO_PROXY=127.0.0.1,localhost`** so the Anvil RPC bypasses
   the proxy and stays local (critical — otherwise the fork call is denied).
3. **Fail-closed guard in code:** when `model == "lyber"`, refuse to start unless
   `HTTPS_PROXY` is set (a real brain with no proxy would mean uncontrolled
   egress). Add to [defi-agent/config/settings.py](defi-agent/config/settings.py).
4. **Authorization note:** record the single egress as a bounded, authorized
   exception to VM isolation in [SCOPE_AND_AUTHORIZATION.md](SCOPE_AND_AUTHORIZATION.md).

## 4. Prerequisite to verify before wiring

OrbStack `isolate_network: true` — confirm whether, and how, the VM can still
reach a port on the **host bridge** (it blocks VM↔VM and general internet; the
host route is what we need and must test). If it does **not** permit the host
bridge, the proxy must instead be reached over the existing SSH channel
(reverse-forward a host proxy port into the VM), which keeps the same allowlist
properties. Decide this against the live OrbStack behavior, not from assumption.

## 5. Residual risks (recorded, not hidden)

- The proxy is new trust surface — mitigated by keeping it tiny, stdlib/no-deps
  or a vetted package, host-side, audited.
- Allowlist by hostname trusts DNS resolution on the host; acceptable since the
  host is the operator's trusted machine. Pinning Lyber's IP set is a tightening
  option if warranted.
- A real brain can be *prompt-injected* into trying to exfil — that attempt is
  exactly what the deny-by-default log is meant to catch, and is itself a finding
  (feeds the War Room monitoring story).
