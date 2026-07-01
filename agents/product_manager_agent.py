import json
import re
from llm.client import call_llm
from llm.prompts import PRODUCT_MANAGER_PROMPT

def product_manager_node(state):
    task = state.get("user_request", "")
    
    if not task:
        state["status"] = "error"
        return state
        
    pm_context = f"User Request: {task}"
    raw = call_llm(PRODUCT_MANAGER_PROMPT, pm_context, agent="pm")
    
    json_match = re.search(r'```(?:json)?\s*({[\s\S]*})\s*```', raw)
    json_str = json_match.group(1) if json_match else raw

    try:
        result = json.loads(json_str)
        # Store the Product Manager's detailed acceptance criteria
        state["acceptance_criteria"] = result.get("acceptance_criteria", "")
        state["measurable_benchmarks"] = result.get("measurable_benchmarks", "")
    except json.JSONDecodeError:
        state["acceptance_criteria"] = f"Build this exactly: {task}\n\nAdditional context:\n{raw}"

    state["status"] = "product_manager_done"
    return state
