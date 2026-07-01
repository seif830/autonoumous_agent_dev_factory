def route(state):
    # Ensure ARR metrics exist
    if "failed_task_ids" not in state:
        state["failed_task_ids"] = []
    if "recovered_task_ids" not in state:
        state["recovered_task_ids"] = []
        
    # Loop continuously to allow dev to pull all tasks from the persistent queue.
    if state["status"] in ["documentation_done", "documentation_skipped", "documentation_failed", "completed"]:
        if not state.get("current_task"):
            return "process_improvement"
            
        task_id = state["current_task"].get("id")
        if task_id in state["failed_task_ids"] and task_id not in state["recovered_task_ids"]:
            state["recovered_task_ids"].append(task_id)
            
        return "dev"

    # Reset retry count if we just finished a task
    if state["status"] == "project_manager_done":
        state["retry_count"] = 0
        return "dev"

    # QA, Review, Security, or Merge failed, retry loop
    if state["status"] in ["qa_failed", "review_failed", "merge_failed", "security_failed"]:
        task_id = state.get("current_task", {}).get("id")
        if task_id and task_id not in state["failed_task_ids"]:
            state["failed_task_ids"].append(task_id)
            
        if state.get("retry_count", 0) >= state.get("max_retries", 3):
            return "end"
        return "dev"

    if state["status"] == "start":
        return "product_manager"

    if state["status"] == "product_manager_done":
        return "architect"

    if state["status"] == "architect_done":
        return "project_manager"

    if state["status"] == "dev_done":
        return "security"
        
    if state["status"] == "security_passed":
        return "architecture_review"
        
    if state["status"] == "review_passed":
        return "qa"
        
    if state["status"] == "qa_passed":
        return "merge"

    if state["status"] == "merge_passed":
        return "documentation"

    if state["status"] == "process_improvement_done":
        return "benchmark"

    if state["status"] == "benchmark_done":
        return "end"

    return "dev"
