from unittest.mock import patch

from src.nodes.extract import extract
from src.state import ExtractResult, ExtractedTask


def test_extract_maps_structured_output_to_tasks():
    state = {
        "raw_text": "",
        "reference_date": "2026-06-02",
        "messages": [
            {"speaker": "영희", "time": "오후 2:15", "text": "내가 PPT 할게 수욜까지"}
        ],
        "members": ["영희"],
        "tasks": [],
        "gaps": [],
        "needs_review": [],
        "iteration": 0,
        "board": None,
    }
    result = ExtractResult(
        tasks=[
            ExtractedTask(
                content="PPT 만들기",
                assignee="영희",
                deadline_raw="수욜까지",
                source_quote="내가 PPT 할게 수욜까지",
            ),
            ExtractedTask(
                content="자료조사",
                assignee=None,
                deadline_raw=None,
                source_quote="자료조사도 해야 해",
            ),
        ]
    )

    with patch("src.nodes.extract.build_extract_chain") as build_chain:
        build_chain.return_value.invoke.return_value = result
        out = extract(state)

    assert out["tasks"] == [
        {
            "id": "T001",
            "content": "PPT 만들기",
            "assignee": "영희",
            "deadline_raw": "수욜까지",
            "deadline": None,
            "priority": None,
            "status": "needs_review",
            "source_quote": "내가 PPT 할게 수욜까지",
            "resolution_quotes": [],
            "completed": False,
        },
        {
            "id": "T002",
            "content": "자료조사",
            "assignee": None,
            "deadline_raw": None,
            "deadline": None,
            "priority": None,
            "status": "needs_review",
            "source_quote": "자료조사도 해야 해",
            "resolution_quotes": [],
            "completed": False,
        },
    ]
    build_chain.return_value.invoke.assert_called_once_with(
        {
            "conversation": "[오후 2:15] 영희 : 내가 PPT 할게 수욜까지",
            "members": "영희",
        }
    )


def test_extract_marks_completed_only_with_real_quote():
    state = {
        "raw_text": "",
        "reference_date": "2026-06-02",
        "messages": [
            {"speaker": "영희", "time": "오후 5:00", "text": "배너 디자인은 방금 다 끝냈어"},
            {"speaker": "철수", "time": "오후 5:01", "text": "회의록은 내가 정리할게"},
        ],
        "members": ["영희", "철수"],
        "tasks": [],
        "gaps": [],
        "needs_review": [],
        "iteration": 0,
        "board": None,
    }
    result = ExtractResult(
        tasks=[
            ExtractedTask(
                content="배너 디자인",
                assignee="영희",
                source_quote="배너 디자인은 방금 다 끝냈어",
                completed=True,
                completion_quote="배너 디자인은 방금 다 끝냈어",
            ),
            ExtractedTask(
                content="회의록 정리",
                assignee="철수",
                source_quote="회의록은 내가 정리할게",
                completed=True,
                completion_quote="회의록 완료했어",
            ),
        ]
    )

    with patch("src.nodes.extract.build_extract_chain") as build_chain:
        build_chain.return_value.invoke.return_value = result
        out = extract(state)

    assert out["tasks"][0]["completed"] is True
    # completion_quote가 실제 대화에 없으면 완료로 처리하지 않는다
    assert out["tasks"][1]["completed"] is False


def test_extract_accepts_partial_sentence_completion_quote():
    state = {
        "raw_text": "",
        "reference_date": "2026-06-02",
        "messages": [
            {
                "speaker": "지은",
                "time": "오전 10:01",
                "text": "프로필 UI는 방금 다 끝냈어요. 이제 API 연동만 남았습니다.",
            },
        ],
        "members": ["지은"],
        "tasks": [],
        "gaps": [],
        "needs_review": [],
        "iteration": 0,
        "board": None,
    }
    result = ExtractResult(
        tasks=[
            ExtractedTask(
                content="프로필 UI",
                assignee="지은",
                source_quote="프로필 UI는 방금 다 끝냈어요. 이제 API 연동만 남았습니다.",
                completed=True,
                # 여러 문장 메시지 중 완료를 밝힌 한 문장만 인용
                completion_quote="프로필 UI는 방금 다 끝냈어요.",
            ),
        ]
    )

    with patch("src.nodes.extract.build_extract_chain") as build_chain:
        build_chain.return_value.invoke.return_value = result
        out = extract(state)

    assert out["tasks"][0]["completed"] is True
