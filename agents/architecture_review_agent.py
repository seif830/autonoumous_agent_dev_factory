import json
import re
from llm.client import call_llm
from llm.prompts import ARCHITECTURE_REVIEW_PROMPT
from memory.shared_memory import SharedMemory
import subprocess

def architecture_review_node(state):
    mem = SharedMemory()
    dev_id = "dev_1" # In a full system, this comes from state
    
    # Get the git diff
    diff_output = subprocess.run(["git", "diff", "master"], cwd="workspace", capture_output=True, text=True).stdout
    
    if not diff_output.strip():
        state["status"] = "review_failed"
        state["code"] = json.dumps({"qa_feedback": ["No files were changed or committed on the feature branch!"]})
        return state

    arch_context = mem.get_architectural_context()
    impl_context = mem.get_implementation_context()
    
    context = f"{arch_context}\n\n{impl_context}\n\nDeveloper Delta:\n{diff_output}"
    
    raw = call_llm(ARCHITECTURE_REVIEW_PROMPT, context, agent="architect")
    
    json_match = re.search(r'```(?:json)?\s*({[\s\S]*})\s*```', raw)
    json_str = json_match.group(1) if json_match else raw
    
    try:
        result = json.loads(json_str)
        
        status = result.get("status", "reject")
        if status == "approve":
            state["status"] = "review_passed"
        else:
            state["status"] = "review_failed"
            
            # Aggregate all strict feedback categories
            feedback = []
            if result.get("violations"):
                feedback.extend([f"Arch Violation: {v}" for v in result["violations"]])
            if result.get("refactoring_suggestions"):
                feedback.extend([f"Refactor: {s}" for s in result["refactoring_suggestions"]])
            if result.get("duplicate_components"):
                feedback.extend([f"Duplicate: {d}" for d in result["duplicate_components"]])
            if result.get("ownership_conflicts"):
                feedback.extend([f"Ownership Conflict: {o}" for o in result["ownership_conflicts"]])
                
            if not feedback:
                feedback = ["Architecture Review Rejected without specific reasons."]
                
            state["code"] = json.dumps({"qa_feedback": feedback})
    except json.JSONDecodeError:
        state["status"] = "review_failed"
        state["code"] = json.dumps({"qa_feedback": ["Architecture Review Agent failed to output valid JSON.", raw]})
        
    return state
