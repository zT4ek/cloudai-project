from datetime import date

from src.deadline import (
    add_missing_required_reviews,
    calculate_priority,
    normalize_deadline,
)
from src.state import TeamTaskState


def assign(state: TeamTaskState) -> dict:
    reference = date.fromisoformat(state["reference_date"])
    tasks = [dict(task) for task in state["tasks"]]
    reviews = list(state["needs_review"])
    review_keys = {(item["task_id"], item["type"]) for item in reviews}

    def add_review_once(task_id: str, review_type: str, reason: str) -> None:
        key = (task_id, review_type)
        if key not in review_keys:
            reviews.append({"task_id": task_id, "type": review_type, "reason": reason})
            review_keys.add(key)

    for task in tasks:
        normalized = None
        if task["deadline_raw"]:
            normalized = normalize_deadline(task["deadline_raw"], reference)
            if normalized is None:
                add_review_once(
                    task["id"],
                    "deadline_normalization",
                    f"지원하지 않는 기한 표현: {task['deadline_raw']}",
                )
        task["deadline"] = normalized.isoformat() if normalized else None
        task["priority"] = calculate_priority(normalized, reference)

    reviews = add_missing_required_reviews(tasks, reviews)
    review_task_ids = {item["task_id"] for item in reviews}
    for task in tasks:
        if (
            task["id"] not in review_task_ids
            and task["assignee"] is not None
            and task["deadline_raw"] is not None
        ):
            task["status"] = "confirmed"
        else:
            task["status"] = "needs_review"

    return {"tasks": tasks, "needs_review": reviews}
