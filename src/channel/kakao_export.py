"""카카오톡 export 내용을 지원 포맷(`[시각] 이름 : 내용`) raw_text로 재조립한다.

지원 입력 (자동 감지):
- Mac CSV export: `Date,User,Message` 헤더로 시작
- Windows export: `[이름] [오후 3:43] 내용` 줄 형식
- 이미 지원 포맷인 텍스트: 그대로 통과

인식하지 못한 포맷이면 빈 문자열을 반환한다.
"""

import csv
import io
import re

WINDOWS_MESSAGE_RE = re.compile(
    r"^\[(?P<speaker>[^\]]+)\]\s+\[(?P<time>[^\]]+)\]\s*(?P<text>.*)$"
)
# 이미 지원 포맷(`[시각] 이름 : 내용`)인 줄
TARGET_MESSAGE_RE = re.compile(r"^\[[^\]]+\]\s+.+?\s+:\s+\S")
DATE_HEADER_RE = re.compile(r"^-+.*\d{4}년.*-+$")
# 입장/퇴장 등 시스템 메시지는 할 일과 무관하므로 제외한다
SYSTEM_SUFFIXES = ("초대했습니다.", "나갔습니다.", "들어왔습니다.")


def _format_row(time: str, speaker: str, text: str) -> str | None:
    text = " ".join(text.split())
    if not text or text.endswith(SYSTEM_SUFFIXES):
        return None
    return f"[{time}] {speaker} : {text}"


def _convert_mac_csv(content: str) -> list[str]:
    rows = []
    reader = csv.reader(io.StringIO(content))
    next(reader, None)  # Date,User,Message 헤더
    for record in reader:
        if len(record) < 3:
            continue
        date_time, user, message = record[0], record[1], record[2]
        parts = date_time.split()
        if len(parts) < 2:
            continue
        row = _format_row(parts[1][:5], user, message)
        if row:
            rows.append(row)
    return rows


def _convert_windows(lines: list[str]) -> list[str]:
    rows = []
    current: list | None = None  # [time, speaker, [본문 줄들]]

    def flush() -> None:
        if current:
            row = _format_row(current[0], current[1], " ".join(current[2]))
            if row:
                rows.append(row)

    for stripped in lines:
        match = WINDOWS_MESSAGE_RE.match(stripped)
        if match:
            flush()
            current = [match.group("time"), match.group("speaker"), [match.group("text")]]
            continue
        if not stripped or DATE_HEADER_RE.match(stripped) or stripped.endswith(SYSTEM_SUFFIXES):
            continue
        if current:  # 메시지 안 줄바꿈으로 생긴 이어지는 줄
            current[2].append(stripped)
    flush()
    return rows


def convert_export_text(content: str) -> str:
    """export 원문을 지원 포맷 raw_text로 변환한다. 인식 실패 시 빈 문자열."""
    content = content.lstrip("\ufeff")
    lines = [line.strip() for line in content.splitlines()]
    first_line = next((line for line in lines if line), "")
    if first_line.startswith("Date,User,Message"):
        rows = _convert_mac_csv(content)
    elif any(WINDOWS_MESSAGE_RE.match(line) for line in lines):
        rows = _convert_windows(lines)
    else:
        rows = [line for line in lines if TARGET_MESSAGE_RE.match(line)]
    return "\n".join(rows)
