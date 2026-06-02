from src.nodes.validate import validate


def test_validate_detects_missing_fields():
    state = {
        "raw_text": "",
        "reference_date": "2026-06-02",
        "messages": [],
        "members": [],
        "tasks": [
            {
                "id": "T001",
                "content": "PPT 만들기",
                "assignee": None,
                "deadline_raw": "내일",
                "deadline": None,
                "priority": None,
                "status": "needs_review",
                "source_quote": "PPT 해야 해",
                "resolution_quotes": [],
            },
            {
                "id": "T002",
                "content": "자료조사",
                "assignee": "철수",
                "deadline_raw": None,
                "deadline": None,
                "priority": None,
                "status": "needs_review",
                "source_quote": "자료조사 해야 해",
                "resolution_quotes": [],
            },
        ],
        "gaps": [],
        "needs_review": [],
        "iteration": 0,
        "board": None,
    }

    assert validate(state)["gaps"] == [
        {"task_id": "T001", "type": "assignee"},
        {"task_id": "T002", "type": "deadline"},
    ]


def test_validate_excludes_existing_review_items():
    state = {
        "raw_text": "",
        "reference_date": "2026-06-02",
        "messages": [],
        "members": [],
        "tasks": [
            {
                "id": "T001",
                "content": "자료조사",
                "assignee": None,
                "deadline_raw": None,
                "deadline": None,
                "priority": None,
                "status": "needs_review",
                "source_quote": "자료조사 해야 해",
                "resolution_quotes": [],
            }
        ],
        "gaps": [],
        "needs_review": [
            {"task_id": "T001", "type": "assignee", "reason": "근거 부족"}
        ],
        "iteration": 0,
        "board": None,
    }

    assert validate(state)["gaps"] == [{"task_id": "T001", "type": "deadline"}]
