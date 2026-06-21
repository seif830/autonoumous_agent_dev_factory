import json
import re
from llm.client import call_llm
from llm.prompts import PROJECT_MANAGER_PROMPT

def project_manager_node(state):
    # Initialize tasks if they don't exist
    if "project_tasks" not in state:
        state["project_tasks"] = []
    
    # Check if there's a task currently in progress or if we need to assign a new one
    # Also check if QA failed and we need to pass it back to dev
    
    # For Milestone 2, the Project Manager takes the PM's acceptance criteria
    # and breaks it down. For simplicity, we assign the whole build as one current task
    # to the dev, or we can use the LLM to break it down.
    
    pm_context = f"Acceptance Criteria:\n{state.get('acceptance_criteria', '')}\n\nMeasurable Benchmarks:\n{state.get('measurable_benchmarks', '')}"
    
    # Only plan tasks if we haven't planned them yet
    if not state["project_tasks"]:
        raw = call_llm(PROJECT_MANAGER_PROMPT, pm_context, agent="pm")
        
        json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw)
        json_str = json_match.group(1) if json_match else raw

        try:
            result = json.loads(json_str)
            state["project_tasks"] = result.get("tasks", [])
            state["current_task"] = {"task": result.get("current_task", state.get("acceptance_criteria"))}
        except json.JSONDecodeError:
            state["project_tasks"] = [{"id": 1, "description": state.get("acceptance_criteria"), "status": "pending"}]
            state["current_task"] = {"task": state.get("acceptance_criteria")}
    
    # If QA failed, we just route back to Dev with the same current task
    # (The router handles this by jumping from QA -> Dev directly, but if it hits ProjM we just pass it along)
    
    state["status"] = "project_manager_done"
    return state
