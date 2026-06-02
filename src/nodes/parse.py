import logging
import re

from src.state import Message, TeamTaskState


MESSAGE_RE = re.compile(r"^\[(?P<time>[^\]]+)\]\s+(?P<speaker>.+?)\s+:\s*(?P<text>.*)$")
DATE_HEADER_RE = re.compile(r"^-+.*\d{4}년.*-+$")
ATTACHMENT_TEXTS = {"사진", "이모티콘"}


def parse(state: TeamTaskState) -> dict:
    messages: list[Message] = []
    members: list[str] = []
    seen_members: set[str] = set()

    for line in state["raw_text"].splitlines():
        stripped = line.strip()
        if not stripped or DATE_HEADER_RE.match(stripped):
            continue

        match = MESSAGE_RE.match(stripped)
        if not match:
            logging.warning("지원하지 않는 대화 줄을 건너뜁니다: %s", stripped)
            continue

        text = match.group("text").strip()
        if not text or text in ATTACHMENT_TEXTS:
            continue

        speaker = match.group("speaker").strip()
        messages.append(
            {
                "speaker": speaker,
                "time": match.group("time").strip(),
                "text": text,
            }
        )
        if speaker not in seen_members:
            members.append(speaker)
            seen_members.add(speaker)

    return {"messages": messages, "members": members}
