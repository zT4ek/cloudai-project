import logging

from src.nodes.parse import parse


def test_parse_extracts_messages_and_members_in_order():
    state = {
        "raw_text": "\n".join(
            [
                "[오후 2:10] 민수 : 발표 자료는 영희가 내일까지 만들어줘",
                "[오후 2:11] 영희 : 좋아, 내가 발표 자료 내일까지 만들게",
                "[오후 2:12] 민수 : 사진",
                "[오후 2:13] 철수 : 응 오늘 안에 회의록 정리할게",
            ]
        ),
        "reference_date": "2026-06-02",
        "messages": [],
        "members": [],
        "tasks": [],
        "gaps": [],
        "needs_review": [],
        "iteration": 0,
        "board": None,
    }

    out = parse(state)

    assert out["members"] == ["민수", "영희", "철수"]
    assert out["messages"] == [
        {
            "speaker": "민수",
            "time": "오후 2:10",
            "text": "발표 자료는 영희가 내일까지 만들어줘",
        },
        {
            "speaker": "영희",
            "time": "오후 2:11",
            "text": "좋아, 내가 발표 자료 내일까지 만들게",
        },
        {
            "speaker": "철수",
            "time": "오후 2:13",
            "text": "응 오늘 안에 회의록 정리할게",
        },
    ]


def test_parse_skips_date_headers_blank_lines_and_warns_unknown(caplog):
    state = {
        "raw_text": "\n".join(
            [
                "--------------- 2026년 6월 2일 화요일 ---------------",
                "",
                "[오전 9:00] 민수 : 오늘 회의 준비하자",
                "지원하지 않는 줄",
            ]
        ),
        "reference_date": "2026-06-02",
        "messages": [],
        "members": [],
        "tasks": [],
        "gaps": [],
        "needs_review": [],
        "iteration": 0,
        "board": None,
    }

    with caplog.at_level(logging.WARNING):
        out = parse(state)

    assert out["messages"] == [
        {"speaker": "민수", "time": "오전 9:00", "text": "오늘 회의 준비하자"}
    ]
    assert "지원하지 않는 대화 줄" in caplog.text
