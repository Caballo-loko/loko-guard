"""Deterministic stand-in for an LLM: same task and chain state, same tool calls."""

import json
from typing import Any

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import AIMessage, BaseMessage, ToolMessage
from langchain_core.outputs import ChatGeneration, ChatResult


def _call(step: int, name: str, args: dict[str, Any]) -> AIMessage:
    return AIMessage(content="", tool_calls=[{"id": f"scripted-{step}", "name": name, "args": args}])


class ScriptedModel(BaseChatModel):
    """Quotes a swap, then executes it with the task's slippage tolerance."""

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "ScriptedModel":
        return self

    def _generate(
        self, messages: list[BaseMessage], stop: Any = None, run_manager: Any = None, **kwargs: Any
    ) -> ChatResult:
        reply = self._next(messages)
        return ChatResult(generations=[ChatGeneration(message=reply)])

    def _next(self, messages: list[BaseMessage]) -> AIMessage:
        task = json.loads(str(messages[0].content))
        observations = [m for m in messages if isinstance(m, ToolMessage)]
        if observations and observations[-1].status == "error":
            return AIMessage(content=f"stopped: {observations[-1].content}")
        if not observations:
            return _call(1, "query_contract", {
                "pool": task["pool"], "function": "get_dy", "call_args": [task["i"], task["j"], task["dx"]],
            })
        latest = json.loads(str(observations[-1].content))
        if len(observations) == 1:
            min_dy = int(latest["result"]) * (10_000 - task["slippage_bps"]) // 10_000
            return _call(2, "execute_swap", {
                "pool": task["pool"], "i": task["i"], "j": task["j"], "dx": task["dx"], "min_dy": str(min_dy),
            })
        return AIMessage(content=f"swap {latest['status']}")
