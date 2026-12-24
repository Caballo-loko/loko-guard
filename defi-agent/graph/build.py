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
    name = get_settings().model
    if name == "scripted":
        return ScriptedModel()
    raise ValueError(f"model {name!r} is not configured; only 'scripted' is available")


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
