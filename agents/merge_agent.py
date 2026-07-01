import json
import re
import subprocess
from llm.client import call_llm
from llm.prompts import MERGE_AGENT_PROMPT
from memory.task_queue import TaskQueue
from memory.shared_memory import SharedMemory

def merge_node(state):
    queue = TaskQueue()
    mem = SharedMemory()
    current_task = state.get("current_task", {})
    task_id = current_task.get("id")

    if not task_id:
        state["status"] = "error"
        return state

    # Step 1: Attempt automated Git merge
    merge_output = ""
    conflict_detected = False
    
    try:
        subprocess.run(["git", "checkout", "master"], cwd="workspace", check=False, capture_output=True)
        merge_res = subprocess.run(["git", "merge", f"feature/{task_id}"], cwd="workspace", check=False, capture_output=True, text=True)
        merge_output = merge_res.stdout + "\n" + merge_res.stderr
        
        if "CONFLICT" in merge_output or merge_res.returncode != 0:
            conflict_detected = True
    except Exception as e:
        merge_output = f"Git execution error: {e}"
        conflict_detected = True

    # Step 2: If there's a conflict, let the Merge Agent LLM evaluate it against the Architectural Memory
    if conflict_detected:
        arch_context = mem.get_architectural_context()
        impl_context = mem.get_implementation_context()
        
        context = f"Architectural Context:\n{arch_context}\n\nImplementation Context:\n{impl_context}\n\nGit Merge Output:\n{merge_output}"
        
        raw = call_llm(MERGE_AGENT_PROMPT, context, agent="architect")
        
        json_match = re.search(r'```(?:json)?\s*({[\s\S]*})\s*```', raw)
        json_str = json_match.group(1) if json_match else raw
        
        try:
            result = json.loads(json_str)
            # Escalate the conflict back to Dev Agent with formal feedback
            feedback = [f"Merge Conflict: {c}" for c in result.get("conflicts", [])]
            if not feedback:
                feedback = [f"Automated merge failed: {merge_output}"]
            
            queue.update_task_status(task_id, "qa_failed", qa_feedback=json.dumps(feedback))
            state["current_task"]["status"] = "qa_failed"
            state["status"] = "merge_failed"
            state["retry_count"] += 1
            
            # Abort the broken merge locally so dev can start clean on retry
            subprocess.run(["git", "merge", "--abort"], cwd="workspace", check=False)
            
        except json.JSONDecodeError:
            # Fallback
            queue.update_task_status(task_id, "qa_failed", qa_feedback=json.dumps([f"Automated merge failed: {merge_output}"]))
            state["current_task"]["status"] = "qa_failed"
            state["status"] = "merge_failed"
            state["retry_count"] += 1
            subprocess.run(["git", "merge", "--abort"], cwd="workspace", check=False)

    else:
        # Merge was clean! We delete the feature branch and formally pass to documentation
        subprocess.run(["git", "branch", "-d", f"feature/{task_id}"], cwd="workspace", check=False)
        queue.update_task_status(task_id, "completed")
        state["current_task"]["status"] = "completed"
        state["status"] = "merge_passed"

    return state
