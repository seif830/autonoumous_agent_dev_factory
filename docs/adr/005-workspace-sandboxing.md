# ADR-005: Workspace Directory Sandboxing

## Status

**Accepted** - 2026-06-17

## Context

Autonomous agents generate and modify code files as part of their workflows. This creates security risks:

1. **System file corruption**: Agents could accidentally modify system files
2. **Data loss**: Incorrect paths could delete important files
3. **Security vulnerabilities**: Malicious or buggy code could escape isolation
4. **Multi-project conflicts**: Multiple projects could interfere with each other
5. **Testing safety**: Need safe environment for experimentation

Requirements:
- **Isolation**: Generated code isolated from system files
- **Cleanup**: Easy to remove generated projects
- **Organization**: Clear separation of different projects
- **Safety**: Prevent path traversal attacks
- **Git-friendly**: Can gitignore workspace without losing structure

## Decision

We will implement **workspace directory sandboxing** where all agent-generated files are restricted to a dedicated `workspace/` directory.

### Architecture

```
autonomous_agent_factory/
├── workspace/               # Sandboxed execution area
│   ├── .gitkeep            # Keep directory in Git
│   ├── project_1/          # Generated project 1
│   │   ├── main.py
│   │   ├── tests/
│   │   └── README.md
│   ├── project_2/          # Generated project 2
│   └── project_3/
├── agents/                  # Agent code (protected)
├── core/                    # Core system (protected)
└── tools/                   # Tool implementations
```

### Implementation

All file tools enforce workspace restrictions:

```python
# tools/file_tools.py
import os
from pathlib import Path

WORKSPACE_DIR = Path("workspace").absolute()

def safe_write_workspace_file(path: str, content: str):
    """Write file within workspace, preventing path traversal"""
    # Construct full path
    full_path = (WORKSPACE_DIR / path).resolve()
    
    # Security check: ensure path is within workspace
    if not str(full_path).startswith(str(WORKSPACE_DIR)):
        raise SecurityError(f"Path {path} is outside workspace")
    
    # Create directories
    full_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write file
    full_path.write_text(content)
    
    return {"status": "ok", "path": str(full_path)}

def safe_read_workspace_file(path: str) -> str:
    """Read file from workspace"""
    full_path = (WORKSPACE_DIR / path).resolve()
    
    if not str(full_path).startswith(str(WORKSPACE_DIR)):
        raise SecurityError(f"Path {path} is outside workspace")
    
    if not full_path.exists():
        raise FileNotFoundError(f"File {path} not found")
    
    return full_path.read_text()
```

### Path Validation

Prevent common attacks:

```python
# Blocked attempts
safe_write_workspace_file("../../../etc/passwd", "hacked")
# Raises: SecurityError

safe_write_workspace_file("/etc/passwd", "hacked")
# Raises: SecurityError

safe_write_workspace_file("project/../../../system.py", "bad")
# Raises: SecurityError

# Allowed
safe_write_workspace_file("my_project/src/app.py", "print('hello')")
# Success: writes to workspace/my_project/src/app.py
```

## Consequences

### Positive

✅ **Security**: System files protected from accidental or malicious modification

✅ **Isolation**: Each project contained in its own directory

✅ **Clean separation**: Clear boundary between system and generated code

✅ **Easy cleanup**: `rm -rf workspace/*` removes all generated projects

✅ **Git-friendly**: Add `workspace/*` to .gitignore, keep `.gitkeep`

✅ **Testing safety**: Can experiment without risk to system

✅ **Multi-project**: Multiple projects can coexist safely

### Negative

⚠️ **Path complexity**: Need to handle relative paths carefully

⚠️ **Limited scope**: Agents can't access files outside workspace

⚠️ **Configuration**: Need to configure workspace location

⚠️ **Cross-workspace**: Can't easily reference files across projects

### Mitigations

- **Clear documentation**: Explain workspace concept to users
- **Absolute paths**: Use absolute path resolution internally
- **Validation**: Comprehensive path validation in all file tools
- **Symlink prevention**: Resolve symlinks before checking bounds

## Implementation Details

### Workspace Initialization

```python
# On system startup
import os
from pathlib import Path

WORKSPACE_DIR = Path("workspace")

def initialize_workspace():
    """Create workspace directory if it doesn't exist"""
    WORKSPACE_DIR.mkdir(exist_ok=True)
    
    # Create .gitkeep to preserve in Git
    (WORKSPACE_DIR / ".gitkeep").touch()
    
    print(f"Workspace initialized at: {WORKSPACE_DIR.absolute()}")
```

### Agent Integration

Agents use workspace-aware state:

```python
# core/state.py
class AgentState(TypedDict):
    # ...
    codebase: Dict[str, str]  # Relative paths within workspace
    workspace_project: str     # Current project directory name

# Agents write files
def dev_node(state):
    project_name = state["workspace_project"]
    
    # Write to workspace/project_name/main.py
    safe_write_workspace_file(
        f"{project_name}/main.py",
        generated_code
    )
    
    # Update state with relative path
    state["codebase"][f"{project_name}/main.py"] = generated_code
```

### Project Directory Structure

Each project gets its own subdirectory:

```
workspace/
├── flask_api_2026-06-17_10-30/
│   ├── main.py
│   ├── requirements.txt
│   ├── tests/
│   │   └── test_main.py
│   ├── Dockerfile
│   └── README.md
├── todo_app_2026-06-17_14-20/
│   ├── index.html
│   ├── app.js
│   └── styles.css
└── .gitkeep
```

### Security Validation

```python
def validate_workspace_path(path: str) -> Path:
    """Validate and resolve path within workspace"""
    # Convert to Path object
    rel_path = Path(path)
    
    # Prevent absolute paths
    if rel_path.is_absolute():
        raise SecurityError("Absolute paths not allowed")
    
    # Resolve relative to workspace
    full_path = (WORKSPACE_DIR / rel_path).resolve()
    
    # Check bounds
    try:
        full_path.relative_to(WORKSPACE_DIR)
    except ValueError:
        raise SecurityError(f"Path {path} escapes workspace")
    
    return full_path
```

### .gitignore Configuration

```gitignore
# workspace/.gitignore or root .gitignore
workspace/*
!workspace/.gitkeep

# This keeps the directory structure but ignores all generated projects
```

## Edge Cases Handled

### Symlink Attack
```python
# Attacker creates symlink
os.symlink("/etc", "workspace/link")

# Attempt to write through symlink
safe_write_workspace_file("link/passwd", "hacked")
# Blocked: resolve() detects symlink escapes workspace
```

### Path Traversal
```python
# Various attack patterns
safe_write_workspace_file("../../etc/passwd", "bad")  # Blocked
safe_write_workspace_file("./../../etc/passwd", "bad")  # Blocked
safe_write_workspace_file("project/../../etc/passwd", "bad")  # Blocked
```

### Absolute Paths
```python
# Direct absolute paths
safe_write_workspace_file("/etc/passwd", "bad")  # Blocked
safe_write_workspace_file("C:\\Windows\\System32\\config", "bad")  # Blocked
```

## Alternatives Considered

### Docker Containers
- **Pros**: Complete isolation, no path concerns
- **Cons**: Requires Docker, slower, complex setup
- **Verdict**: Overkill for local development, consider for production

### Virtual Machines
- **Pros**: Maximum isolation
- **Cons**: Heavy resource usage, slow startup
- **Verdict**: Too heavy-weight

### Chroot Jail
- **Pros**: OS-level isolation
- **Cons**: Linux-only, requires privileges, complex
- **Verdict**: Not portable enough

### No Sandboxing
- **Pros**: Simpler implementation
- **Cons**: Dangerous, unacceptable risk
- **Verdict**: Not acceptable for autonomous agents

## Implementation Plan

1. ✅ Create workspace directory structure
2. ✅ Implement safe_write_workspace_file with validation
3. ✅ Implement safe_read_workspace_file
4. ✅ Add path traversal protection
5. ⏳ Add comprehensive security tests
6. ⏳ Integrate with all agents
7. ⏳ Add workspace cleanup utilities
8. ⏳ Document workspace conventions

## Testing

### Security Tests

```python
def test_path_traversal_blocked():
    with pytest.raises(SecurityError):
        safe_write_workspace_file("../../etc/passwd", "bad")

def test_absolute_path_blocked():
    with pytest.raises(SecurityError):
        safe_write_workspace_file("/etc/passwd", "bad")

def test_symlink_escape_blocked():
    os.symlink("/etc", "workspace/link")
    with pytest.raises(SecurityError):
        safe_write_workspace_file("link/passwd", "bad")

def test_valid_write():
    result = safe_write_workspace_file("project/main.py", "code")
    assert result["status"] == "ok"
    assert "workspace/project/main.py" in result["path"]
```

## Maintenance

### Cleanup Utility

```python
def cleanup_workspace(older_than_days: int = 7):
    """Remove old projects from workspace"""
    import shutil
    from datetime import datetime, timedelta
    
    cutoff = datetime.now() - timedelta(days=older_than_days)
    
    for project_dir in WORKSPACE_DIR.iterdir():
        if project_dir.name == ".gitkeep":
            continue
        
        if project_dir.stat().st_mtime < cutoff.timestamp():
            shutil.rmtree(project_dir)
            print(f"Removed old project: {project_dir.name}")
```

## Related Decisions

- [ADR-003: MCP Tool Layer](./003-mcp-tool-layer.md)
- [ADR-001: LangGraph Orchestration](./001-langgraph-orchestration.md)

## References

- [Path Traversal Attacks](https://owasp.org/www-community/attacks/Path_Traversal)
- [Python pathlib Security](https://docs.python.org/3/library/pathlib.html#pathlib.Path.resolve)
- [Sandboxing Best Practices](https://wiki.sei.cmu.edu/confluence/display/java/IDS16-J.+Prevent+path+traversal)
