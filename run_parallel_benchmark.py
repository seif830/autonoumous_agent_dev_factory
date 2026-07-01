import concurrent.futures
import time
import os
import sys
from langgraph.graph import StateGraph, END
from core.state import AgentState
from agents.dev_agent import dev_node
from agents.security_agent import security_node
from agents.architecture_review_agent import architecture_review_node
from agents.qa_agent import qa_node
from agents.merge_agent import merge_node
from agents.documentation_agent import documentation_node
from memory.task_queue import TaskQueue

# Build the isolated developer loop graph
def dev_loop_route(state):
    # Ensure ARR metrics exist
    if "failed_task_ids" not in state:
        state["failed_task_ids"] = []
    if "recovered_task_ids" not in state:
        state["recovered_task_ids"] = []
        
    status = state["status"]
    
    if status == "completed":
        if not state.get("current_task"):
            return "end"
        task_id = state["current_task"].get("id")
        if task_id in state["failed_task_ids"] and task_id not in state["recovered_task_ids"]:
            state["recovered_task_ids"].append(task_id)
        return "dev"
        
    if status in ["qa_failed", "review_failed", "merge_failed", "security_failed"]:
        task_id = state.get("current_task", {}).get("id")
        if task_id and task_id not in state["failed_task_ids"]:
            state["failed_task_ids"].append(task_id)
        if state.get("retry_count", 0) >= state.get("max_retries", 3):
            return "end"
        return "dev"
        
    if status == "start":
        return "dev"
    if status == "dev_done":
        return "security"
    if status == "security_passed":
        return "architecture_review"
    if status == "review_passed":
        return "qa"
    if status == "qa_passed":
        return "merge"
    if status == "merge_passed":
        return "documentation"
    if status == "documentation_done" or status == "documentation_skipped" or status == "documentation_failed":
        return "dev"

    return "end"

def create_worker_graph():
    workflow = StateGraph(dict)
    workflow.add_node("dev", dev_node)
    workflow.add_node("security", security_node)
    workflow.add_node("architecture_review", architecture_review_node)
    workflow.add_node("qa", qa_node)
    workflow.add_node("merge", merge_node)
    workflow.add_node("documentation", documentation_node)

    workflow.set_entry_point("dev")

    workflow.add_conditional_edges("dev", dev_loop_route, {"security": "security", "end": END})
    workflow.add_conditional_edges("security", dev_loop_route, {"architecture_review": "architecture_review", "dev": "dev", "end": END})
    workflow.add_conditional_edges("architecture_review", dev_loop_route, {"qa": "qa", "dev": "dev", "end": END})
    workflow.add_conditional_edges("qa", dev_loop_route, {"merge": "merge", "dev": "dev", "end": END})
    workflow.add_conditional_edges("merge", dev_loop_route, {"documentation": "documentation", "dev": "dev", "end": END})
    workflow.add_conditional_edges("documentation", dev_loop_route, {"dev": "dev", "end": END})

    return workflow.compile()


def run_developer_agent(worker_id):
    print(f"[Worker {worker_id}] Starting.")
    app = create_worker_graph()
    
    # Each worker has an isolated LangGraph state, 
    # but they share the SQLite DB via TaskQueue / SharedMemory inside the nodes!
    initial_state = {
        "user_request": "",
        "goal": "",
        "steps": [],
        "current_task": {},
        "code": None,
        "qa_report": None,
        "status": "start",
        "retry_count": 0,
        "max_retries": 5,
        "messages": [],
        "failed_task_ids": [],
        "recovered_task_ids": []
    }
    
    # We must explicitly pass the worker_id to the dev agent so SQLite knows who owns the task
    # We can inject this safely into the state or let the agent read from env
    os.environ["CURRENT_WORKER_ID"] = worker_id
    
    try:
        for event in app.stream(initial_state):
            for node, state in event.items():
                print(f"[Worker {worker_id}] --- Node: {node} | Status: {state.get('status')} | Retries: {state.get('retry_count')} ---")
                if state.get("status") == "completed" and not state.get("current_task"):
                    print(f"[Worker {worker_id}] Queue empty. Terminating.")
                    return
    except Exception as e:
        print(f"[Worker {worker_id}] Terminated with error: {e}")

def execute_parallel_benchmark():
    # 1. Initialize the SQLite DB and queue via main.py using subprocess to hit the PM -> Architect -> ProjManager
    print("--- 1. Orchestrating Architecture and Task Breakdown ---")
    import subprocess
    
    # First, let's explicitly trigger the graph up to project_manager_done
    # We can do this by executing a specialized run or relying on a modified version of main.py
    # Since we want to use the current main.py, we will just let it run. It will naturally execute 
    # the whole loop on one thread. Let's kill it early, or better yet, run the nodes manually!
    
    from agents.product_manager_agent import product_manager_node
    from agents.architect_agent import architect_node
    from agents.project_manager_agent import project_manager_node
    import json
    
    with open("benchmarks.json", "r") as f:
        benchmarks = json.load(f)
        bm = next((b for b in benchmarks if b["id"] == "benchmark_7"), None)
        
    if bm:
        request_str = f"Objective: {bm['objective']}\n\nAcceptance Criteria:\n- " + "\n- ".join(bm['acceptance_criteria'])
    else:
        request_str = "Objective: Build a generic REST API backend for a Mini SaaS application."
    
    state = {
        "user_request": request_str,
        "goal": "",
        "steps": [],
        "current_task": {},
        "code": None,
        "qa_report": None,
        "status": "start",
        "retry_count": 0,
        "max_retries": 5,
        "messages": [],
        "failed_task_ids": [],
        "recovered_task_ids": []
    }
    
    print("Running Product Manager...")
    state = product_manager_node(state)
    print("Running Architect...")
    state = architect_node(state)
    print("Running Project Manager (Populating Queue)...")
    state = project_manager_node(state)
    
    queue = TaskQueue()
    tasks = queue.get_all_tasks()
    print(f"Queue populated with {len(tasks)} tasks.")

    print("\n--- 2. Spawning 5 Parallel Developer Agents ---")
    workers = ["dev_1", "dev_2", "dev_3", "dev_4", "dev_5"]
    
    with concurrent.futures.ProcessPoolExecutor(max_workers=5) as executor:
        futures = {executor.submit(run_developer_agent, worker_id): worker_id for worker_id in workers}
        
        for future in concurrent.futures.as_completed(futures):
            worker_id = futures[future]
            try:
                future.result()
            except Exception as exc:
                print(f"[Worker {worker_id}] generated an exception: {exc}")
                
    print("\n--- 3. Evaluating Benchmark Execution Metrics ---")
    from agents.process_improvement_agent import process_improvement_node
    from agents.benchmark_agent import benchmark_node
    
    state["status"] = "process_improvement_done"
    print("Running Benchmark Analytics...")
    benchmark_node(state)
    print("Running Organizational Improvements...")
    process_improvement_node(state)

if __name__ == "__main__":
    execute_parallel_benchmark()
