"""커맨드 인자를 (시작 시각, 담당자)로 해석한다.

시간 토큰은 oldest(epoch 초)로, 나머지는 담당자 이름으로 본다.
지원 시간 토큰(공백 없이): today/오늘, 30m·30분, 2h·2시간, 1d·1일.
"""

import re
from datetime import datetime


def _token_to_oldest(token: str, now: float) -> float | None:
    if token.lower() == "today" or token == "오늘":
        midnight = datetime.fromtimestamp(now).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        return midnight.timestamp()
    for pattern, seconds in (
        (r"(\d+)(m|min|분)", 60),
        (r"(\d+)(h|hr|시간)", 3600),
        (r"(\d+)(d|day|일)", 86400),
    ):
        match = re.fullmatch(pattern, token, re.IGNORECASE)
        if match:
            return now - int(match.group(1)) * seconds
    return None


def parse_command_args(text: str, now: float | None = None) -> tuple[float | None, str | None]:
    """커맨드 인자를 (oldest_ts, assignee)로 나눈다. 없으면 각각 None."""
    now = now if now is not None else datetime.now().timestamp()
    oldest = None
    names = []
    for token in text.split():
        ts = _token_to_oldest(token, now)
        if ts is None:
            names.append(token)
        else:
            oldest = ts
    return oldest, (" ".join(names) or None)
