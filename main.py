from core.graph import app
import argparse
import json
import os

def load_benchmark(benchmark_id):
    if not os.path.exists("benchmarks.json"):
        return None
    with open("benchmarks.json", "r") as f:
        benchmarks = json.load(f)
        for b in benchmarks:
            if b["id"] == benchmark_id:
                return b
    return None

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Autonomous Agent Factory")
    parser.add_argument("--benchmark", type=str, help="Run a specific benchmark ID from benchmarks.json")
    parser.add_argument("--prompt", type=str, help="Custom prompt string to execute", default="Build a robust CLI Todo-List manager.")
    args = parser.parse_args()
    
    request_str = args.prompt
    
    if args.benchmark:
        bm = load_benchmark(args.benchmark)
        if bm:
            request_str = f"Objective: {bm['objective']}\n\nAcceptance Criteria:\n- " + "\n- ".join(bm['acceptance_criteria'])
            print(f"Running {bm['id']} - {bm['name']}")
        else:
            print(f"Benchmark {args.benchmark} not found!")
            exit(1)

    initial_state = {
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

    print("Starting process...")
    result = initial_state
    for event in app.stream(initial_state):
        for node, state in event.items():
            print(f"--- Node: {node} | Status: {state.get('status')} | Retries: {state.get('retry_count')} ---")
            result = state

    print("\n===== FINAL RESULT =====\n")
    
    status = result.get("status")
    print(f"Final Status: {status}")
    
    if status == "completed":
        import subprocess
        # Git commit integration as per Milestone 2
        try:
            # Check if git is initialized
            subprocess.run("git status", shell=True, check=True, capture_output=True)
        except subprocess.CalledProcessError:
            subprocess.run("git init", shell=True)
            
        subprocess.run("git add .", shell=True)
        subprocess.run(['git', 'commit', '-m', f'Autonomously completed: {initial_state["user_request"]}'], capture_output=True)
        print("\nCommitted successful implementation to Git.")

    # Calculate ARR (Autonomous Recovery Rate)
    failed_tasks = result.get("failed_task_ids", [])
    recovered_tasks = result.get("recovered_task_ids", [])
    
    print("\n--- Autonomous Recovery Metrics ---")
    print(f"Tasks that required retries: {len(failed_tasks)}")
    print(f"Tasks successfully recovered: {len(recovered_tasks)}")
    if len(failed_tasks) > 0:
        arr = (len(recovered_tasks) / len(failed_tasks)) * 100
        print(f"Autonomous Recovery Rate (ARR): {arr:.2f}%")
    else:
        print("ARR: N/A (No failures occurred)")

    print("\nState Output:")
    print(result.get("qa_report"))
