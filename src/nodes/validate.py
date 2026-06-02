from src.state import TeamTaskState


def validate(state: TeamTaskState) -> dict:
    reviewed = {
        (item["task_id"], item["type"])
        for item in state["needs_review"]
    }
    gaps = []

    for task in state["tasks"]:
        if task["assignee"] is None and (task["id"], "assignee") not in reviewed:
            gaps.append({"task_id": task["id"], "type": "assignee"})
        if task["deadline_raw"] is None and (task["id"], "deadline") not in reviewed:
            gaps.append({"task_id": task["id"], "type": "deadline"})

    return {"gaps": gaps}
