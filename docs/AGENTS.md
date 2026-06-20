# Agent Specifications

## Overview

This document provides detailed specifications for each agent in the Autonomous Software Company platform. Each agent has specific responsibilities, permissions, and operating procedures.

---

## Agent Architecture

All agents follow a common pattern:

```python
def agent_node(state: AgentState) -> AgentState:
    """
    Agent node function for LangGraph workflow
    
    Args:
        state: Current workflow state
        
    Returns:
        Updated state with agent's changes
    """
    # 1. Read current state
    # 2. Perform agent-specific actions
    # 3. Use tools through MCP gateway
    # 4. Update state
    # 5. Return modified state
```

---

## Orchestrator Agent

### Purpose
Entry point and progress monitor for the entire system.

### Responsibilities
- Initialize workflow state
- Monitor overall progress
- Handle system-level errors
- Track remediation attempts
- Log system events
- Coordinate agent transitions

### File
`agents/orchestrator_agent.py`

### Permissions
- **Read**: All state fields
- **Write**: System-level state (messages, errors, next_agent)
- **Tools**: None (read-only)

### Workflow

```python
def orchestrator_node(state: AgentState) -> AgentState:
    # Initialize on first run
    if not state.messages:
        state.add_message("orchestrator", "system", f"Starting: {state.goal}")
        return state
    
    # Check for errors
    if state.errors:
        handle_remediation(state)
    
    # Log progress
    log_progress(state)
    
    return state
```

### Decision Making
- Initializes system on first invocation
- Monitors for failures and triggers remediation
- Does NOT route - routing is handled by router.py

### Output Examples

**Initialization**:
```python
{
    "messages": [
        {
            "sender": "orchestrator",
            "role": "system",
            "content": "Starting task execution for goal: 'Build Flask API'"
        }
    ]
}
```

**Progress Logging**:
```
--- Plan Progress ---
Completed: ['Initialize codebase', 'Implement core logic']
In Progress: ['Write tests']
Pending: ['Create deployment config']
```

---

## Product Manager Agent

### Purpose
Strategic planning and architecture decision-making.

### Responsibilities
- Analyze business objectives
- Research tooling and frameworks
- Create project roadmaps
- Generate structured execution plans
- Document architecture decisions
- Break down high-level goals into tasks

### File
`agents/pm_agent.py`

### Permissions
- **Read**: All state fields
- **Write**: plan, messages
- **Tools**: API tools (for research), read-only access

### Workflow

```python
def pm_node(state: AgentState) -> AgentState:
    # Create project plan if none exists
    if not state.plan:
        plan = generate_project_plan(state.goal)
        state.plan = plan
        state.add_message("pm_agent", "assistant", "Backlog created")
        return state
    
    # Complete planning tasks if assigned
    if state.plan.current_step_id:
        complete_planning_step(state)
    
    return state
```

### Decision Making

Analyzes objectives and creates structured plans with:
- **Project name**: Descriptive identifier
- **Objective**: Clear goal statement
- **Steps**: List of PlanStep objects with:
  - `id`: Unique identifier
  - `title`: Short description
  - `description`: Detailed requirements
  - `assigned_to`: Target agent (dev, qa, devops)
  - `dependencies`: List of prerequisite step IDs
  - `status`: pending | in_progress | completed | failed

### Output Example

```python
ProjectPlan(
    project_name="FlaskAPI_Service",
    objective="Deploy secure Flask API with JSON endpoints",
    steps=[
        PlanStep(
            id="step_1",
            title="Initialize codebase architecture",
            description="Create directories, main.py, and base structure",
            assigned_to="dev",
            dependencies=[],
            status="pending"
        ),
        PlanStep(
            id="step_2",
            title="Implement core logic",
            description="Write Flask routes, business logic, and data models",
            assigned_to="dev",
            dependencies=["step_1"],
            status="pending"
        ),
        PlanStep(
            id="step_3",
            title="Write test suite",
            description="Implement pytest tests and run validations",
            assigned_to="qa",
            dependencies=["step_2"],
            status="pending"
        ),
        PlanStep(
            id="step_4",
            title="Create deployment artifacts",
            description="Write Dockerfile and CI/CD configuration",
            assigned_to="devops",
            dependencies=["step_3"],
            status="pending"
        )
    ]
)
```

---

## Developer Agent

### Purpose
Implement features, write code, and create tests.

### Responsibilities
- Claim and execute development tasks
- Write production code
- Create unit tests
- Update documentation
- Follow architecture standards
- Refactor safely
- Never modify code without tests

### File
`agents/dev_agent.py`

### Permissions
- **Read**: All state fields
- **Write**: codebase, messages, current step status
- **Tools**: File tools (read/write within workspace)

### Workflow

```python
def dev_node(state: AgentState) -> AgentState:
    # Get current task
    current_step = get_current_step(state)
    
    if not current_step or current_step.assigned_to != "dev":
        return state
    
    # Generate code using LLM
    code = generate_code(state.goal, current_step, state.codebase)
    
    # Write files to workspace
    for filepath, content in code.items():
        safe_write_workspace_file(filepath, content)
        state.codebase[filepath] = content
    
    # Mark step complete
    current_step.status = "completed"
    state.plan.current_step_id = None
    
    return state
```

### Rules

1. **Always include tests**: Every feature must have accompanying tests
2. **Follow plan**: Only implement assigned tasks
3. **Update state**: Keep codebase dictionary synchronized with files
4. **Safe operations**: All file writes go through safe workspace functions
5. **Documentation**: Update docs when adding features

### Code Generation Strategy

The developer uses structured prompts:

```python
prompt = f"""
Goal: {state.goal}
Task: {current_step.description}
Existing code: {state.codebase}

Generate production-quality code with:
1. Clean, readable implementation
2. Error handling
3. Type hints
4. Docstrings
5. Unit tests

Return JSON: {{"filepath": "content", ...}}
"""
```

### Output Example

```python
{
    "codebase": {
        "FlaskAPI/main.py": "from flask import Flask\napp = Flask(__name__)...",
        "FlaskAPI/routes.py": "from flask import jsonify\n\n@app.route('/api/health')...",
        "FlaskAPI/test_main.py": "import pytest\ndef test_health_endpoint():..."
    },
    "messages": [
        {
            "sender": "dev_agent",
            "role": "assistant",
            "content": "Implemented Flask API with health endpoint and tests"
        }
    ]
}
```

---

## QA Agent

### Purpose
Validate implementations, execute tests, and gate releases.

### Responsibilities
- Execute test suites
- Run browser automation tests
- Validate acceptance criteria
- Produce bug reports with reproduction steps
- Gate releases (no pass = no deployment)
- Perform regression testing

### File
`agents/qa_agent.py`

### Permissions
- **Read**: All state fields
- **Write**: qa_report, test_results, messages, step status
- **Tools**: Browser tools, test execution tools, read access

### Workflow

```python
def qa_node(state: AgentState) -> AgentState:
    current_step = get_current_step(state)
    
    if not current_step or current_step.assigned_to != "qa":
        return state
    
    # Run tests
    test_results = execute_tests(state.codebase)
    
    # Browser validation if needed
    if requires_browser_testing(state.goal):
        browser_results = run_browser_tests(state)
        test_results["browser"] = browser_results
    
    # Generate QA report
    qa_report = {
        "status": "pass" if all_tests_passed(test_results) else "fail",
        "tests_run": len(test_results),
        "failures": get_failures(test_results),
        "issues": extract_issues(test_results)
    }
    
    state.qa_report = qa_report
    state.test_results = test_results
    
    # Update step status
    if qa_report["status"] == "pass":
        current_step.status = "completed"
        state.plan.current_step_id = None
    else:
        current_step.status = "failed"
        state.errors.append(f"QA failed: {qa_report['issues']}")
    
    return state
```

### Browser Automation

Uses Playwright for UI testing:

```python
def run_browser_tests(state):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        # Open application
        page.goto("file://" + get_app_path(state))
        
        # Execute test scenarios
        scenarios = generate_test_scenarios(state.goal)
        results = []
        
        for scenario in scenarios:
            try:
                execute_scenario(page, scenario)
                results.append({"scenario": scenario, "status": "pass"})
            except Exception as e:
                results.append({"scenario": scenario, "status": "fail", "error": str(e)})
        
        browser.close()
        return results
```

### Rules

1. **Evidence-based**: All failures must include reproduction steps
2. **Comprehensive**: Test all acceptance criteria
3. **No shortcuts**: Small bugs still fail the task
4. **Clear reports**: Provide actionable feedback for developers
5. **Regression**: Re-test previously fixed issues

### Output Example

```python
{
    "qa_report": {
        "status": "fail",
        "tests_run": 5,
        "failures": 1,
        "issues": [
            {
                "type": "assertion_error",
                "test": "test_api_authentication",
                "message": "Expected 200, got 401",
                "line": 42,
                "reproduction": [
                    "1. Start Flask server",
                    "2. Send GET /api/protected without token",
                    "3. Observe 401 instead of proper error message"
                ]
            }
        ]
    }
}
```

---

## DevOps Agent

### Purpose
Create deployment configurations and manage CI/CD pipelines.

### Responsibilities
- Detect project requirements
- Generate Dockerfiles
- Create CI/CD configurations
- Set up build systems
- Configure deployment environments
- Manage toolchain installation

### File
`agents/devops_agent.py`

### Permissions
- **Read**: All state fields
- **Write**: codebase, devops_config, messages
- **Tools**: File tools (read/write), shell tools (whitelisted commands)

### Workflow

```python
def devops_node(state: AgentState) -> AgentState:
    current_step = get_current_step(state)
    
    if not current_step or current_step.assigned_to != "devops":
        return state
    
    project_name = state.plan.project_name
    
    # Detect project type
    project_type = detect_project_type(state.codebase, state.goal)
    
    # Generate Dockerfile
    dockerfile = generate_dockerfile(project_type, state.codebase)
    safe_write_workspace_file(f"{project_name}/Dockerfile", dockerfile)
    
    # Generate CI/CD pipeline
    ci_config = generate_ci_pipeline(project_type)
    safe_write_workspace_file(f"{project_name}/.github/workflows/ci.yml", ci_config)
    
    # Generate requirements/dependencies
    deps = generate_dependencies(state.codebase)
    safe_write_workspace_file(f"{project_name}/requirements.txt", deps)
    
    # Update state
    state.codebase[f"{project_name}/Dockerfile"] = dockerfile
    state.devops_config = {
        "project_type": project_type,
        "container_port": 5000,
        "ci_pipeline": "GitHub Actions"
    }
    
    current_step.status = "completed"
    state.plan.current_step_id = None
    
    return state
```

### Project Type Detection

```python
def detect_project_type(codebase, goal):
    goal_lower = goal.lower()
    files = list(codebase.keys())
    
    if "flask" in goal_lower or any("flask" in f for f in files):
        return "flask_api"
    elif "react" in goal_lower or "index.html" in files:
        return "web_frontend"
    elif "main.py" in files:
        return "python_app"
    else:
        return "generic"
```

### Dockerfile Generation Examples

**Flask API**:
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PORT=5000
EXPOSE 5000

CMD ["python", "main.py"]
```

**Web Frontend**:
```dockerfile
FROM nginx:alpine
COPY . /usr/share/nginx/html
EXPOSE 80
CMD ["nginx", "-g", "daemon off;"]
```

### CI/CD Pipeline Example

```yaml
# .github/workflows/ci.yml
name: CI Pipeline

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: "3.11"
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run tests
        run: python -m pytest
```

---

## Agent Communication

### Message Format

Agents communicate through the shared state using structured messages:

```python
class Message(TypedDict):
    sender: str          # Agent identifier
    role: str            # system | assistant | user
    content: str         # Message content
    timestamp: str       # ISO 8601 timestamp
```

### Adding Messages

```python
state.add_message(
    sender="dev_agent",
    role="assistant",
    content="Implementation complete with tests"
)
```

### Message Flow Example

```python
[
    {"sender": "orchestrator", "role": "system", "content": "Starting execution"},
    {"sender": "pm_agent", "role": "assistant", "content": "Backlog created with 4 steps"},
    {"sender": "dev_agent", "role": "assistant", "content": "Implemented step 1: codebase structure"},
    {"sender": "dev_agent", "role": "assistant", "content": "Implemented step 2: core features"},
    {"sender": "qa_agent", "role": "assistant", "content": "Tests passed: 5/5"},
    {"sender": "devops_agent", "role": "assistant", "content": "Deployment configs generated"}
]
```

---

## Agent Coordination

### Routing Logic

Agents are selected based on current state:

```python
def route(state):
    # Check completion
    if all_steps_completed(state.plan):
        return "END"
    
    # Check retry limits
    if state.retry_count >= state.max_retries:
        return "END"
    
    # Get next pending step
    next_step = get_next_pending_step(state.plan)
    
    if next_step:
        state.plan.current_step_id = next_step.id
        next_step.status = "in_progress"
        
        # Route to assigned agent
        agent_map = {
            "pm": "pm",
            "dev": "dev",
            "qa": "qa",
            "devops": "devops"
        }
        return agent_map.get(next_step.assigned_to, "END")
    
    return "END"
```

---

## Best Practices

### For All Agents

1. **Idempotency**: Agents should handle being called multiple times safely
2. **State immutability**: Don't modify state objects directly, create new ones
3. **Error handling**: Catch exceptions and log to state.errors
4. **Logging**: Use structured logging for debugging
5. **Tool usage**: Always use MCP gateway, never direct system calls

### For Developer Agent

1. Always generate tests alongside code
2. Use type hints and docstrings
3. Follow PEP 8 style guidelines
4. Include error handling
5. Keep functions small and focused

### For QA Agent

1. Provide clear reproduction steps
2. Include expected vs actual behavior
3. Categorize issues by severity
4. Re-test after fixes
5. Validate edge cases

### For DevOps Agent

1. Use multi-stage builds for optimization
2. Include health checks in configs
3. Pin dependency versions
4. Document environment variables
5. Follow security best practices

---

## References

- [Architecture Overview](./ARCHITECTURE.md)
- [Memory System](./MEMORY.md)
- [MCP Design](./MCP_DESIGN.md)
- [ADR Index](./adr/README.md)
