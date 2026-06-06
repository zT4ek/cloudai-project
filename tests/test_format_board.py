import json

from src.channel.format_board import filter_board_by_assignee, format_board_blocks


def _task(task_id, content, assignee, deadline, deadline_raw, priority, status):
    return {
        "id": task_id,
        "content": content,
        "assignee": assignee,
        "deadline_raw": deadline_raw,
        "deadline": deadline,
        "priority": priority,
        "status": status,
        "source_quote": "",
        "resolution_quotes": [],
    }


def test_format_board_blocks_renders_groups_and_reviews():
    board = {
        "groups": [
            {
                "assignee": "영희",
                "tasks": [_task("T001", "PPT 만들기", "영희", "2026-06-03", "내일", "high", "confirmed")],
            },
            {
                "assignee": "담당자 미정",
                "tasks": [_task("T002", "자료조사", None, None, None, "low", "needs_review")],
            },
        ],
        "needs_review": [
            {"task_id": "T002", "type": "assignee", "reason": "근거 부족"}
        ],
    }

    blocks = format_board_blocks(board)

    assert blocks[0]["type"] == "header"
    blob = json.dumps(blocks, ensure_ascii=False)
    for token in ("영희", "PPT 만들기", "담당자 미정", "자료조사", "확인 필요", "근거 부족", "T002"):
        assert token in blob


def test_filter_board_by_assignee_keeps_only_that_person():
    board = {
        "groups": [
            {"assignee": "영희", "tasks": [_task("T001", "PPT", "영희", "2026-06-03", "내일", "high", "confirmed")]},
            {"assignee": "철수", "tasks": [_task("T002", "자료조사", "철수", None, None, "low", "needs_review")]},
        ],
        "needs_review": [
            {"task_id": "T002", "type": "deadline", "reason": "근거 부족"},
        ],
        "completed": [_task("T003", "배너", "영희", "2026-06-02", "오늘", "high", "confirmed")],
    }

    out = filter_board_by_assignee(board, "영희")

    assert [g["assignee"] for g in out["groups"]] == ["영희"]
    assert [t["id"] for t in out["completed"]] == ["T003"]
    # 철수의 T002 검토 항목은 빠진다
    assert out["needs_review"] == []


def test_format_board_blocks_renders_completed_section():
    board = {
        "groups": [],
        "needs_review": [],
        "completed": [
            _task("T001", "배너 디자인", "영희", "2026-06-03", "내일", "high", "confirmed")
        ],
    }

    blob = json.dumps(format_board_blocks(board), ensure_ascii=False)
    for token in ("완료", "배너 디자인", "영희"):
        assert token in blob


def test_format_board_blocks_without_reviews_has_no_review_header():
    board = {
        "groups": [
            {
                "assignee": "철수",
                "tasks": [_task("T001", "회의록", "철수", "2026-06-02", "오늘", "high", "confirmed")],
            }
        ],
        "needs_review": [],
    }

    blocks = format_board_blocks(board)

    assert "확인 필요" not in json.dumps(blocks, ensure_ascii=False)
