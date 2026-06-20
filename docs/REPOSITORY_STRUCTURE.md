# Repository Structure

## Overview

This document describes the organization of the Autonomous Software Company codebase. The structure is designed to be modular, maintainable, and easily extensible.

---

## Directory Layout

```
autonomous_agent_factory/
│
├── agents/                          # Agent implementations
│   ├── __init__.py
│   ├── orchestrator_agent.py        # Entry point and progress monitoring
│   ├── pm_agent.py                  # Product Manager - planning & architecture
│   ├── dev_agent.py                 # Developer - code implementation
│   ├── qa_agent.py                  # QA - testing and validation
│   └── devops_agent.py              # DevOps - deployment and CI/CD
│
├── core/                            # Core orchestration logic
│   ├── __init__.py
│   ├── graph.py                     # LangGraph workflow definition
│   ├── router.py                    # Agent routing logic
│   └── state.py                     # State management and schemas
│
├── llm/                             # LLM client abstraction
│   ├── __init__.py
│   ├── client.py                    # Model-agnostic LLM interface
│   └── prompts.py                   # Agent prompts and system messages
│
├── tools/                           # MCP-compatible tool layer
│   ├── __init__.py
│   ├── file_tools.py                # File read/write operations
│   ├── shell_tools.py               # Restricted shell command execution
│   ├── browser_tool.py              # Playwright browser automation
│   ├── api_tools.py                 # HTTP requests and API calls
│   └── mcp_gateway.py               # MCP protocol gateway
│
├── memory/                          # Memory and learning system
│   ├── __init__.py
│   ├── store.py                     # Persistence layer (JSONL)
│   ├── retrieval.py                 # Query and search logic
│   └── memory.jsonl                 # Append-only event log
│
├── workspace/                       # Sandboxed execution environment
│   └── .gitkeep                     # Projects created here
│
├── docs/                            # Documentation
│   ├── ARCHITECTURE.md              # System architecture overview
│   ├── REPOSITORY_STRUCTURE.md      # This file
│   ├── AGENTS.md                    # Agent specifications
│   ├── MEMORY.md                    # Memory system design
│   ├── MCP_DESIGN.md                # MCP layer documentation
│   ├── BACKLOG.md                   # Development backlog
│   └── adr/                         # Architecture Decision Records
│       ├── README.md                # ADR index
│       ├── 001-langgraph-orchestration.md
│       ├── 002-model-agnostic-design.md
│       ├── 003-mcp-tool-layer.md
│       ├── 004-jsonl-memory.md
│       └── 005-workspace-sandboxing.md
│
├── tests/                           # Test suite
│   ├── __init__.py
│   ├── test_agents.py               # Agent unit tests
│   ├── test_tools.py                # Tool layer tests
│   ├── test_memory.py               # Memory system tests
│   └── test_integration.py          # End-to-end integration tests
│
├── .env.example                     # Environment variable template
├── .gitignore                       # Git ignore rules
├── main.py                          # Entry point
├── requirements.txt                 # Python dependencies
└── README.md                        # Project overview
```

---

## Module Descriptions

### `/agents` - Agent Implementations

Each agent is a self-contained module with a single node function that processes the AgentState.

**Key Files**:
- `orchestrator_agent.py`: System coordinator, handles initialization and monitoring
- `pm_agent.py`: Creates project plans and architecture decisions
- `dev_agent.py`: Implements features and writes code
- `qa_agent.py`: Validates code quality and runs tests
- `devops_agent.py`: Creates deployment configurations

**Design Pattern**: Each agent follows the signature:
```python
def agent_node(state: AgentState) -> AgentState:
    # Process state
    # Call tools
    # Update state
    return state
```

### `/core` - Orchestration

The heart of the system, built on LangGraph.

**Key Files**:
- `graph.py`: Defines the workflow graph with nodes and edges
- `router.py`: Conditional routing logic based on state
- `state.py`: TypedDict definitions for state management

**Responsibilities**:
- Workflow execution
- State transitions
- Agent coordination
- Error recovery

### `/llm` - Language Model Interface

Model-agnostic abstraction layer for LLM interactions.

**Key Files**:
- `client.py`: Unified interface supporting OpenAI, OpenRouter, Ollama
- `prompts.py`: Centralized prompt templates

**Features**:
- Environment-based configuration
- Fallback model support
- Response parsing utilities
- Token usage tracking

### `/tools` - Tool Layer

MCP-compatible tools that agents use to interact with the system.

**Key Files**:
- `file_tools.py`: File I/O operations (workspace-scoped)
- `shell_tools.py`: Whitelisted command execution
- `browser_tool.py`: Playwright automation
- `api_tools.py`: HTTP request utilities
- `mcp_gateway.py`: External tool server integration

**Security**:
- Permission-based access control
- Command whitelisting
- Workspace sandboxing
- Input validation

### `/memory` - Learning System

Persistent memory for continuous improvement.

**Key Files**:
- `store.py`: JSONL append-only storage
- `retrieval.py`: Query interface for memory lookup
- `memory.jsonl`: Event log database

**Memory Types**:
1. **Episodic**: Task completions, decisions made
2. **Error**: Failures, bugs, root causes
3. **Solution**: Successful patterns, implementations

### `/workspace` - Execution Sandbox

All generated projects and code artifacts are created here.

**Purpose**:
- Isolate agent file operations
- Prevent accidental system file modifications
- Enable safe parallel project execution
- Simplify cleanup

### `/docs` - Documentation

Comprehensive system documentation.

**Structure**:
- High-level design documents
- Architecture Decision Records (ADRs)
- API documentation
- Development guides

### `/tests` - Test Suite

Automated tests for all system components.

**Coverage**:
- Unit tests for individual agents
- Tool layer validation
- Memory system tests
- Integration/end-to-end scenarios

---

## File Naming Conventions

### Python Modules
- `lowercase_with_underscores.py`
- Agent files: `{role}_agent.py`
- Test files: `test_{module}.py`

### Documentation
- `UPPERCASE_WITH_UNDERSCORES.md` for major docs
- `lowercase-with-dashes.md` for ADRs

### Configuration
- `.env` for environment variables
- `.{tool}ignore` for tool-specific ignore files

---

## Import Structure

### Recommended Import Order
```python
# Standard library
import os
import json
from typing import Dict, List

# Third-party
from langgraph.graph import StateGraph
from openai import OpenAI

# Local - core
from core.state import AgentState
from core.router import route

# Local - domain
from agents.dev_agent import dev_node
from tools.file_tools import write_file
from memory.store import save
```

### Avoid Circular Imports
- `core/` should not import from `agents/`
- `agents/` can import from `core/`, `tools/`, `llm/`, `memory/`
- `tools/` should be self-contained
- `llm/` should be self-contained

---

## Configuration Management

### Environment Variables

**Required**:
```bash
# LLM Configuration
OPENAI_API_KEY=sk-...              # For OpenAI models
OPENROUTER_API_KEY=sk-...          # For OpenRouter
OLLAMA_BASE_URL=http://localhost:11434  # For local Ollama

# Model Selection
LLM_PROVIDER=openai                # openai | openrouter | ollama
LLM_MODEL=gpt-4                    # Model identifier

# System Configuration
MAX_RETRIES=3
WORKSPACE_DIR=workspace
MEMORY_FILE=memory/memory.jsonl
```

**Optional**:
```bash
# Logging
LOG_LEVEL=INFO
LOG_FILE=agent_factory.log

# Browser Automation
HEADLESS_BROWSER=true
BROWSER_TIMEOUT=30000
```

### `.gitignore` Essentials
```gitignore
# Environment
.env
*.env.local

# Python
__pycache__/
*.py[cod]
*$py.class
.pytest_cache/

# Workspace (generated projects)
workspace/*
!workspace/.gitkeep

# Memory (contains potentially sensitive data)
memory/memory.jsonl

# IDE
.vscode/
.idea/
*.swp

# Logs
*.log
```

---

## Adding New Components

### Adding a New Agent

1. Create `agents/{role}_agent.py`
2. Implement `{role}_node(state: AgentState) -> AgentState`
3. Add node to `core/graph.py`
4. Update routing logic in `core/router.py`
5. Define permissions in documentation
6. Add tests in `tests/test_agents.py`

### Adding a New Tool

1. Create `tools/{tool_name}_tools.py`
2. Implement tool functions with validation
3. Register in `tools/mcp_gateway.py` if needed
4. Update agent permissions
5. Add tests in `tests/test_tools.py`
6. Document in `docs/TOOLS.md`

### Adding a New Memory Type

1. Extend schema in `memory/store.py`
2. Add retrieval methods in `memory/retrieval.py`
3. Update agents to log new memory type
4. Add tests in `tests/test_memory.py`
5. Document in `docs/MEMORY.md`

---

## Development Workflow

### Local Development

```bash
# Setup
git clone <repository>
cd autonomous_agent_factory
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install

# Configure
cp .env.example .env
# Edit .env with your API keys

# Run
python main.py

# Test
pytest tests/
pytest --cov=. tests/  # With coverage
```

### Code Quality

```bash
# Linting
flake8 agents/ core/ tools/ llm/ memory/

# Type checking
mypy agents/ core/ tools/

# Formatting
black agents/ core/ tools/ llm/ memory/
```

---

## Deployment Structure

### Production
```
/opt/autonomous_agent_factory/
├── venv/                    # Virtual environment
├── agents/
├── core/
├── tools/
├── llm/
├── memory/
├── workspace/               # Persistent volume
├── .env                     # Production secrets
└── main.py
```

### Container Structure
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "main.py"]
```

---

## Maintenance

### Log Files
- Application logs: `logs/agent_factory.log`
- Memory events: `memory/memory.jsonl`
- Workspace artifacts: `workspace/{project_name}/`

### Backup Strategy
- Daily: `memory/memory.jsonl`
- Weekly: Full workspace backup
- On demand: Before major refactors

### Cleanup
```bash
# Clear workspace
rm -rf workspace/*
git checkout workspace/.gitkeep

# Reset memory (caution!)
rm memory/memory.jsonl
touch memory/memory.jsonl
```

---

## References

- [Architecture Overview](./ARCHITECTURE.md)
- [Agent Specifications](./AGENTS.md)
- [Development Guide](./DEVELOPMENT.md)
- [ADR Index](./adr/README.md)
