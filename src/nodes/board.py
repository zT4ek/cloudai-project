from src.state import TeamTaskState


def board(state: TeamTaskState) -> dict:
    completed = [task for task in state["tasks"] if task.get("completed")]
    completed_ids = {task["id"] for task in completed}

    groups_by_assignee = {}
    for task in state["tasks"]:
        if task.get("completed"):
            continue
        assignee = task["assignee"] or "담당자 미정"
        groups_by_assignee.setdefault(assignee, []).append(task)

    needs_review = [
        item for item in state["needs_review"]
        if item["task_id"] not in completed_ids
    ]

    return {
        "board": {
            "groups": [
                {"assignee": assignee, "tasks": tasks}
                for assignee, tasks in groups_by_assignee.items()
            ],
            "needs_review": needs_review,
            "completed": completed,
        }
    }
