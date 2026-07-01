import json
import re
from llm.client import call_llm
from llm.prompts import PROCESS_IMPROVEMENT_PROMPT
from memory.shared_memory import SharedMemory
from tools.file_tools import write_file

def process_improvement_node(state):
    mem = SharedMemory()
    
    failed = state.get("failed_task_ids", [])
    recovered = state.get("recovered_task_ids", [])
    arr = (len(recovered) / len(failed) * 100) if failed else 100.0
    
    error_ctx = mem.get_error_context(limit=20)
    
    context = f"""
    Project Execution Finished.
    
    ARR (Autonomous Recovery Rate): {arr:.2f}%
    Total Tasks that required retries: {len(failed)}
    Total Tasks recovered: {len(recovered)}
    
    Error History:
    {error_ctx}
    """
    
    # Send to LLM
    raw = call_llm(PROCESS_IMPROVEMENT_PROMPT, context, agent="pm")
    
    json_match = re.search(r'```(?:json)?\s*({[\s\S]*})\s*```', raw)
    json_str = json_match.group(1) if json_match else raw
    
    try:
        result = json.loads(json_str)
        # Write the recommendations to a persistent file so the user can review the AI's suggestions
        report_content = f"# Organizational Improvement Report\n\n## Metrics\n- ARR: {arr:.2f}%\n\n## Observations\n"
        for obs in result.get("observations", []):
            report_content += f"- {obs}\n"
        
        report_content += "\n## Recommended Changes\n"
        for change in result.get("recommended_changes", []):
            report_content += f"- {change}\n"
            
        write_file("docs/process_improvements.md", report_content)
        
    except json.JSONDecodeError:
        write_file("docs/process_improvements.md", f"# Organizational Improvement Report\n\nFailed to parse JSON. Raw LLM output:\n{raw}")
        
    state["status"] = "process_improvement_done"
    return state
