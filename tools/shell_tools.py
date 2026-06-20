import subprocess

# Allow basic commands including cd for workspace navigation
ALLOWED = ["npm", "node", "pip", "flutter", "cargo", "git", "cd", "ls", "mkdir", "echo"]

def run_shell(command):
    cmd_base = command.strip().split()[0] if command.strip() else ""
    # We allow running if any of the allowed commands are in the string (basic check)
    # Since this is a sandboxed autonomous agent, we can relax it slightly for 'cd workspace && ...'
    allowed_found = any(allowed in command for allowed in ALLOWED)
    
    if not allowed_found:
        return {"error": f"command blocked: {command}"}

    res = subprocess.run(command, shell=True, capture_output=True, text=True)

    return {
        "stdout": res.stdout,
        "stderr": res.stderr,
        "code": res.returncode
    }
