# ADR 007: Shared Project Memory

## Status
Accepted

## Context
As the autonomous agent factory evolves into a self-improving team of specialized roles (Architect, Product Manager, multiple Developers, QA), agents require a global source of truth about the application they are building.
Currently, agents rely exclusively on transient LangGraph state dicts, meaning a Developer working on Task B might not understand the decisions made by the Developer who worked on Task A. 
We need a Shared Project Memory architecture that records architectural decisions, environment variables, APIs, and cross-cutting project knowledge that all agents can read from and write to.

## Decision
We will implement a **Shared Project Memory** subsystem. This subsystem will exist as a dedicated directory of context files (e.g., `memory/project_context/`) or a dedicated JSON/SQLite key-value store, queried dynamically by agents during execution.

### Components
1. **Architectural Memory**: Created by the Architect Agent (a new role). Contains high-level design documents, tech stack justifications, and interface contracts.
2. **Implementation Memory**: Maintained by Developers. Contains records of created functions, API endpoints, and schema definitions.
3. **Error Memory (Self-Improvement)**: Existing `memory.jsonl` structure will be expanded. When a QA agent fails a build, the root cause analysis is written to the Error Memory so future developers can avoid repeating the same coding mistake.

### Workflow Integration
- **Context Injection**: Before any agent generates a prompt to an LLM, the Orchestrator will query the Shared Memory for relevant context based on the agent's current task (using Retrieval-Augmented Generation or simple keyword filtering).
- **Documentation Agent**: A new specialized background role or routine will monitor project files and automatically update the Implementation Memory, ensuring it never goes stale.

## Consequences
- **Positive**: Enables massively parallel multi-agent development. Reduces hallucinations and redundant code generation. Ensures the system learns from its own failures autonomously.
- **Negative**: High risk of token bloat if the memory context grows too large and is injected blindly into prompts. Retrieval logic must be precise.
