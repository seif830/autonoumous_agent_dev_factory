import json
import re
from llm.client import call_llm
from llm.prompts import QA_PROMPT
from tools.browser_tool import browser_run
from tools.shell_tools import run_shell

def qa_node(state):
    try:
        dev_data = json.loads(state["code"])
        validation_commands = dev_data.get("validation_commands", [])
    except (json.JSONDecodeError, TypeError):
        validation_commands = []

    if not validation_commands:
        # Fallback to an empty result if no commands provided
        tool_results = []
        qa_context = f"Review the following development output:\n{state['code']}\n\nNo validation_commands were provided by the developer."
    else:
        # Auto-run dynamic validation commands for QA
        tool_results = []
        qa_context = f"Review the following development output:\n{state['code']}\n\nHere are the automatic validation run results:\n"
        for cmd in validation_commands:
            res = run_shell(cmd)
            tool_results.append({ "tool": "run_shell", "command": cmd, "result": res })
            qa_context += f"Command: {cmd}\nStdout:\n{res.get('stdout')}\nStderr:\n{res.get('stderr')}\nReturn code: {res.get('code')}\n\n"
    
    raw = call_llm(QA_PROMPT, qa_context, agent="qa")
    
    json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw)
    json_str = json_match.group(1) if json_match else raw

    report = {"status": "fail", "issues": ["Failed to process QA"]}

    try:
        report = json.loads(json_str)
        
        if not validation_commands:
            report["status"] = "fail"
            report.setdefault("issues", []).append("No validation commands were provided by dev. Tests are required.")

        # Force fail if any command failed
        for tr in tool_results:
            if tr["result"].get("code", 1) != 0:
                report["status"] = "fail"
                report.setdefault("issues", []).append(f"Validation failed: {tr['command']}")
                break
                        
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
