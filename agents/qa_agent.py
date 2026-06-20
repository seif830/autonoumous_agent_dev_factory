import json
import re
from llm.client import call_llm
from llm.prompts import QA_PROMPT
from tools.browser_tool import browser_run
from tools.shell_tools import run_shell

def qa_node(state):
    # Pass the dev's output (tool results) to QA
    qa_context = f"Review the following development output:\n{state['code']}"
    raw = call_llm(QA_PROMPT, qa_context, agent="qa")
    
    json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw)
    json_str = json_match.group(1) if json_match else raw

    # Execute QA tools if any
    tool_results = []
    report = {"status": "fail", "issues": ["Failed to process QA"]}

    try:
        report = json.loads(json_str)
        if "tool_calls" in report:
            for call in report["tool_calls"]:
                if call["tool"] == "run_shell":
                    res = run_shell(call["args"]["command"])
                    tool_results.append({ "tool": "run_shell", "command": call["args"]["command"], "result": res })
                    # If any test or build fails, forcefully mark QA as failed
                    if res.get("code", 1) != 0:
                        report["status"] = "fail"
                        report.setdefault("issues", []).append(f"Command failed: {call['args']['command']}\nStdout: {res.get('stdout')}\nStderr: {res.get('stderr')}")
                        
        report["tool_execution_evidence"] = tool_results

    except json.JSONDecodeError:
        report = {"status": "fail", "issues": ["QA failed to produce valid JSON output", raw], "notes": raw}

    if "browser_actions" in report:
        report["browser_result"] = browser_run(report["browser_actions"])

    state["qa_report"] = report

    if report.get("status") == "pass":
        state["status"] = "completed"
    else:
        state["status"] = "qa_failed"
        state["retry_count"] += 1

    return state
