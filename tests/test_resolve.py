from unittest.mock import patch

from src.nodes.resolve import resolve
from src.state import ResolveDecision, ResolveResult


def _state():
    return {
        "raw_text": "",
        "reference_date": "2026-06-02",
        "messages": [
            {"speaker": "철수", "time": "오후 3:10", "text": "자료조사는 내가 할게"},
            {"speaker": "민수", "time": "오후 3:11", "text": "그럼 금요일까지 부탁해"},
        ],
        "members": ["철수", "민수"],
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
        "gaps": [
            {"task_id": "T001", "type": "assignee"},
            {"task_id": "T001", "type": "deadline"},
        ],
        "needs_review": [],
        "iteration": 0,
        "board": None,
    }


def test_resolve_fills_confident_decisions_with_existing_quote():
    result = ResolveResult(
        decisions=[
            ResolveDecision(
                task_id="T001",
                field="assignee",
                value="철수",
                confident=True,
                reason="화자가 맡겠다고 말함",
                source_quote="자료조사는 내가 할게",
            ),
            ResolveDecision(
                task_id="T001",
                field="deadline",
                value="금요일",
                confident=True,
                reason="기한 요청이 있음",
                source_quote="그럼 금요일까지 부탁해",
            ),
        ]
    )

    with patch("src.nodes.resolve.build_resolve_chain") as build_chain:
        build_chain.return_value.invoke.return_value = result
        out = resolve(_state())

    task = out["tasks"][0]
    assert task["assignee"] == "철수"
    assert task["deadline_raw"] == "금요일"
    assert task["resolution_quotes"] == ["자료조사는 내가 할게", "그럼 금요일까지 부탁해"]
    assert out["needs_review"] == []
    assert out["iteration"] == 1


def test_resolve_adds_review_when_quote_is_missing_or_decision_omitted():
    result = ResolveResult(
        decisions=[
            ResolveDecision(
                task_id="T001",
                field="assignee",
                value="영희",
                confident=True,
                reason="근거 문장이 실제 대화에 없음",
                source_quote="자료조사는 영희가 할게",
            ),
            ResolveDecision(
                task_id="T999",
                field="deadline",
                value="내일",
                confident=True,
                reason="없는 task",
                source_quote="그럼 금요일까지 부탁해",
            ),
        ]
    )

    with patch("src.nodes.resolve.build_resolve_chain") as build_chain:
        build_chain.return_value.invoke.return_value = result
        out = resolve(_state())

    assert out["tasks"][0]["assignee"] is None
    assert out["tasks"][0]["deadline_raw"] is None
    assert out["needs_review"] == [
        {
            "task_id": "T001",
            "type": "assignee",
            "reason": "근거 문장이 실제 대화에 없음",
        },
        {
            "task_id": "T001",
            "type": "deadline",
            "reason": "LLM이 보완 결정을 반환하지 않음",
        },
    ]


def test_resolve_accepts_partial_sentence_quote_but_rejects_fabricated():
    state = _state()
    state["messages"] = [
        {
            "speaker": "철수",
            "time": "오후 3:10",
            "text": "자료조사는 내가 할게. 다른 건 나중에 정하자.",
        },
    ]
    result = ResolveResult(
        decisions=[
            ResolveDecision(
                task_id="T001",
                field="assignee",
                value="철수",
                confident=True,
                reason="화자가 맡겠다고 말함",
                # 여러 문장 메시지 중 근거가 된 한 문장만 인용
                source_quote="자료조사는 내가 할게.",
            ),
            ResolveDecision(
                task_id="T001",
                field="deadline",
                value="금요일",
                confident=True,
                reason="지어낸 근거",
                source_quote="자료조사는 금요일까지 부탁해",
            ),
        ]
    )

    with patch("src.nodes.resolve.build_resolve_chain") as build_chain:
        build_chain.return_value.invoke.return_value = result
        out = resolve(state)

    task = out["tasks"][0]
    # 부분 문장 인용은 인정된다
    assert task["assignee"] == "철수"
    # 대화에 존재하지 않는 문장은 여전히 차단된다
    assert task["deadline_raw"] is None
    assert out["needs_review"] == [
        {"task_id": "T001", "type": "deadline", "reason": "지어낸 근거"}
    ]


def test_resolve_does_not_duplicate_existing_review():
    state = _state()
    state["needs_review"] = [
        {"task_id": "T001", "type": "assignee", "reason": "기존 검토"}
    ]
    result = ResolveResult(
        decisions=[
            ResolveDecision(
                task_id="T001",
                field="assignee",
                value=None,
                confident=False,
                reason="근거 부족",
                source_quote=None,
            ),
            ResolveDecision(
                task_id="T001",
                field="deadline",
                value=None,
                confident=False,
                reason="근거 부족",
                source_quote=None,
            ),
        ]
    )

    with patch("src.nodes.resolve.build_resolve_chain") as build_chain:
        build_chain.return_value.invoke.return_value = result
        out = resolve(state)

    assert out["needs_review"] == [
        {"task_id": "T001", "type": "assignee", "reason": "기존 검토"},
        {"task_id": "T001", "type": "deadline", "reason": "근거 부족"},
    ]
