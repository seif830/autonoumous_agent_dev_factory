def route(state):
    if state["status"] == "completed":
        return "end"

    if state.get("retry_count", 0) >= state.get("max_retries", 3):
        return "end"

    if state["status"] == "start":
        return "product_manager"

    if state["status"] == "product_manager_done":
        return "project_manager"
        
    if state["status"] == "project_manager_done":
        return "dev"

    if state["status"] in ["in_progress", "qa_failed"]:
        return "dev"

    if state["status"] == "dev_done":
        return "qa"

    return "dev"
