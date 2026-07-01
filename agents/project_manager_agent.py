import json
import re
from llm.client import call_llm
from llm.prompts import PROJECT_MANAGER_PROMPT
from memory.task_queue import TaskQueue

def project_manager_node(state):
    queue = TaskQueue()

    # If the queue has any tasks, we don't plan again.
    # A robust system would dynamically add tasks, but for initial objective-based planning, one pass is fine.
    existing_tasks = queue.get_all_tasks()
    
    if not existing_tasks:
        pm_context = f"Acceptance Criteria:\n{state.get('acceptance_criteria', '')}\n\nMeasurable Benchmarks:\n{state.get('measurable_benchmarks', '')}"
        
        raw = call_llm(PROJECT_MANAGER_PROMPT, pm_context, agent="pm")
        
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw)
        json_str = json_match.group(1) if json_match else raw

        try:
            result = json.loads(json_str)
            tasks = result.get("tasks", [])
            if tasks:
                queue.add_tasks(tasks)
        except json.JSONDecodeError:
            # Fallback to single monolithic task
            queue.add_tasks([{
                "id": "TASK-001",
                "title": "Complete Project Build",
                "description": state.get("acceptance_criteria"),
                "status": "pending",
                "dependencies": []
            }])
    
    state["status"] = "project_manager_done"
    return state
