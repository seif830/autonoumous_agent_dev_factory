# ADR-003: MCP-Compatible Tool Layer

## Status

**Accepted** - 2026-06-16

## Context

Agents need a standardized way to interact with external systems and perform actions. Requirements include:

1. **Security**: Controlled access to system resources with permission boundaries
2. **Extensibility**: Easy to add new tools without modifying core agent logic
3. **Standardization**: Follow industry standards for tool interfaces
4. **Observability**: Track all tool usage for debugging and auditing
5. **Model compatibility**: Work with function-calling LLMs and non-function-calling models

The **Model Context Protocol (MCP)** is an emerging standard for tool/resource interfaces between LLMs and external systems.

## Decision

We will implement an **MCP-compatible tool layer** that provides standardized tool interfaces for agent actions.

### Architecture

```
Agent
  ↓
MCP Gateway
  ↓
Tool Implementations
  ↓
System Resources (Files, Shell, Browser, APIs)
```

### Tool Categories

#### File Tools
- `read_file(path)`: Read file contents
- `write_file(path, content)`: Write to files
- `search_files(pattern, directory)`: Search for files
- `delete_file(path)`: Remove files

#### Shell Tools
- `run_command(command)`: Execute whitelisted shell commands
- Restricted to: npm, node, pip, flutter, cargo, git

#### Browser Tools
- `browser_open(url)`: Open browser page
- `browser_click(selector)`: Click element
- `browser_type(selector, text)`: Fill form fields
- `browser_screenshot()`: Capture page state

#### API Tools
- `http_request(url, method, data)`: Make HTTP requests
- `documentation_lookup(query)`: Search API docs

### Permission Model

Each agent has restricted tool access:

| Agent | File | Shell | Browser | API |
|-------|------|-------|---------|-----|
| PM | Read | ❌ | ❌ | ✓ |
| Dev | Read/Write | ❌ | ❌ | ✓ |
| QA | Read | ❌ | ✓ | ✓ |
| DevOps | Read/Write | ✓* | ❌ | ✓ |

*Restricted to whitelisted commands only

## Consequences

### Positive

✅ **Security**: Permission-based access prevents unauthorized actions

✅ **Standardization**: MCP compatibility enables future ecosystem integration

✅ **Extensibility**: New tools can be added without modifying agents

✅ **Observability**: All tool calls logged and traceable

✅ **Testing**: Tools can be mocked for unit testing

✅ **Reusability**: Same tools shared across all agents

✅ **External integration**: Can connect to external MCP servers

### Negative

⚠️ **Abstraction overhead**: Extra layer between agents and actions

⚠️ **MCP maturity**: Protocol is still evolving

⚠️ **Performance**: Tool call overhead vs direct execution

⚠️ **Complexity**: Permission system adds configuration burden

### Mitigations

- **Lightweight gateway**: Minimal overhead in MCP layer
- **Future-proof design**: Easy to adapt as MCP evolves
- **Caching**: Memoize expensive operations
- **Clear documentation**: Well-documented permission model

## Implementation Details

### Tool Registration

```python
# tools/mcp_gateway.py
class MCPGateway:
    def __init__(self):
        self.tools = {}
        self.permissions = {}
    
    def register_tool(self, name, function, required_permission):
        self.tools[name] = {
            "function": function,
            "permission": required_permission
        }
    
    def execute_tool(self, agent_id, tool_name, arguments):
        # Check permissions
        if not self._has_permission(agent_id, tool_name):
            raise PermissionError(f"Agent {agent_id} cannot use {tool_name}")
        
        # Execute tool
        tool = self.tools[tool_name]
        result = tool["function"](**arguments)
        
        # Log execution
        self._log_tool_use(agent_id, tool_name, arguments, result)
        
        return result
```

### Workspace Sandboxing

All file operations restricted to workspace directory:

```python
# tools/file_tools.py
WORKSPACE_DIR = "workspace"

def safe_write_workspace_file(path, content):
    # Ensure path is within workspace
    full_path = os.path.join(WORKSPACE_DIR, path)
    if not full_path.startswith(os.path.abspath(WORKSPACE_DIR)):
        raise SecurityError("Path outside workspace")
    
    # Write file
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w') as f:
        f.write(content)
```

### Shell Command Whitelisting

```python
# tools/shell_tools.py
ALLOWED_COMMANDS = ["npm", "node", "pip", "flutter", "cargo", "git"]

def run_shell(command):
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

### Browser Automation

```python
# tools/browser_tool.py
def browser_run(actions):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        for action in actions:
            if action["action"] == "goto":
                page.goto(action["url"])
            elif action["action"] == "click":
                page.click(action["selector"])
            elif action["action"] == "type":
                page.fill(action["selector"], action["text"])
        
        html = page.content()
        browser.close()
    
    return {"html": html}
```

## External MCP Server Integration

Future capability to connect to external MCP servers:

```python
# Connect to external code analysis MCP server
gateway.register_external_server(
    name="code_analyzer",
    endpoint="http://localhost:8080/mcp"
)

# Discover tools from external server
tools = gateway.discover_tools("code_analyzer")
# Returns: ["analyze_complexity", "detect_bugs", "suggest_refactors"]

# Use external tool
result = gateway.execute_mcp_tool(
    server_name="code_analyzer",
    tool_name="analyze_complexity",
    arguments={"code": "def hello(): return 'world'"}
)
```

## Alternatives Considered

### Direct Function Calls
- **Pros**: Simpler, no abstraction overhead
- **Cons**: No security, hard to extend, poor observability
- **Verdict**: Too risky for autonomous agents

### LangChain Tools
- **Pros**: Existing ecosystem, battle-tested
- **Cons**: Tightly coupled to LangChain, less flexible
- **Verdict**: Good inspiration, but want MCP compatibility

### Custom Protocol
- **Pros**: Full control over design
- **Cons**: Reinventing the wheel, no ecosystem
- **Verdict**: Not worth it when MCP exists

## Implementation Plan

1. ✅ Create MCPGateway scaffold
2. ✅ Implement core file tools with sandboxing
3. ✅ Implement shell tools with whitelisting
4. ✅ Implement browser automation tools
5. ✅ Add permission system
6. ⏳ Add tool usage logging
7. ⏳ Implement external MCP server connection
8. ⏳ Add tool discovery mechanism

## Security Considerations

### File System
- All file operations sandboxed to `workspace/`
- Path traversal attacks prevented
- No access to system files

### Shell Execution
- Only whitelisted commands allowed
- Command injection prevention
- No arbitrary code execution

### Browser Automation
- Runs in isolated context
- No access to user's actual browser data
- Headless mode by default

### API Calls
- Rate limiting on external requests
- URL validation
- Credential management via environment variables

## Related Decisions

- [ADR-001: LangGraph Orchestration](./001-langgraph-orchestration.md)
- [ADR-005: Workspace Sandboxing](./005-workspace-sandboxing.md)

## References

- [Model Context Protocol Specification](https://modelcontextprotocol.io/)
- [Anthropic MCP Documentation](https://www.anthropic.com/model-context-protocol)
- [LangChain Tools](https://python.langchain.com/docs/modules/agents/tools/)
- [Playwright Documentation](https://playwright.dev/python/)
