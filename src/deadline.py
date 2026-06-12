import re
from datetime import date, timedelta

from src.state import ReviewItem, Task


WEEKDAY_ALIASES = {
    "월": 0,
    "월요일": 0,
    "월욜": 0,
    "화": 1,
    "화요일": 1,
    "화욜": 1,
    "수": 2,
    "수요일": 2,
    "수욜": 2,
    "목": 3,
    "목요일": 3,
    "목욜": 3,
    "금": 4,
    "금요일": 4,
    "금욜": 4,
    "토": 5,
    "토요일": 5,
    "토욜": 5,
    "일": 6,
    "일요일": 6,
    "일욜": 6,
}


def next_weekday(reference: date, weekday: int) -> date:
    days = (weekday - reference.weekday()) % 7
    return reference + timedelta(days=days)


# 시간대 꼬리말(오전/오후/중 등)은 떼고 날짜만 본다
_TIME_OF_DAY = ("오전", "오후", "아침", "점심", "저녁", "밤", "중")


def _strip_qualifiers(raw: str) -> str:
    """'까지', 조사(은/는/도/요, 으로/로), 시간대 꼬리말을 떼어 날짜 표현만 남긴다."""
    text = raw.strip()
    # '금요일까지는'처럼 '까지' 뒤에 붙는 조사를 먼저 뗀다
    if len(text) > 1 and text.endswith(("은", "는", "도", "요")):
        text = text[:-1].strip()
    text = text.removesuffix("까지").strip()
    for particle in ("으로", "로"):
        if text.endswith(particle):
            text = text[: -len(particle)].strip()
            break
    for token in _TIME_OF_DAY:
        if text.endswith(token):
            text = text[: -len(token)].strip().removesuffix("까지").strip()
            break
    return text


def _week_relative(text: str, reference: date) -> date | None:
    """'이번 주 수요일', '다음 주 월요일' 같은 표현을 해석한다."""
    for prefix, week_offset in (("이번 주 ", 0), ("다음 주 ", 1)):
        if not text.startswith(prefix):
            continue
        weekday_text = text.removeprefix(prefix)
        if weekday_text not in WEEKDAY_ALIASES:
            return None
        monday = reference - timedelta(days=reference.weekday())
        candidate = monday + timedelta(
            days=week_offset * 7 + WEEKDAY_ALIASES[weekday_text]
        )
        if week_offset == 0 and candidate < reference:
            return None
        return candidate
    return None


def normalize_deadline(raw: str, reference: date) -> date | None:
    text = _strip_qualifiers(raw)
    if text == "오늘":
        return reference
    if text == "내일":
        return reference + timedelta(days=1)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        try:
            return date.fromisoformat(text)
        except ValueError:
            return None
    if text in WEEKDAY_ALIASES:
        return next_weekday(reference, WEEKDAY_ALIASES[text])
    return _week_relative(text, reference)


def calculate_priority(deadline: date | None, reference: date) -> str:
    if deadline is None:
        return "low"
    days_left = (deadline - reference).days
    if days_left <= 3:
        return "high"
    if days_left <= 7:
        return "medium"
    return "low"


def add_missing_required_reviews(
    tasks: list[Task],
    reviews: list[ReviewItem],
) -> list[ReviewItem]:
    review_keys = {(item["task_id"], item["type"]) for item in reviews}
    for task in tasks:
        for field, value in (
            ("assignee", task["assignee"]),
            ("deadline", task["deadline_raw"]),
        ):
            key = (task["id"], field)
            if value is None and key not in review_keys:
                reviews.append(
                    {
                        "task_id": task["id"],
                        "type": field,
                        "reason": "필수 필드가 비어 있음",
                    }
                )
                review_keys.add(key)
    return reviews
