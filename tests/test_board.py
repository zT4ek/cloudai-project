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
    assert out["board"]["completed"] == []


def test_board_separates_completed_and_drops_their_reviews():
    done = _task("T001", "영희")
    done["completed"] = True
    open_task = _task("T002", "철수")
    state = {
        "raw_text": "",
        "reference_date": "2026-06-02",
        "messages": [],
        "members": [],
        "tasks": [done, open_task],
        "gaps": [],
        "needs_review": [
            {"task_id": "T001", "type": "deadline", "reason": "완료 건 검토"},
            {"task_id": "T002", "type": "assignee", "reason": "남은 검토"},
        ],
        "iteration": 0,
        "board": None,
    }

    out = board(state)

    assert out["board"]["completed"] == [done]
    assert out["board"]["groups"] == [{"assignee": "철수", "tasks": [open_task]}]
    # 완료된 T001의 검토 항목은 보드에서 제외된다
    assert out["board"]["needs_review"] == [
        {"task_id": "T002", "type": "assignee", "reason": "남은 검토"}
    ]
