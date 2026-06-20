from core.graph import app

if __name__ == "__main__":
    initial_state = {
        "user_request": """Build a simple Hello World Cargo project in Rust.
Acceptance Criteria:
- Create a valid Cargo project in 'workspace/tictactoe' (I know it's named tictactoe, just generate a hello world)
- Generate Cargo.toml
- Generate src/main.rs with a simple main function that prints Hello World. Include an inline test that just asserts true.
```rust
fn main() { println!("Hello"); }
#[cfg(test)]
mod tests {
    #[test] fn test_hello() { assert!(true); }
}
```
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
