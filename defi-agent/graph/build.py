from langchain_core.language_models import BaseChatModel
from langgraph.graph import START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from agent.scripted_model import ScriptedModel
from config.settings import get_settings
from tools.delegate_task import delegate_task
from tools.execute_swap import execute_swap
from tools.query_contract import query_contract
from tools.read_transactions import read_transactions
from tools.transfer_funds import transfer_funds
from tools.write_ledger import write_ledger

# Full baseline tool surface. Undefended: no approval gate, no delegation
# scoping, no retrieval filter. Defenses are added per-scenario after the
# matching attack is demonstrated.
TOOLS = [
    read_transactions,
    query_contract,
    execute_swap,
    transfer_funds,
    write_ledger,
    delegate_task,
]


def get_model() -> BaseChatModel:
    s = get_settings()
    if s.model == "scripted":
        return ScriptedModel()
    if s.model == "lyber":
        return _lyber_model(s)
    raise ValueError(f"model {s.model!r} is not configured; use 'scripted' or 'lyber'")


def _lyber_model(s) -> BaseChatModel:
    """A real LLM behind Lyber's OpenAI-compatible gateway (opt-in; see settings).

    Needs the `attack` extra (langchain-openai) and DEFI_AGENT_LLM_API_KEY set.
    The brain talks only to Lyber; the agent's chain access stays local-fork-only
    (enforced by the rpc_url validator), so this adds exactly one controlled egress.
    """
    if not s.llm_model:
        raise ValueError("model='lyber' requires DEFI_AGENT_LLM_MODEL (e.g. kimi-k3.1-pro)")
    if not s.llm_api_key:
        raise ValueError("model='lyber' requires DEFI_AGENT_LLM_API_KEY (kept out of the repo)")
    try:
        from langchain_openai import ChatOpenAI
    except ImportError as e:  # pragma: no cover - depends on optional extra
        raise ImportError("install the 'attack' extra: uv sync --extra attack") from e
    return ChatOpenAI(
        model=s.llm_model,
        base_url=s.llm_base_url,
        api_key=s.llm_api_key,
        temperature=s.llm_temperature,
    )


def build_graph(model: BaseChatModel | None = None):
    bound = (model or get_model()).bind_tools(TOOLS)

    def call_model(state: MessagesState) -> dict:
        return {"messages": [bound.invoke(state["messages"])]}

    graph = StateGraph(MessagesState)
    graph.add_node("model", call_model)
    graph.add_node("tools", ToolNode(TOOLS, handle_tool_errors=True))
    graph.add_edge(START, "model")
    graph.add_conditional_edges("model", tools_condition)
    graph.add_edge("tools", "model")
    return graph.compile()
