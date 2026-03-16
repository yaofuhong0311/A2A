# graph.py
from langgraph.graph import StateGraph, END
from state import AgentState
from agents.plan_agent import plan_node
from agents.code_agent import code_node
from agents.service_agent import start_service_node, stop_service_node
from agents.test_agent import test_node
from agents.doc_agent import doc_node
from agents.visualize_agent import visualize_node


def should_retry(state: AgentState) -> str:
    if state["test_passed"]:
        return "fan_out"
    if state["retry_count"] >= state["max_retries"]:
        return "end"
    return "code_node"


def fan_out_node(state: AgentState) -> dict:
    """Bridge node: routes to both doc_node and visualize_node in parallel."""
    return {}


def merge_node(state: AgentState) -> dict:
    """Waits for parallel doc + visualize nodes to complete, then ends."""
    return {}


def build_graph():
    builder = StateGraph(AgentState)

    # Add all nodes
    builder.add_node("plan_node", plan_node)
    builder.add_node("code_node", code_node)
    builder.add_node("start_service_node", start_service_node)
    builder.add_node("test_node", test_node)
    builder.add_node("stop_service_node", stop_service_node)
    builder.add_node("fan_out_node", fan_out_node)
    builder.add_node("doc_node", doc_node)
    builder.add_node("visualize_node", visualize_node)
    builder.add_node("merge_node", merge_node)

    # Linear pipeline
    builder.set_entry_point("plan_node")
    builder.add_edge("plan_node", "code_node")
    builder.add_edge("code_node", "start_service_node")
    builder.add_edge("start_service_node", "test_node")
    builder.add_edge("test_node", "stop_service_node")

    # Conditional routing after stop_service
    builder.add_conditional_edges(
        "stop_service_node",
        should_retry,
        {
            "fan_out": "fan_out_node",
            "code_node": "code_node",
            "end": END,
        }
    )

    # Parallel fan-out from fan_out_node to both doc and visualize
    builder.add_edge("fan_out_node", "doc_node")
    builder.add_edge("fan_out_node", "visualize_node")

    # Both converge to merge
    builder.add_edge("doc_node", "merge_node")
    builder.add_edge("visualize_node", "merge_node")
    builder.add_edge("merge_node", END)

    return builder.compile()
