import json
import re
import subprocess
from llm.client import call_llm
from llm.prompts import SECURITY_PROMPT

def security_node(state):
    # Get the git diff to analyze what the developer introduced
    diff_output = subprocess.run(["git", "diff", "master"], cwd="workspace", capture_output=True, text=True).stdout
    
    if not diff_output.strip():
        state["status"] = "security_passed"
        return state

    context = f"Analyze the following code changes for vulnerabilities, secrets, and auth validation:\n\n{diff_output}"
    
    # We use the QA or Dev agent fallback chain since security isn't explicitly in the map, 
    # but let's just pass agent="qa" for the LLM selection logic in client.py
    raw = call_llm(SECURITY_PROMPT, context, agent="qa")
    
    json_match = re.search(r'```(?:json)?\s*({[\s\S]*})\s*```', raw)
    json_str = json_match.group(1) if json_match else raw
    
    try:
        result = json.loads(json_str)
        status = result.get("status", "fail")
        if status == "pass":
            state["status"] = "security_passed"
        else:
            state["status"] = "security_failed"
            # Format feedback for the Dev agent to see why it failed
            feedback = [f"[Security {sev}] {issue}" for sev, issue in zip(result.get("severity", []), result.get("issues", []))]
            if not feedback:
                feedback = result.get("issues", ["Security scan rejected the code without specific issues."])
            
            # Prepend to existing qa_feedback if we want, or just overwrite since it's going back to dev
            state["code"] = json.dumps({"qa_feedback": feedback})
    except json.JSONDecodeError:
        state["status"] = "security_failed"
        state["code"] = json.dumps({"qa_feedback": ["Security Agent failed to output valid JSON."]})
        
    return state
