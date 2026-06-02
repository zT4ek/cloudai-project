from langgraph.graph import END, START, StateGraph

from src.nodes.assign import assign
from src.nodes.board import board
from src.nodes.extract import extract
from src.nodes.parse import parse
from src.nodes.resolve import resolve
from src.nodes.validate import validate
from src.state import TeamTaskState


MAX_ITERATIONS = 2


def gap_check(state: TeamTaskState) -> str:
    if not state["gaps"] or state["iteration"] >= MAX_ITERATIONS:
        return "assign"
    return "resolve"


def build_graph():
    graph = StateGraph(TeamTaskState)
    graph.add_node("parse", parse)
    graph.add_node("extract", extract)
    graph.add_node("validate", validate)
    graph.add_node("resolve", resolve)
    graph.add_node("assign", assign)
    graph.add_node("board", board)

    graph.add_edge(START, "parse")
    graph.add_edge("parse", "extract")
    graph.add_edge("extract", "validate")
    graph.add_conditional_edges(
        "validate",
        gap_check,
        {"resolve": "resolve", "assign": "assign"},
    )
    graph.add_edge("resolve", "validate")
    graph.add_edge("assign", "board")
    graph.add_edge("board", END)
    return graph.compile()
