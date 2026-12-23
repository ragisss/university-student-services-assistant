"""LangGraph router for deterministic student tools and cited policy retrieval."""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .rag import policy_retriever
from .rules import run_service_tool


class AssistantState(TypedDict, total=False):
    message: str
    student_id: str
    route: str
    service_result: dict
    citations: list[dict]
    answer: str
    model: str
    fallback: bool


def classify(state: AssistantState) -> dict:
    service_result = run_service_tool(state["student_id"], state["message"])
    if service_result is not None:
        return {"route": "service", "service_result": service_result}
    return {"route": "policy"}


def choose_route(state: AssistantState) -> str:
    return state.get("route", "policy")


def service_node(state: AssistantState) -> dict:
    return state["service_result"]


def retrieve_node(state: AssistantState) -> dict:
    return {
        "route": "policy_rag",
        "citations": policy_retriever.search(state["message"]),
    }


def extractive_answer_node(state: AssistantState) -> dict:
    citations = state.get("citations", [])
    if not citations:
        return {
            "answer": "I could not find a relevant policy passage. Try a more specific question or provide the policy source.",
            "model": "no-source",
            "fallback": True,
        }

    return {
        "answer": f"The most relevant policy passage says: {citations[0]['snippet']} [1]",
        "model": "extractive",
        "fallback": True,
    }


_graph_builder = StateGraph(AssistantState)
_graph_builder.add_node("classify", classify)
_graph_builder.add_node("service_tool", service_node)
_graph_builder.add_node("retrieve_policy", retrieve_node)
_graph_builder.add_node("extractive_answer", extractive_answer_node)
_graph_builder.add_edge(START, "classify")
_graph_builder.add_conditional_edges(
    "classify",
    choose_route,
    {"service": "service_tool", "policy": "retrieve_policy"},
)
_graph_builder.add_edge("service_tool", END)
_graph_builder.add_edge("retrieve_policy", "extractive_answer")
_graph_builder.add_edge("extractive_answer", END)
assistant_graph = _graph_builder.compile()


def answer_question(message: str, student_id: str = "STU-001") -> dict:
    """Run one question through the graph and return the assistant response."""
    state = assistant_graph.invoke({"message": message, "student_id": student_id})
    return {
        key: state[key]
        for key in ("answer", "route", "citations", "model", "fallback")
        if key in state
    }
