from src.llm import get_llm
from src.messages import format_messages
from src.prompts.extract_prompt import extract_prompt
from src.state import ExtractResult, TeamTaskState


def build_extract_chain():
    return extract_prompt | get_llm().with_structured_output(
        ExtractResult,
        method="json_schema",
    )


def _clean(value):
    """LLM이 빈 값을 'None'/'미정'/빈 문자열로 줘도 진짜 None으로 정규화한다."""
    if value is None:
        return None
    stripped = value.strip()
    if stripped == "" or stripped.lower() == "none" or stripped == "미정":
        return None
    return stripped


def extract(state: TeamTaskState) -> dict:
    result = build_extract_chain().invoke(
        {
            "conversation": format_messages(state["messages"]),
            "members": ", ".join(state["members"]),
        }
    )

    message_texts = {message["text"] for message in state["messages"]}

    tasks = []
    for index, item in enumerate(result.tasks, start=1):
        completed = bool(
            item.completed
            and item.completion_quote
            # 완료 근거가 메시지의 한 문장이어도 인정한다
            and any(item.completion_quote in text for text in message_texts)
        )
        tasks.append(
            {
                "id": f"T{index:03d}",
                "content": item.content,
                "assignee": _clean(item.assignee),
                "deadline_raw": _clean(item.deadline_raw),
                "deadline": None,
                "priority": None,
                "status": "needs_review",
                "source_quote": item.source_quote,
                "resolution_quotes": [],
                "completed": completed,
            }
        )
    return {"tasks": tasks}
