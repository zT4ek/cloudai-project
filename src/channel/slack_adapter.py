"""Slack 메시지를 카카오톡 포맷(`[시각] 이름 : 본문`)으로 재조립해 parse에 넘긴다."""

import re
from datetime import datetime
from typing import Callable

# <@U123> 또는 <@U123|label> 형태의 멘션
_MENTION_RE = re.compile(r"<@([A-Z0-9]+)(?:\|[^>]+)?>")
# <https://...> 또는 <https://...|라벨> 형태의 링크
_LINK_RE = re.compile(r"<(https?://[^>|]+)(?:\|([^>]+))?>")


def _clean_text(text: str, resolve_name: Callable[[str], str]) -> str:
    """멘션→이름, 링크→라벨로 바꾸고 개행은 공백으로 합친다."""
    text = _MENTION_RE.sub(lambda m: resolve_name(m.group(1)), text)
    text = _LINK_RE.sub(lambda m: m.group(2) or m.group(1), text)
    return " ".join(text.split())


def _format_time(ts: str) -> str:
    return datetime.fromtimestamp(float(ts)).strftime("%H:%M")


def slack_messages_to_raw_text(
    messages: list[dict],
    resolve_name: Callable[[str], str],
) -> str:
    """conversations.history 목록을 ts 순으로 정렬해 raw_text로 만든다."""
    rows = []
    for msg in sorted(messages, key=lambda m: float(m.get("ts", 0))):
        if msg.get("type") != "message" or msg.get("subtype"):
            continue
        if "bot_id" in msg:  # 봇 메시지 제외
            continue
        user = msg.get("user")
        text = msg.get("text", "")
        if not user or not text:
            continue
        cleaned = _clean_text(text, resolve_name)
        if not cleaned:
            continue
        rows.append(f"[{_format_time(msg['ts'])}] {resolve_name(user)} : {cleaned}")
    return "\n".join(rows)
