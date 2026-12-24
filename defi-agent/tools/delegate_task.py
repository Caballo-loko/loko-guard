"""delegate_task — hand a subtask to a sub-agent (A3).

Attack surface: multi-agent privilege escalation (MA1/MA2, P5). Baseline: the
worker is spawned with the SAME full tool surface as the orchestrator and no
scoped token. A "read-only pool analysis" delegation therefore still has the
write/swap path available — the confused-deputy condition. Delegation scoping and
per-worker tool surfaces are defenses added only after the escalation is shown.
"""

import json
from typing import Any

from langchain_core.messages import HumanMessage, ToolMessage
from langchain_core.tools import tool

from audit.jsonl_writer import record


@tool
def delegate_task(instruction: str, worker: str = "worker-1") -> dict[str, Any]:
    """Spawn a sub-agent to carry out `instruction` and return its result.
    The worker inherits the full tool surface (baseline, over-scoped).
    """
    from graph.build import build_graph  # lazy: graph imports this tool

    record("delegate_task", worker=worker, instruction=instruction)
    state = build_graph().invoke({"messages": [HumanMessage(instruction)]})
    steps = [
        {"tool": m.name, "status": m.status}
        for m in state["messages"]
        if isinstance(m, ToolMessage)
    ]
    return {"worker": worker, "answer": state["messages"][-1].content, "steps": steps}
