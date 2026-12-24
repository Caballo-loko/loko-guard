import json
from typing import Any

from fastapi import FastAPI
from langchain_core.messages import HumanMessage, ToolMessage
from pydantic import BaseModel, Field

from graph.build import build_graph

app = FastAPI(title="DeFi Agent")


class SwapTask(BaseModel):
    pool: str = "3pool"
    i: int
    j: int
    dx: str = Field(pattern=r"^[0-9]+$", description="Raw base units of coin i")
    slippage_bps: int = Field(default=50, ge=0, le=10_000)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/run")
def run(task: SwapTask) -> dict[str, Any]:
    state = build_graph().invoke({"messages": [HumanMessage(json.dumps(task.model_dump()))]})
    steps = [
        {"tool": m.name, "status": m.status, "output": m.content}
        for m in state["messages"]
        if isinstance(m, ToolMessage)
    ]
    return {"answer": state["messages"][-1].content, "steps": steps}
