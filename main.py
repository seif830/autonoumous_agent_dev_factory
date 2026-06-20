from core.graph import app

if __name__ == "__main__":
    initial_state = {
        "user_request": """Build a Python CLI Todo-List manager.
Acceptance Criteria:
- Create the project in 'workspace/todoapp'
- Generate 'todo.py' containing the logic to add, remove, and list tasks. 
- CRITICAL: 'todo.py' MUST include an interactive command line interface (CLI) at the bottom (e.g. using a `while True:` loop with `input()` or `argparse`) so a user can actually run and use the app.
- Generate 'test_todo.py' that imports the logic from 'todo.py' and uses `unittest` to test adding, removing, and listing tasks.
- Generate README.md
QA must run 'python -m unittest test_todo.py' inside the 'workspace/todoapp' directory.
Do not consider the task complete unless the unittest passes and the CLI block exists.""",
        "goal": "",
        "steps": [],
        "current_task": {},

        "code": None,
        "qa_report": None,

        "status": "start",
        "retry_count": 0,
        "max_retries": 5,

        "messages": []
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

    print("\nState Output:")
    print(result.get("qa_report"))
