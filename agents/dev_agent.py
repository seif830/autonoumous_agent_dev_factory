import json
import re
from llm.client import call_llm
from llm.prompts import DEV_PROMPT
from tools.file_tools import write_file
from tools.shell_tools import run_shell
from memory.task_queue import TaskQueue
from memory.shared_memory import SharedMemory

import subprocess

def dev_node(state):
    queue = TaskQueue()
    mem = SharedMemory()
    import os
    dev_id = os.environ.get("CURRENT_WORKER_ID", "dev_1")
    
    # Check if we are retrying an existing task from state, otherwise claim a new one
    active_task = state.get("current_task", {})
    if not active_task or active_task.get("status") not in ["in_progress", "in_review", "qa_failed", "review_failed"]:
        claimed = queue.claim_next_task(owner_id=dev_id)
        if not claimed:
            state["status"] = "completed"  # No more pending tasks!
            return state
        state["current_task"] = claimed
        state["current_task"]["status"] = "in_progress"
        
        # Git Branching: Create a new branch for this specific task
        task_id = claimed.get("id", "unknown")
        try:
            subprocess.run(["git", "checkout", "master"], cwd="workspace", check=False, capture_output=True)
            subprocess.run(["git", "checkout", "-b", f"feature/{task_id}"], cwd="workspace", check=False, capture_output=True)
        except Exception:
            pass # Ignore if git is not initialized or fails

    # Send heartbeat so lease doesn't expire during long LLM calls
    task_id = state["current_task"].get("id", "unknown")
    queue.heartbeat(task_id)

    task_desc = state["current_task"].get("description", state["current_task"].get("title", ""))
    
    # Pull Shared Project Memory context
    shared_context = mem.get_full_context()

    # Build prompt context
    prompt_context = f"{shared_context}\n\nTask: {task_desc}"
    
    if state["current_task"].get("qa_feedback"):
        prompt_context += "\n\nPrevious QA Feedback:\n" + json.dumps(state["current_task"]["qa_feedback"])
    
    raw = call_llm(DEV_PROMPT, prompt_context, agent="dev")
    
    # Try to extract JSON using regex in case it's wrapped in markdown
    json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw)
    json_str = json_match.group(1) if json_match else raw

    try:
        result = json.loads(json_str)
        
        tool_results = []
        if "tool_calls" in result:
            for call in result["tool_calls"]:
                args = call.get("args", {})
                if call.get("tool") == "write_file":
                    path = args.get("path")
                    content = args.get("content", "")
                    if path:
                        res = write_file(path, content)
                        tool_results.append({ "tool": "write_file", "path": path, "result": res })
                    else:
                        tool_results.append({ "tool": "write_file", "error": "missing path" })
                elif call.get("tool") == "run_shell":
                    command = args.get("command")
                    if command:
                        res = run_shell(command)
                        tool_results.append({ "tool": "run_shell", "command": command, "result": res })
                    else:
                        tool_results.append({ "tool": "run_shell", "error": "missing command" })
        
        # Save what was done to the state so QA can review
        state["code"] = json.dumps({ 
            "dev_notes": result.get("notes", ""), 
            "tool_results": tool_results,
            "validation_commands": result.get("validation_commands", [])
        }, indent=2)
        
        # Commit the work locally to the feature branch
        try:
            subprocess.run(["git", "add", "."], cwd="workspace", check=False, capture_output=True)
            subprocess.run(["git", "commit", "-m", f"Dev implement {task_id}"], cwd="workspace", check=False, capture_output=True)
        except Exception:
            pass

        # Write implementation context to shared memory so future dev tasks know it exists
        impl_details = result.get("implementation_details")
        if impl_details:
            mem.log_implementation(
                component_name=state["current_task"].get("title", "Task"), 
                details=impl_details,
                owner=dev_id,
                dependencies=state["current_task"].get("dependencies", [])
            )

    except json.JSONDecodeError:
        state["code"] = f"Failed to parse JSON tool calls. Raw output:\n{raw}"
    except AttributeError:
        # Occurs if LLM hallucinated a JSON array instead of an object mapping
        state["code"] = f"Invalid JSON structure (not a dict). Raw output:\n{raw}"

    print(f"DEV AGENT OUTPUT:\n{state['code']}")
    state["status"] = "dev_done"

    return state
