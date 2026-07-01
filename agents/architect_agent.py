import json
import re
from llm.client import call_llm
from llm.prompts import ARCHITECT_PROMPT
from memory.shared_memory import SharedMemory

def architect_node(state):
    ac = state.get("acceptance_criteria", "")
    
    if not ac:
        state["status"] = "error"
        return state
        
    mem = SharedMemory()
    full_context = mem.get_full_context()
        
    arch_context = f"Project Context:\n{full_context}\n\nAcceptance Criteria:\n{ac}"
    raw = call_llm(ARCHITECT_PROMPT, arch_context, agent="architect")
    
    json_match = re.search(r'```(?:json)?\s*({[\s\S]*})\s*```', raw)
    json_str = json_match.group(1) if json_match else raw

    try:
        result = json.loads(json_str)
        
        # Write to Shared Memory based on the rigorous Architect Prompt
        if result.get("architecture_changes"):
            for change in result["architecture_changes"]:
                mem.add_architecture_decision("Architecture Change", str(change))
                
        if result.get("new_adrs"):
            for adr in result["new_adrs"]:
                mem.add_architecture_decision("ADR", str(adr))
                
        if result.get("violations"):
            for violation in result["violations"]:
                mem.add_architecture_decision("Violation Warning", str(violation))
                
        if result.get("recommendations"):
            for rec in result["recommendations"]:
                mem.add_architecture_decision("Recommendation", str(rec))
                
        # To handle ownership updates, we would formally mutate Implementation Memory records here
        # E.g., if ownership changes are suggested, we could update the DB. For now, we log the decisions.
        if result.get("ownership_updates"):
            for ownership in result["ownership_updates"]:
                mem.add_architecture_decision("Ownership Constraint", str(ownership))

    except json.JSONDecodeError:
        mem.add_architecture_decision("Architecture", f"Failed to parse explicitly. Raw output: {raw}")

    state["status"] = "architect_done"
    return state
