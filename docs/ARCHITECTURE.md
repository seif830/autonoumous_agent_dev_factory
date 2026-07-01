# System Architecture

## Overview

The Autonomous Software Company is a multi-agent system capable of autonomously planning, developing, testing, and deploying software products with minimal human intervention. Built on LangGraph for orchestration, it provides a modular, observable, and model-agnostic platform.

## Design Principles

- **Open-source first**: All components are open-source compatible
- **Model-agnostic**: Supports OpenAI, OpenRouter, and local Ollama models
- **Git as source of truth**: Every change is traceable through version control
- **Test-driven**: Every code change requires accompanying tests
- **Modular**: Components can be replaced or extended independently
- **Observable**: Full visibility into agent decisions and actions

---

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Human Objective                         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                   Orchestrator Agent                         │
│  • Entry point for all requests                             │
│  • Initializes state and workflow                           │
│  • Monitors progress and handles errors                     │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                  Product Manager Agent                       │
│  • Analyzes business objectives                             │
│  • Creates project roadmap                                  │
│  • Documents architecture decisions                         │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    Project Manager Agent                     │
│  • Breaks down objectives into tasks                        │
│  • Creates execution plan                                   │
│  • Assigns tasks to appropriate agents                      │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                     Developer Agent                          │
│  • Claims and implements tasks                              │
│  • Writes production code                                   │
│  • Creates unit tests                                       │
│  • Updates documentation                                    │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                        QA Agent                              │
│  • Validates implementations                                │
│  • Executes test suites                                     │
│  • Performs browser automation testing                      │
│  • Gates releases                                           │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                     DevOps Agent                             │
│  • Creates deployment configurations                        │
│  • Generates Dockerfiles                                    │
│  • Sets up CI/CD pipelines                                  │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                    Git Commit & Deploy                       │
└─────────────────────────────────────────────────────────────┘
```

---

## Core Components

### 1. Orchestration Layer (LangGraph)

**Location**: `core/graph.py`, `core/router.py`, `core/state.py`

**Responsibilities**:
- Agent workflow coordination
- State management across agent transitions
- Routing logic based on current state
- Retry loop implementation

**Key Features**:
- Conditional edge routing
- Stateful conversation tracking
- Error recovery mechanisms
- Maximum retry limits

### 2. Agent Layer

**Location**: `agents/`

Each agent is a specialized node in the LangGraph workflow:

#### Orchestrator Agent
- **File**: `agents/orchestrator_agent.py`
- **Purpose**: System initialization, progress monitoring, error handling
- **Permissions**: Read-only + coordination

#### Product Manager Agent
- **File**: `agents/pm_agent.py`
- **Purpose**: Strategic planning, requirement analysis, acceptance criteria creation
- **Permissions**: Read-only
- **Outputs**: High-level project specifications

#### Architect Agent (Milestone 3)
- **File**: `agents/architect_agent.py`
- **Purpose**: System design, technology stack selection, API contract definition
- **Permissions**: Write to Shared Memory
- **Outputs**: Architecture documents and technical guidelines

#### Project Manager Agent
- **File**: `agents/project_manager_agent.py`
- **Purpose**: Breaks down objectives into atomic tasks, maintains the Persistent Task Queue, assigns work
- **Permissions**: Write to Task Queue
- **Outputs**: Actionable backlog tickets

#### Developer Agent
- **File**: `agents/dev_agent.py`
- **Purpose**: Code implementation, test writing, documentation
- **Permissions**: File tools (read/write)
- **Rules**: Must include tests, must pass QA

#### QA Agent
- **File**: `agents/qa_agent.py`
- **Purpose**: Test execution, validation, browser automation
- **Permissions**: Browser tools, test execution, read access
- **Capabilities**: Playwright browser automation

#### DevOps Agent
- **File**: `agents/devops_agent.py`
- **Purpose**: Environment setup, containerization, CI/CD
- **Permissions**: File tools, shell tools (restricted)

### 3. LLM Client Layer

**Location**: `llm/client.py`, `llm/prompts.py`

**Responsibilities**:
- Model-agnostic LLM interface
- Support for OpenAI, OpenRouter, and Ollama
- Prompt management and engineering
- Response parsing and validation

**Supported Models**:
- OpenAI GPT-4, GPT-4-turbo, GPT-3.5
- OpenRouter (any model)
- Ollama local models

### 4. Tool Layer (MCP-Compatible)

**Location**: `tools/`

All agents interact with the system through a controlled tool interface:

#### File Tools (`tools/file_tools.py`)
- `read_file(path)`: Read file contents
- `write_file(path, content)`: Write to files
- `safe_write_workspace_file()`: Sandboxed writes

#### Shell Tools (`tools/shell_tools.py`)
- `run_shell(command)`: Execute whitelisted commands
- Restricted to: npm, node, pip, flutter, cargo, git
- Security: Command filtering and validation

#### Browser Tools (`tools/browser_tool.py`)
- `browser_run(actions)`: Execute browser automation
- Playwright-based headless testing
- Actions: goto, click, type, screenshot

#### API Tools (`tools/api_tools.py`)
- HTTP request capabilities
- Documentation lookups
- External service integration

#### MCP Gateway (`tools/mcp_gateway.py`)
- Extensible tool discovery
- External MCP server integration
- Standardized tool protocol

### 5. Memory System

**Location**: `memory/`

**Architecture**:

```
Memory Store (memory.jsonl)
    │
    ├─ Episodic Memory
    │  └─ Completed tasks, execution history
    │
    ├─ Error Memory
    │  └─ Failed implementations, QA failures, root causes
    │
    └─ Solution Memory
       └─ Successful patterns, reusable implementations
```

**Files**:
- `memory/store.py`: Persistence layer (JSONL format)
- `memory/retrieval.py`: Query and retrieval logic
- `memory/memory.jsonl`: Append-only event log

**Purpose**:
- Learn from past failures
- Avoid repeating mistakes
- Reuse successful patterns
- Track project evolution

### 6. State Management

**Location**: `core/state.py`

**AgentState Schema**:
```python
{
    "user_request": str,           # Original user goal
    "goal": str,                   # Refined objective
    "plan": ProjectPlan,           # Structured execution plan
    "codebase": Dict[str, str],    # File path -> content mapping
    "test_results": List,          # Test execution results
    "qa_report": Dict,             # QA validation report
    "status": str,                 # Current workflow status
    "retry_count": int,            # Retry attempt counter
    "messages": List[Message],     # Agent conversation history
    "errors": List[str],           # Error log
    "remediation_attempts": Dict   # Per-agent retry tracking
}
```

---

## Workflow Execution

### Standard Flow

1. **Initialization**
   - User provides high-level objective
   - Orchestrator initializes state
   - System logs objective

2. **Planning Phase**
   - PM Agent creates structured backlog
   - Steps assigned to appropriate agents
   - Dependencies tracked

3. **Implementation Phase**
   - Developer Agent claims tasks
   - Implements features with tests
   - Writes to workspace

4. **Validation Phase**
   - QA Agent executes tests
   - Runs browser automation
   - Validates acceptance criteria

5. **Deployment Phase**
   - DevOps Agent creates configs
   - Generates Dockerfile and CI/CD
   - Prepares deployment artifacts

6. **Completion**
   - All steps validated
   - Git commit prepared
   - Documentation updated

### Retry Loop

```
Developer Implementation
         │
         ▼
    QA Validation
         │
         ├─ PASS ──→ Continue
         │
         └─ FAIL ──→ Log Error
                     │
                     ▼
              Retry < max_retries?
                     │
                     ├─ YES ──→ Developer (with context)
                     │
                     └─ NO ──→ Abort & Log
```

**Retry Mechanism**:
- Maximum 3 attempts per task
- QA report included in retry context
- Error memory consulted for solutions
- Automatic abort on repeated failures

---

## Security & Permissions

### Agent Permissions Matrix

| Agent          | File Read | File Write | Shell | Browser | Git |
|----------------|-----------|------------|-------|---------|-----|
| Orchestrator   | ✓         | ✗          | ✗     | ✗       | ✗   |
| PM             | ✓         | ✗          | ✗     | ✗       | ✗   |
| Developer      | ✓         | ✓          | ✗     | ✗       | ✗   |
| QA             | ✓         | ✗          | ✗     | ✓       | ✗   |
| DevOps         | ✓         | ✓          | ✓*    | ✗       | ✓   |

*DevOps shell access is restricted to whitelisted commands only.

### Sandboxing

- All file operations occur within `workspace/` directory
- Shell commands filtered through whitelist
- No agent has unrestricted system access
- Browser automation runs in isolated context

---

## Extensibility

### Adding New Agents

1. Create agent file in `agents/`
2. Define agent node function
3. Add node to LangGraph workflow
4. Update routing logic
5. Define permissions

### Adding New Tools

1. Create tool module in `tools/`
2. Implement MCP-compatible interface
3. Register with MCP Gateway
4. Update agent permissions
5. Add to documentation

### Adding New Models

1. Update `llm/client.py` with provider
2. Add environment variable config
3. Test compatibility
4. Update documentation

---

## Data Flow

```
User Input
    ↓
Orchestrator (state initialization)
    ↓
PM Agent (creates ProjectPlan)
    ↓
State.plan → List[PlanStep]
    ↓
Router selects agent based on step.assigned_to
    ↓
Agent executes task
    ↓
Agent updates state.codebase / state.test_results
    ↓
Router evaluates state.status
    ↓
    ├─ completed → END
    ├─ failed → Retry or END
    └─ in_progress → Next agent
```

---

## Technology Stack

- **Orchestration**: LangGraph
- **Language**: Python 3.11+
- **LLM Clients**: OpenAI SDK, custom adapters
- **Browser Automation**: Playwright
- **State Management**: TypedDict (Pydantic-compatible)
- **Memory**: JSONL (append-only log)
- **Version Control**: Git

---

## Future Enhancements

1. **Multi-project Management**: Handle multiple concurrent projects
2. **Advanced Memory**: Vector embeddings for semantic search
3. **Human-in-the-Loop**: Approval gates for critical decisions
4. **Monitoring Dashboard**: Real-time agent activity visualization
5. **Plugin System**: Hot-loadable agent extensions
6. **Distributed Execution**: Multi-machine agent deployment

---

## References

- [ADR Index](./adr/README.md)
- [Agent Specifications](./AGENTS.md)
- [Memory System](./MEMORY.md)
- [MCP Design](./MCP_DESIGN.md)
