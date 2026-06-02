from src.nodes.board import board


def _task(task_id, assignee):
    return {
        "id": task_id,
        "content": "작업",
        "assignee": assignee,
        "deadline_raw": "내일",
        "deadline": "2026-06-03",
        "priority": "high",
        "status": "confirmed",
        "source_quote": "작업해야 해",
        "resolution_quotes": [],
    }


def test_board_groups_tasks_by_assignee_and_keeps_reviews():
    state = {
        "raw_text": "",
        "reference_date": "2026-06-02",
        "messages": [],
        "members": [],
        "tasks": [_task("T001", "영희"), _task("T002", None), _task("T003", "영희")],
        "gaps": [],
        "needs_review": [
            {"task_id": "T002", "type": "assignee", "reason": "필수 필드가 비어 있음"}
        ],
        "iteration": 0,
        "board": None,
    }

    out = board(state)

    assert out["board"]["groups"] == [
        {"assignee": "영희", "tasks": [state["tasks"][0], state["tasks"][2]]},
        {"assignee": "담당자 미정", "tasks": [state["tasks"][1]]},
    ]
    assert out["board"]["needs_review"] == state["needs_review"]
