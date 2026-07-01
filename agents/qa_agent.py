import json
import re
from llm.client import call_llm
from llm.prompts import QA_PROMPT, QA_EVAL_PROMPT
from tools.browser_tool import browser_run
from tools.shell_tools import run_shell
from memory.task_queue import TaskQueue
from memory.shared_memory import SharedMemory

def qa_node(state):
    queue = TaskQueue()
    mem = SharedMemory()
    current_task = state.get("current_task", {})
    task_id = current_task.get("id")

    # Step 1: QA generates independent tool calls based on PM specs
    qa_context = f"Acceptance Criteria:\n{state.get('acceptance_criteria', '')}\n\nDeveloper Output:\n{state.get('code', '')}"
    
    raw_calls = call_llm(QA_PROMPT, qa_context, agent="qa")
    
    # Improved JSON extraction to handle LLM output variations
    json_match = re.search(r'```(?:json)?\s*({[\s\S]*})\s*```', raw_calls)
    if json_match:
        json_str = json_match.group(1)
    else:
        # Fallback for cases where LLM doesn't use code blocks
        json_str = raw_calls

    tool_results = []
    
    try:
        qa_data = json.loads(json_str)
        if "tool_calls" in qa_data:
            for call in qa_data["tool_calls"]:
                if call.get("tool") == "run_shell":
                    cmd = call["args"]["command"]
                    res = run_shell(cmd)
                    tool_results.append({ "tool": "run_shell", "command": cmd, "result": res })
    except json.JSONDecodeError:
        pass # If QA fails to write tool calls, we'll let the eval prompt fail it

    # Step 2: Pass execution evidence back to QA for final Pass/Fail
    eval_context = f"Acceptance Criteria:\n{state.get('acceptance_criteria', '')}\n\n"
    if not tool_results:
        eval_context += "You failed to output any valid tool commands to test the system! You must fail the validation.\n"
    else:
        eval_context += "Here is the evidence from your independent shell executions:\n"
        for tr in tool_results:
            res = tr["result"]
            eval_context += f"Command: {tr['command']}\nStdout:\n{res.get('stdout')}\nStderr:\n{res.get('stderr')}\nReturn code: {res.get('code')}\n\n"

    raw_eval = call_llm(QA_EVAL_PROMPT, eval_context, agent="qa")
    
    eval_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw_eval)
    eval_str = eval_match.group(1) if eval_match else raw_eval

    report = {"status": "fail", "issues": ["Failed to process QA Eval"]}
    
    try:
        report = json.loads(eval_str)
        # Force fail if any of QA's own tests failed to compile or returned a bad code
        for tr in tool_results:
            if tr["result"].get("code", 1) != 0:
                report["status"] = "fail"
                report.setdefault("issues", []).append(f"Independent validation command failed: {tr['command']}")
    except json.JSONDecodeError:
        report = {"status": "fail", "issues": ["QA Eval failed to produce valid JSON output", raw_eval]}

    report["tool_execution_evidence"] = tool_results
    state["qa_report"] = report

    if report.get("status") == "pass":
        # Hand off to merge agent
        state["status"] = "qa_passed"
    else:
        state["status"] = "qa_failed"
        state["retry_count"] += 1
        if task_id:
            # Re-queue the task with feedback
            queue.update_task_status(task_id, "qa_failed", qa_feedback=json.dumps(report["issues"]))
            state["current_task"]["status"] = "qa_failed"
            
            # Log to Error Memory so future tasks learn from it
            error_summary = f"Failed AC validation. Issues: {', '.join(report.get('issues', []))}"
            mem.log_error(task_id, error_summary)

    return state
