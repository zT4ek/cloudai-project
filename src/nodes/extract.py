from src.llm import get_llm
from src.messages import format_messages
from src.prompts.extract_prompt import extract_prompt
from src.state import ExtractResult, TeamTaskState


def build_extract_chain():
    return extract_prompt | get_llm().with_structured_output(
        ExtractResult,
        method="json_schema",
    )


def extract(state: TeamTaskState) -> dict:
    result = build_extract_chain().invoke(
        {
            "conversation": format_messages(state["messages"]),
            "members": ", ".join(state["members"]),
        }
    )

    tasks = []
    for index, item in enumerate(result.tasks, start=1):
        tasks.append(
            {
                "id": f"T{index:03d}",
                "content": item.content,
                "assignee": item.assignee,
                "deadline_raw": item.deadline_raw,
                "deadline": None,
                "priority": None,
                "status": "needs_review",
                "source_quote": item.source_quote,
                "resolution_quotes": [],
            }
        )
    return {"tasks": tasks}
