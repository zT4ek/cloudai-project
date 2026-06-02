from unittest.mock import patch

from run import make_initial_state
from src.graph import build_graph, gap_check


def test_gap_check_routes_to_assign_without_gaps_or_after_limit():
    state = make_initial_state("", "2026-06-02")

    state["gaps"] = []
    assert gap_check(state) == "assign"

    state["gaps"] = [{"task_id": "T001", "type": "deadline"}]
    assert gap_check(state) == "resolve"

    state["iteration"] = 2
    assert gap_check(state) == "assign"


def test_graph_runs_to_board_with_mocked_extract():
    raw_text = "[오후 2:11] 영희 : 좋아, 내가 발표 자료 내일까지 만들게"

    def fake_extract(state):
        return {
            "tasks": [
                {
                    "id": "T001",
                    "content": "발표 자료 만들기",
                    "assignee": "영희",
                    "deadline_raw": "내일",
                    "deadline": None,
                    "priority": None,
                    "status": "needs_review",
                    "source_quote": "좋아, 내가 발표 자료 내일까지 만들게",
                    "resolution_quotes": [],
                }
            ]
        }

    with patch("src.graph.extract", fake_extract):
        result = build_graph().invoke(
            make_initial_state(raw_text, "2026-06-02"),
            {"recursion_limit": 20},
        )

    assert result["board"]["groups"][0]["assignee"] == "영희"
    assert result["board"]["groups"][0]["tasks"][0]["status"] == "confirmed"
