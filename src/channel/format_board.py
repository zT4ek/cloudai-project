"""board dict를 Slack Block Kit 메시지로 변환한다.

Streamlit 렌더링을 대체하는 출력단이다. 파이프라인이 만든 `board`
(담당자별 그룹 + needs_review)를 채널에 게시할 블록 목록으로 바꾼다.

slack_sdk에 의존하지 않으므로(순수 dict 변환) 단위 테스트가 쉽다.
"""

from src.state import BoardData

_PRIORITY_EMOJI = {"high": "🔴", "medium": "🟡", "low": "🟢"}
_STATUS_EMOJI = {"confirmed": "✅", "needs_review": "🔍"}


def _task_line(task: dict) -> str:
    deadline = task["deadline"] or task["deadline_raw"] or "미정"
    status = _STATUS_EMOJI.get(task["status"], "")
    priority = _PRIORITY_EMOJI.get(task["priority"], "")
    return f"{status} *{task['content']}* · 기한 {deadline} {priority}".rstrip()


def format_board_blocks(board: BoardData) -> list[dict]:
    """담당자별 섹션과 확인 필요 섹션으로 구성된 Block Kit 블록을 만든다.

    MVP 규모(데모 채널)에서는 블록/문자 길이 한도를 넘지 않는다고 가정한다.
    """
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
