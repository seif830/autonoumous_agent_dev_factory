# Architecture Decision Records (ADR)

## Overview

This directory contains Architecture Decision Records (ADRs) documenting key architectural decisions made during the development of the Autonomous Software Company platform.

## Format

Each ADR follows the standard format:
- **Title**: Short descriptive name
- **Status**: Proposed | Accepted | Deprecated | Superseded
- **Context**: What prompted this decision
- **Decision**: What we decided to do
- **Consequences**: Expected outcomes and tradeoffs

## Index

### Core Architecture

| ID | Title | Status | Date |
|----|-------|--------|------|
| [001](./001-langgraph-orchestration.md) | Use LangGraph for Agent Orchestration | Accepted | 2026-06-15 |
| [002](./002-model-agnostic-design.md) | Model-Agnostic LLM Interface | Accepted | 2026-06-15 |
| [003](./003-mcp-tool-layer.md) | MCP-Compatible Tool Layer | Accepted | 2026-06-16 |
| [004](./004-jsonl-memory.md) | JSONL for Memory Persistence | Accepted | 2026-06-16 |
| [005](./005-workspace-sandboxing.md) | Workspace Directory Sandboxing | Accepted | 2026-06-17 |

### Future Considerations

- Vector-based memory search
- Distributed agent execution
- Human-in-the-loop approval gates
- Multi-tenant workspace management

## Creating New ADRs

When making significant architectural decisions:

1. Copy the template from `000-template.md`
2. Number it sequentially (e.g., `006-title.md`)
3. Fill in all sections
4. Update this index
5. Submit for team review

## Modifying ADRs

ADRs are immutable once accepted. To change a decision:

1. Create a new ADR that supersedes the old one
2. Update the old ADR's status to "Superseded by ADR-XXX"
3. Document why the change was necessary

## References

- [ADR Process Guide](https://adr.github.io/)
- [MADR Template](https://adr.github.io/madr/)
