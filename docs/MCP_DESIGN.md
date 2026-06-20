# MCP Layer Design

## Overview

The Model Context Protocol (MCP) layer provides a standardized interface between agents and system resources. It ensures security through permission-based access control while enabling extensibility through a plugin-like architecture.

---

## What is MCP?

**Model Context Protocol (MCP)** is an emerging standard for tool/resource interfaces between LLMs and external systems. It provides:

- Standardized tool discovery
- Structured tool invocation
- Resource access protocols
- Extensible server architecture

Our implementation is MCP-compatible, allowing future integration with external MCP servers and the broader MCP ecosystem.

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      Agents                              │
└────────────────────┬────────────────────────────────────┘
                     │
                     ▼
┌─────────────────────────────────────────────────────────┐
│                  MCP Gateway                             │
│  • Permission checking                                   │
│  • Tool routing                                          │
│  • Logging                                              │
│  • External server integration                          │
└────────────────────┬────────────────────────────────────┘
                     │
         ┌───────────┴───────────┬────────────┬──────────┐
         ▼                       ▼            ▼          ▼
    ┌─────────┐            ┌─────────┐  ┌─────────┐ ┌─────────┐
    │  File   │            │  Shell  │  │ Browser │ │   API   │
    │  Tools  │            │  Tools  │  │  Tools  │ │  Tools  │
    └─────────┘            └─────────┘  └─────────┘ └─────────┘
```

---

## Core Components

### 1. MCP Gateway

**File**: `tools/mcp_gateway.py`

**Purpose**: Central hub for all tool invocations with permission enforcement.

**Responsibilities**:
- Register tools with permission requirements
- Validate agent permissions before execution
- Route tool calls to implementations
- Log all tool usage
- Connect to external MCP servers

```python
class MCPGateway:
    def __init__(self):
        self.tools = {}
        self.permissions = {}
        self.connected_servers = {}
        
    def register_tool(self, name: str, function: Callable, required_permission: str):
        """Register a tool with its permission requirement"""
        self.tools[name] = {
            "function": function,
            "permission": required_permission,
            "description": function.__doc__ or ""
        }
    
    def execute_tool(self, agent_id: str, tool_name: str, arguments: dict) -> dict:
        """Execute a tool after permission check"""
        # Validate permissions
        if not self._has_permission(agent_id, tool_name):
            raise PermissionError(f"Agent {agent_id} cannot use {tool_name}")
        
        # Execute tool
        tool = self.tools[tool_name]
        result = tool["function"](**arguments)
        
        # Log usage
        self._log_tool_use(agent_id, tool_name, arguments, result)
        
        return result
    
    def _has_permission(self, agent_id: str, tool_name: str) -> bool:
        """Check if agent has permission for tool"""
        tool = self.tools.get(tool_name)
        if not tool:
            return False
        
        required_perm = tool["permission"]
        agent_perms = self.permissions.get(agent_id, set())
        
        return required_perm in agent_perms
```

### 2. Tool Categories

#### File Tools (`tools/file_tools.py`)

**Permissions**: `file:read`, `file:write`

**Tools**:
```python
def read_file(path: str) -> dict:
    """Read file contents from workspace"""
    return {"content": ...}

def write_file(path: str, content: str) -> dict:
    """Write file to workspace"""
    return {"status": "ok", "path": ...}

def list_files(directory: str) -> dict:
    """List files in directory"""
    return {"files": [...]}

def delete_file(path: str) -> dict:
    """Delete file from workspace"""
    return {"status": "ok"}
```

#### Shell Tools (`tools/shell_tools.py`)

**Permissions**: `shell:execute`

**Tools**:
```python
ALLOWED_COMMANDS = ["npm", "node", "pip", "flutter", "cargo", "git"]

def run_command(command: str) -> dict:
    """Execute whitelisted shell command"""
    executable = command.split()[0]
    if executable not in ALLOWED_COMMANDS:
        raise SecurityError(f"Command {executable} not allowed")
    
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    return {
        "stdout": result.stdout,
        "stderr": result.stderr,
        "returncode": result.returncode
    }
```

#### Browser Tools (`tools/browser_tool.py`)

**Permissions**: `browser:automate`

**Tools**:
```python
def browser_open(url: str) -> dict:
    """Open URL in browser"""
    
def browser_click(selector: str) -> dict:
    """Click element by selector"""
    
def browser_type(selector: str, text: str) -> dict:
    """Type text into input field"""
    
def browser_screenshot() -> dict:
    """Capture screenshot"""
```

#### API Tools (`tools/api_tools.py`)

**Permissions**: `api:request`

**Tools**:
```python
def http_request(url: str, method: str = "GET", data: dict = None, headers: dict = None) -> dict:
    """Make HTTP request"""
    response = requests.request(method, url, json=data, headers=headers)
    return {
        "status_code": response.status_code,
        "content": response.text,
        "headers": dict(response.headers)
    }

def documentation_lookup(query: str) -> dict:
    """Search documentation"""
    # Search API docs, Stack Overflow, etc.
    return {"results": [...]}
```

---

## Permission System

### Permission Matrix

| Agent       | file:read | file:write | shell:execute | browser:automate | api:request |
|-------------|-----------|------------|---------------|------------------|-------------|
| Orchestrator| ✓         | ✗          | ✗             | ✗                | ✗           |
| PM          | ✓         | ✗          | ✗             | ✗                | ✓           |
| Developer   | ✓         | ✓          | ✗             | ✗                | ✓           |
| QA          | ✓         | ✗          | ✗             | ✓                | ✓           |
| DevOps      | ✓         | ✓          | ✓             | ✗                | ✓           |

### Permission Configuration

```python
# Initialize gateway with permissions
gateway = MCPGateway()

# Define agent permissions
gateway.set_permissions("orchestrator", {"file:read"})
gateway.set_permissions("pm", {"file:read", "api:request"})
gateway.set_permissions("dev", {"file:read", "file:write", "api:request"})
gateway.set_permissions("qa", {"file:read", "browser:automate", "api:request"})
gateway.set_permissions("devops", {"file:read", "file:write", "shell:execute", "api:request"})
```

---

## Tool Registration

### Registering Local Tools

```python
from tools.mcp_gateway import gateway
from tools.file_tools import read_file, write_file
from tools.shell_tools import run_command

# Register file tools
gateway.register_tool("read_file", read_file, "file:read")
gateway.register_tool("write_file", write_file, "file:write")

# Register shell tools
gateway.register_tool("run_command", run_command, "shell:execute")
```

### Tool Discovery

```python
def list_available_tools(agent_id: str) -> List[dict]:
    """List tools available to an agent"""
    available = []
    
    for tool_name, tool_info in gateway.tools.items():
        if gateway._has_permission(agent_id, tool_name):
            available.append({
                "name": tool_name,
                "description": tool_info["description"],
                "permission": tool_info["permission"]
            })
    
    return available
```

---

## External MCP Server Integration

### Connecting to External Servers

```python
# Connect to external code analysis MCP server
gateway.register_external_server(
    name="code_analyzer",
    endpoint="http://localhost:8080/mcp",
    auth_token="secret_token"
)

# Discover tools from external server
tools = gateway.discover_external_tools("code_analyzer")
# Returns: [
#   {"name": "analyze_complexity", "description": "..."},
#   {"name": "detect_bugs", "description": "..."}
# ]

# Use external tool
result = gateway.execute_external_tool(
    server_name="code_analyzer",
    tool_name="analyze_complexity",
    arguments={"code": "def hello(): return 'world'"}
)
```

### External Server Protocol

External MCP servers must implement:

**Tool Discovery Endpoint**:
```
GET /mcp/tools

Response:
{
  "tools": [
    {
      "name": "tool_name",
      "description": "Tool description",
      "parameters": {
        "param1": {"type": "string", "required": true},
        "param2": {"type": "integer", "required": false}
      }
    }
  ]
}
```

**Tool Execution Endpoint**:
```
POST /mcp/execute

Request:
{
  "tool": "tool_name",
  "arguments": {
    "param1": "value1",
    "param2": 42
  }
}

Response:
{
  "success": true,
  "result": {...}
}
```

---

## Usage Examples

### From Agent Code

```python
# agents/dev_agent.py
from tools.mcp_gateway import gateway

def dev_node(state: AgentState) -> AgentState:
    # Read existing code
    result = gateway.execute_tool(
        agent_id="dev",
        tool_name="read_file",
        arguments={"path": "app.py"}
    )
    
    existing_code = result["content"]
    
    # Generate new code
    new_code = generate_code(state.goal, existing_code)
    
    # Write new code
    gateway.execute_tool(
        agent_id="dev",
        tool_name="write_file",
        arguments={"path": "app.py", "content": new_code}
    )
    
    return state
```

### Permission Denied Example

```python
# agents/pm_agent.py
from tools.mcp_gateway import gateway

def pm_node(state: AgentState) -> AgentState:
    # PM tries to write a file
    try:
        gateway.execute_tool(
            agent_id="pm",
            tool_name="write_file",  # PM only has file:read
            arguments={"path": "plan.md", "content": "..."}
        )
    except PermissionError as e:
        print(f"Permission denied: {e}")
        # PM cannot write files, only read
```

---

## Security Features

### 1. Path Traversal Prevention

```python
def validate_workspace_path(path: str) -> Path:
    """Ensure path is within workspace"""
    workspace_dir = Path("workspace").resolve()
    full_path = (workspace_dir / path).resolve()
    
    # Check if path escapes workspace
    try:
        full_path.relative_to(workspace_dir)
    except ValueError:
        raise SecurityError(f"Path {path} is outside workspace")
    
    return full_path
```

### 2. Command Whitelisting

```python
ALLOWED_COMMANDS = ["npm", "node", "pip", "flutter", "cargo", "git"]

def validate_command(command: str):
    """Ensure only whitelisted commands are executed"""
    executable = command.split()[0]
    if executable not in ALLOWED_COMMANDS:
        raise SecurityError(f"Command {executable} not whitelisted")
```

### 3. Input Validation

```python
def validate_tool_arguments(tool_name: str, arguments: dict):
    """Validate tool arguments before execution"""
    schema = get_tool_schema(tool_name)
    
    for param, spec in schema.items():
        if spec["required"] and param not in arguments:
            raise ValueError(f"Missing required parameter: {param}")
        
        if param in arguments:
            validate_type(arguments[param], spec["type"])
```

### 4. Rate Limiting

```python
from collections import defaultdict
from datetime import datetime, timedelta

class RateLimiter:
    def __init__(self):
        self.calls = defaultdict(list)
    
    def check_rate_limit(self, agent_id: str, limit: int = 100, window_minutes: int = 1):
        """Check if agent is within rate limit"""
        now = datetime.now()
        cutoff = now - timedelta(minutes=window_minutes)
        
        # Remove old calls
        self.calls[agent_id] = [t for t in self.calls[agent_id] if t > cutoff]
        
        # Check limit
        if len(self.calls[agent_id]) >= limit:
            raise RateLimitError(f"Rate limit exceeded for {agent_id}")
        
        # Record call
        self.calls[agent_id].append(now)
```

---

## Tool Logging

### Audit Trail

```python
class ToolLogger:
    def __init__(self, log_file="logs/tool_usage.jsonl"):
        self.log_file = log_file
    
    def log_tool_use(self, agent_id: str, tool_name: str, arguments: dict, result: dict):
        """Log tool usage for audit trail"""
        entry = {
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "agent": agent_id,
            "tool": tool_name,
            "arguments": arguments,
            "result_summary": self._summarize_result(result),
            "success": result.get("status") != "error"
        }
        
        with open(self.log_file, "a") as f:
            f.write(json.dumps(entry) + "\n")
```

### Usage Analytics

```python
def analyze_tool_usage():
    """Analyze tool usage patterns"""
    with open("logs/tool_usage.jsonl") as f:
        logs = [json.loads(line) for line in f if line.strip()]
    
    stats = {
        "total_calls": len(logs),
        "by_agent": Counter(log["agent"] for log in logs),
        "by_tool": Counter(log["tool"] for log in logs),
        "success_rate": sum(1 for log in logs if log["success"]) / len(logs) * 100
    }
    
    return stats
```

---

## Future Enhancements

### 1. Dynamic Tool Loading

```python
def load_tool_plugin(plugin_path: str):
    """Dynamically load tool plugin"""
    spec = importlib.util.spec_from_file_location("plugin", plugin_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    
    # Register tools from plugin
    for name, func in inspect.getmembers(module, inspect.isfunction):
        if hasattr(func, "mcp_tool"):
            gateway.register_tool(name, func, func.mcp_tool.permission)
```

### 2. Tool Composition

```python
def compose_tools(tool1_name: str, tool2_name: str) -> Callable:
    """Create composite tool from multiple tools"""
    def composite(**kwargs):
        result1 = gateway.execute_tool(agent_id, tool1_name, kwargs)
        result2 = gateway.execute_tool(agent_id, tool2_name, result1)
        return result2
    
    return composite
```

### 3. Async Tool Execution

```python
async def execute_tool_async(agent_id: str, tool_name: str, arguments: dict):
    """Execute tool asynchronously"""
    # Check permissions
    if not gateway._has_permission(agent_id, tool_name):
        raise PermissionError
    
    # Execute in thread pool
    loop = asyncio.get_event_loop()
    result = await loop.run_in_executor(
        None,
        gateway.tools[tool_name]["function"],
        **arguments
    )
    
    return result
```

### 4. Tool Caching

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def cached_tool_call(agent_id: str, tool_name: str, arguments_hash: str):
    """Cache tool results for expensive operations"""
    arguments = json.loads(arguments_hash)
    return gateway.execute_tool(agent_id, tool_name, arguments)
```

---

## Best Practices

### 1. Tool Design

- **Single responsibility**: Each tool should do one thing well
- **Idempotent**: Tools should be safe to call multiple times
- **Clear errors**: Provide helpful error messages
- **Documented**: Include docstrings with examples

### 2. Permission Management

- **Least privilege**: Give agents minimum necessary permissions
- **Explicit grants**: Never use wildcard permissions
- **Audit regularly**: Review permission usage periodically
- **Separation of concerns**: Different roles need different permissions

### 3. Error Handling

```python
def safe_tool_execution(agent_id: str, tool_name: str, arguments: dict):
    """Execute tool with comprehensive error handling"""
    try:
        # Validate inputs
        validate_tool_arguments(tool_name, arguments)
        
        # Check rate limit
        rate_limiter.check_rate_limit(agent_id)
        
        # Execute tool
        result = gateway.execute_tool(agent_id, tool_name, arguments)
        
        return {"success": True, "result": result}
        
    except PermissionError as e:
        return {"success": False, "error": "permission_denied", "message": str(e)}
    except RateLimitError as e:
        return {"success": False, "error": "rate_limit", "message": str(e)}
    except ValidationError as e:
        return {"success": False, "error": "validation", "message": str(e)}
    except Exception as e:
        logger.error(f"Unexpected error in tool execution: {e}")
        return {"success": False, "error": "internal", "message": "Internal error"}
```

---

## References

- [ADR-003: MCP Tool Layer](./adr/003-mcp-tool-layer.md)
- [Model Context Protocol Specification](https://modelcontextprotocol.io/)
- [Architecture Overview](./ARCHITECTURE.md)
- [Agent Specifications](./AGENTS.md)
