from datetime import date

from src.deadline import normalize_deadline
from src.nodes.assign import assign


def _task(task_id, assignee, deadline_raw):
    return {
        "id": task_id,
        "content": "작업",
        "assignee": assignee,
        "deadline_raw": deadline_raw,
        "deadline": None,
        "priority": None,
        "status": "needs_review",
        "source_quote": "작업해야 해",
        "resolution_quotes": [],
    }


def _state(tasks, needs_review=None):
    return {
        "raw_text": "",
        "reference_date": "2026-06-02",
        "messages": [],
        "members": [],
        "tasks": tasks,
        "gaps": [],
        "needs_review": needs_review or [],
        "iteration": 0,
        "board": None,
    }


def test_normalize_deadline_supported_expressions():
    reference = date.fromisoformat("2026-06-02")

    assert normalize_deadline("오늘", reference).isoformat() == "2026-06-02"
    assert normalize_deadline("내일까지", reference).isoformat() == "2026-06-03"
    assert normalize_deadline("금요일", reference).isoformat() == "2026-06-05"
    assert normalize_deadline("이번 주 수요일", reference).isoformat() == "2026-06-03"
    assert normalize_deadline("다음 주 수요일", reference).isoformat() == "2026-06-10"
    assert normalize_deadline("2026-06-20", reference).isoformat() == "2026-06-20"
    assert normalize_deadline("이번 주 월요일", reference) is None


def test_normalize_deadline_strips_time_of_day():
    reference = date.fromisoformat("2026-06-02")

    assert normalize_deadline("오늘 중", reference).isoformat() == "2026-06-02"
    assert normalize_deadline("오늘 중으로", reference).isoformat() == "2026-06-02"
    assert normalize_deadline("내일 오후", reference).isoformat() == "2026-06-03"
    assert normalize_deadline("목요일 오전까지", reference).isoformat() == "2026-06-04"


def test_normalize_deadline_strips_trailing_particles():
    reference = date.fromisoformat("2026-06-02")

    assert normalize_deadline("금요일까지는", reference).isoformat() == "2026-06-05"
    assert normalize_deadline("오늘은", reference).isoformat() == "2026-06-02"
    assert normalize_deadline("내일까지요", reference).isoformat() == "2026-06-03"
    assert normalize_deadline("내일 오후까지는", reference).isoformat() == "2026-06-03"
    # 문장 전체는 여전히 해석하지 않는다
    assert normalize_deadline("금요일까지는 끝낼 수 있어요", reference) is None


def test_assign_normalizes_deadline_priority_and_confirmed_status():
    out = assign(_state([_task("T001", "영희", "내일")]))

    assert out["tasks"][0]["deadline"] == "2026-06-03"
    assert out["tasks"][0]["priority"] == "high"
    assert out["tasks"][0]["status"] == "confirmed"
    assert out["needs_review"] == []


def test_assign_adds_review_for_unsupported_deadline():
    out = assign(_state([_task("T001", "영희", "다음 회의까지")]))

    assert out["tasks"][0]["deadline"] is None
    assert out["tasks"][0]["priority"] == "low"
    assert out["tasks"][0]["status"] == "needs_review"
    assert out["needs_review"] == [
        {
            "task_id": "T001",
            "type": "deadline_normalization",
            "reason": "지원하지 않는 기한 표현: 다음 회의까지",
        }
    ]


def test_assign_adds_missing_required_reviews_without_duplicates():
    out = assign(
        _state(
            [_task("T001", None, None)],
            [{"task_id": "T001", "type": "assignee", "reason": "기존 검토"}],
        )
    )

    assert out["tasks"][0]["status"] == "needs_review"
    assert out["needs_review"] == [
        {"task_id": "T001", "type": "assignee", "reason": "기존 검토"},
        {"task_id": "T001", "type": "deadline", "reason": "필수 필드가 비어 있음"},
    ]
