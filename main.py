from core.graph import app

if __name__ == "__main__":
    initial_state = {
        "user_request": """Build a full Tic-Tac-Toe game in Rust with a CLI interface.
Acceptance Criteria:
- Create a valid Cargo project in 'workspace/tictactoe'
- Generate Cargo.toml
- Generate src/main.rs containing the complete game logic for a 3x3 tic tac toe game. Use `char` ('X', 'O', ' ') for the board rather than enums to avoid missing trait derivation issues like PartialEq and Copy.
- The game must have logic for: turn switching, win detection, draw detection, and handling invalid moves.
- Generate unit tests for win detection, draw detection, turn switching, and invalid moves. Put the tests INLINE inside src/main.rs at the bottom using #[cfg(test)] mod tests { super::*; } to avoid import issues.
- You must write the actual implementation and actual tests!
- Generate README.md
QA must run 'cargo build' and 'cargo test' inside the 'workspace/tictactoe' directory.
Do not consider the task complete unless cargo test passes.""",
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
