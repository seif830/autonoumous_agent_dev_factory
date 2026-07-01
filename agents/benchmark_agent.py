import json
import re
from llm.client import call_llm
from llm.prompts import BENCHMARK_AGENT_PROMPT
from memory.shared_memory import SharedMemory
from tools.file_tools import write_file
from memory.task_queue import TaskQueue

def benchmark_node(state):
    queue = TaskQueue()
    mem = SharedMemory()
    
    tasks = queue.get_all_tasks()
    
    # Calculate MTTR (Mean Time To Recovery) if applicable
    # We will just roughly estimate based on task retries for this implementation
    total_retries = sum(t.get('retry_count', 0) for t in tasks)
    avg_retries = total_retries / len(tasks) if tasks else 0
    
    failed = state.get("failed_task_ids", [])
    recovered = state.get("recovered_task_ids", [])
    arr = (len(recovered) / len(failed) * 100) if failed else 100.0
    
    # FPSR (First Pass Success Rate)
    first_pass_tasks = len([t for t in tasks if t.get('retry_count', 0) == 0])
    fpsr = (first_pass_tasks / len(tasks) * 100) if tasks else 100.0

    context = f"""
    Benchmark Execution Complete.
    
    Raw Metrics:
    - ARR: {arr:.2f}%
    - FPSR: {fpsr:.2f}%
    - Avg Retries per Task: {avg_retries:.2f}
    - Total Tasks: {len(tasks)}
    - Failed: {len(failed)}
    - Recovered: {len(recovered)}
    """
    
    raw = call_llm(BENCHMARK_AGENT_PROMPT, context, agent="pm")
    
    json_match = re.search(r'```(?:json)?\s*({[\s\S]*})\s*```', raw)
    json_str = json_match.group(1) if json_match else raw
    
    try:
        result = json.loads(json_str)
        report_content = f"# Benchmark Run Metrics\n\n## Core KPIs\n- ARR: {arr:.2f}%\n- FPSR: {fpsr:.2f}%\n- MTTR (Proxy - Avg Retries): {avg_retries:.2f}\n\n## Regressions Detected\n"
        for reg in result.get("regressions", []):
            report_content += f"- {reg}\n"
            
        report_content += "\n## Performance Trends\n"
        for trend in result.get("performance_trends", []):
            report_content += f"- {trend}\n"
            
        write_file("docs/benchmark_run.md", report_content)
        
    except json.JSONDecodeError:
        write_file("docs/benchmark_run.md", f"# Benchmark Metrics\nFailed to parse JSON. ARR: {arr:.2f}%")
        
    state["status"] = "benchmark_done"
    return state
