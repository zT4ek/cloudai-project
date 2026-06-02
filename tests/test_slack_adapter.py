from src.channel.slack_adapter import slack_messages_to_raw_text
from src.nodes.parse import parse


def _resolver(names):
    return lambda uid: names.get(uid, uid)


def test_adapter_output_is_parseable_ordered_and_cleaned():
    names = {"U1": "민수", "U2": "영희"}
    messages = [
        # 시간순서가 뒤섞여 있어도 ts 기준 정렬
        {"type": "message", "user": "U2", "text": "내가 <@U1> 도와줄게\n수욜까지", "ts": "100.2"},
        {"type": "message", "user": "U1", "text": "발표 자료 누가 만들지", "ts": "100.1"},
        # 입장 메시지·봇 메시지는 제외
        {"type": "message", "subtype": "channel_join", "user": "U1", "text": "joined", "ts": "100.0"},
        {"type": "message", "bot_id": "B1", "text": "bot says hi", "ts": "100.3"},
    ]

    raw = slack_messages_to_raw_text(messages, _resolver(names))
    out = parse({"raw_text": raw})

    assert out["members"] == ["민수", "영희"]
    assert [(m["speaker"], m["text"]) for m in out["messages"]] == [
        ("민수", "발표 자료 누가 만들지"),
        ("영희", "내가 민수 도와줄게 수욜까지"),  # 멘션→이름, 개행→공백
    ]


def test_adapter_resolves_link_label_and_skips_empty():
    names = {"U1": "민수"}
    messages = [
        {"type": "message", "user": "U1", "text": "문서 <https://x.com|여기> 참고", "ts": "1.0"},
        {"type": "message", "user": "U1", "text": "   ", "ts": "2.0"},  # 공백뿐 → 제외
    ]

    raw = slack_messages_to_raw_text(messages, _resolver(names))
    out = parse({"raw_text": raw})

    assert [m["text"] for m in out["messages"]] == ["문서 여기 참고"]
