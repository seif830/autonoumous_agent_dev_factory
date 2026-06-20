def route(state):
    if state["status"] == "completed":
        return "end"

    if state["retry_count"] >= state["max_retries"]:
        return "end"

    if state["status"] in ["in_progress", "qa_failed"]:
        return "dev"

    if state["status"] == "dev_done":
        return "qa"

    return "dev"