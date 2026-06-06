"""board를 Slack Block Kit 블록 목록으로 변환한다."""

from src.state import BoardData

_PRIORITY_EMOJI = {"high": "🔴", "medium": "🟡", "low": "🟢"}
_STATUS_EMOJI = {"confirmed": "✅", "needs_review": "🔍"}


def filter_board_by_assignee(board: BoardData, assignee: str) -> BoardData:
    """특정 담당자의 그룹·완료·검토 항목만 남긴다."""
    name = assignee.strip()
    groups = [group for group in board["groups"] if group["assignee"] == name]
    completed = [task for task in board.get("completed", []) if task["assignee"] == name]
    task_ids = {task["id"] for group in groups for task in group["tasks"]}
    task_ids |= {task["id"] for task in completed}
    needs_review = [
        item for item in board["needs_review"] if item["task_id"] in task_ids
    ]
    return {"groups": groups, "needs_review": needs_review, "completed": completed}


def _task_line(task: dict) -> str:
    deadline = task["deadline"] or task["deadline_raw"] or "미정"
    status = _STATUS_EMOJI.get(task["status"], "")
    priority = _PRIORITY_EMOJI.get(task["priority"], "")
    return f"{status} *{task['content']}* · 기한 {deadline} {priority}".rstrip()


def format_board_blocks(board: BoardData) -> list[dict]:
    """담당자별 그룹과 완료·확인 필요 섹션으로 블록을 만든다."""
    blocks: list[dict] = [
        {"type": "header", "text": {"type": "plain_text", "text": "📋 팀 할 일 체크리스트"}}
    ]

    for group in board["groups"]:
        lines = [_task_line(task) for task in group["tasks"]] or ["_없음_"]
        blocks.append(
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{group['assignee']}*\n" + "\n".join(lines),
                },
            }
        )

    completed = board.get("completed", [])
    if completed:
        blocks.append({"type": "divider"})
        blocks.append(
            {"type": "header", "text": {"type": "plain_text", "text": "✅ 완료"}}
        )
        done_lines = [
            f"~{task['content']}~ · {task['assignee'] or '담당자 미정'}"
            for task in completed
        ]
        blocks.append(
            {"type": "section", "text": {"type": "mrkdwn", "text": "\n".join(done_lines)}}
        )

    reviews = board["needs_review"]
    if reviews:
        blocks.append({"type": "divider"})
        blocks.append(
            {"type": "header", "text": {"type": "plain_text", "text": "⚠️ 확인 필요"}}
        )
        review_lines = [
            f"• `{item['task_id']}` {item['type']}: {item['reason']}" for item in reviews
        ]
        blocks.append(
            {"type": "section", "text": {"type": "mrkdwn", "text": "\n".join(review_lines)}}
        )

    return blocks
