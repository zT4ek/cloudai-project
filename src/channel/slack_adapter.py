"""Slack 대화 기록을 기존 파이프라인 입력(raw_text)으로 변환한다.

핵심 설계: Slack 메시지를 기존 카카오톡 단일 행 포맷
`[시각] 이름 : 본문`으로 재조립해 그대로 `parse`에 넣는다. 이렇게 하면
graph/nodes/state를 한 줄도 바꾸지 않고 채널만 갈아끼울 수 있다.

이 모듈은 slack_sdk에 의존하지 않는다. 이름 해석은 `resolve_name` 콜백으로
주입받으므로, 단위 테스트에서 Slack 클라이언트 없이 dict 한 개로 검증된다.
"""

import re
from datetime import datetime
from typing import Callable

# <@U123> 또는 <@U123|label> 형태의 멘션
_MENTION_RE = re.compile(r"<@([A-Z0-9]+)(?:\|[^>]+)?>")
# <https://...> 또는 <https://...|라벨> 형태의 링크
_LINK_RE = re.compile(r"<(https?://[^>|]+)(?:\|([^>]+))?>")


def _clean_text(text: str, resolve_name: Callable[[str], str]) -> str:
    """멘션을 이름으로, 링크를 라벨/URL로 바꾸고 줄바꿈을 공백으로 편다.

    parse는 단일 행 메시지만 지원하므로 본문 안의 개행은 반드시 제거한다.
    """
    text = _MENTION_RE.sub(lambda m: resolve_name(m.group(1)), text)
    text = _LINK_RE.sub(lambda m: m.group(2) or m.group(1), text)
    return " ".join(text.split())


def _format_time(ts: str) -> str:
    return datetime.fromtimestamp(float(ts)).strftime("%H:%M")


def slack_messages_to_raw_text(
    messages: list[dict],
    resolve_name: Callable[[str], str],
) -> str:
    """Slack `conversations.history` 메시지 목록을 raw_text로 변환한다.

    - `ts` 오름차순으로 정렬해 호출 순서에 무관하게 시간순을 보장한다.
    - 입장/봇 메시지 등 사용자 발화가 아닌 항목은 건너뛴다.
    """
    rows = []
    for msg in sorted(messages, key=lambda m: float(m.get("ts", 0))):
        if msg.get("type") != "message" or msg.get("subtype"):
            continue
        if "bot_id" in msg:  # 봇이 보낸 메시지(우리 결과 포함)는 제외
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
