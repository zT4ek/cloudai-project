from src.llm import get_llm
from src.messages import format_messages
from src.prompts.resolve_prompt import resolve_prompt
from src.state import ResolveResult, TeamTaskState


def build_resolve_chain():
    return resolve_prompt | get_llm().with_structured_output(
        ResolveResult,
        method="json_schema",
    )


def call_resolve_llm(state: TeamTaskState) -> ResolveResult:
    by_id = {task["id"]: task for task in state["tasks"]}
    return build_resolve_chain().invoke(
        {
            "members": ", ".join(state["members"]),
            "gaps": "\n".join(
                f"{gap['task_id']} / {gap['type']} / 할 일: \"{by_id.get(gap['task_id'], {}).get('content', '')}\""
                for gap in state["gaps"]
            ),
            "conversation": format_messages(state["messages"]),
        }
    )


def resolve(state: TeamTaskState) -> dict:
    tasks = [dict(task) for task in state["tasks"]]
    reviews = list(state["needs_review"])
    review_keys = {(item["task_id"], item["type"]) for item in reviews}
    by_id = {task["id"]: task for task in tasks}
    expected = {(gap["task_id"], gap["type"]) for gap in state["gaps"]}
    returned = set()
    message_texts = {message["text"] for message in state["messages"]}

    def add_review_once(key: tuple[str, str], reason: str) -> None:
        if key not in review_keys:
            reviews.append({"task_id": key[0], "type": key[1], "reason": reason})
            review_keys.add(key)

    result = call_resolve_llm(state)
    for decision in result.decisions:
        key = (decision.task_id, decision.field)
        if key not in expected or decision.task_id not in by_id:
            continue
        returned.add(key)

        if (
            decision.confident
            and decision.value
            and decision.source_quote
            # 근거 문장이 메시지 일부로 포함돼 있어도 인정한다
            and any(decision.source_quote in text for text in message_texts)
        ):
            task = by_id[decision.task_id]
            if decision.field == "assignee":
                task["assignee"] = decision.value
            elif decision.field == "deadline":
                task["deadline_raw"] = decision.value
            task["resolution_quotes"].append(decision.source_quote)
        else:
            add_review_once(key, decision.reason)

    for key in expected - returned:
        add_review_once(key, "LLM이 보완 결정을 반환하지 않음")

    return {
        "tasks": tasks,
        "needs_review": reviews,
        "iteration": state["iteration"] + 1,
    }
