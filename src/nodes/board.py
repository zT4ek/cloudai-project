from src.state import TeamTaskState


def board(state: TeamTaskState) -> dict:
    groups_by_assignee = {}
    for task in state["tasks"]:
        assignee = task["assignee"] or "담당자 미정"
        groups_by_assignee.setdefault(assignee, []).append(task)

    return {
        "board": {
            "groups": [
                {"assignee": assignee, "tasks": tasks}
                for assignee, tasks in groups_by_assignee.items()
            ],
            "needs_review": state["needs_review"],
        }
    }
