import json
import re
from llm.client import call_llm
from llm.prompts import QA_PROMPT
from tools.browser_tool import browser_run
from tools.shell_tools import run_shell

def qa_node(state):
    # Auto-run tests for QA
    build_result = run_shell("cd workspace/tictactoe && cargo build --release")
    test_result = run_shell("cd workspace/tictactoe && cargo test")
    
    # Pass the dev's output (tool results) to QA
    qa_context = f"Review the following development output:\n{state['code']}\n\nHere is the automatic build result:\nStdout:\n{build_result.get('stdout')}\nStderr:\n{build_result.get('stderr')}\n\nHere is the automatic test run result:\nStdout:\n{test_result.get('stdout')}\nStderr:\n{test_result.get('stderr')}\nReturn code: {test_result.get('code')}"
    
    raw = call_llm(QA_PROMPT, qa_context, agent="qa")
    
    json_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', raw)
    json_str = json_match.group(1) if json_match else raw

    tool_results = [
        { "tool": "run_shell", "command": "cd workspace/tictactoe && cargo build --release", "result": build_result },
        { "tool": "run_shell", "command": "cd workspace/tictactoe && cargo test", "result": test_result }
    ]
    report = {"status": "fail", "issues": ["Failed to process QA"]}

    try:
        report = json.loads(json_str)
        
        # Ensure it actually ran tests!
        if "0 passed" in test_result.get("stdout", "") and "0 failed" in test_result.get("stdout", ""):
            report["status"] = "fail"
            report.setdefault("issues", []).append("Automatic test execution found 0 tests. Tests are required.")

        # If any test or build fails, forcefully mark QA as failed regardless of LLM output
        if test_result.get("code", 1) != 0 or build_result.get("code", 1) != 0:
            report["status"] = "fail"
            report.setdefault("issues", []).append(f"Build or test failed. Build code: {build_result.get('code')}, Test code: {test_result.get('code')}")
                        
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
