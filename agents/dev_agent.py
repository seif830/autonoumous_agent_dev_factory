import json
import re
from llm.client import call_llm
from llm.prompts import DEV_PROMPT
from tools.file_tools import write_file
from tools.shell_tools import run_shell

def dev_node(state):
    task = state.get("user_request") or state.get("current_task", {}).get("task", "")
    
    if not task:
        state["code"] = "# Error: No task specified"
        state["status"] = "error"
        return state
        
    # Include QA feedback in the prompt if we are retrying
    prompt_context = task
    if state.get("qa_report"):
        prompt_context += "\n\nPrevious QA Feedback:\n" + json.dumps(state.get("qa_report"))
    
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

    except json.JSONDecodeError:
        state["code"] = f"Failed to parse JSON tool calls. Raw output:\n{raw}"
    except AttributeError:
        # Occurs if LLM hallucinated a JSON array instead of an object mapping
        state["code"] = f"Invalid JSON structure (not a dict). Raw output:\n{raw}"

    print(f"DEV AGENT OUTPUT:\n{state['code']}")
    state["status"] = "dev_done"

    return state
