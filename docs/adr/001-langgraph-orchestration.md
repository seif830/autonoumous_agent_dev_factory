# ADR-001: Use LangGraph for Agent Orchestration

## Status

**Accepted** - 2026-06-15

## Context

The autonomous software company requires a robust orchestration framework to coordinate multiple AI agents working together on complex software development tasks. Key requirements include:

1. **Stateful workflows**: Agents need to share context and state across multiple steps
2. **Conditional routing**: Different agents should be invoked based on task type and current state
3. **Error recovery**: System must handle failures and implement retry logic
4. **Observable execution**: We need visibility into agent decisions and state transitions
5. **Extensibility**: Easy to add new agents and modify workflows

Several orchestration options were considered:
- **CrewAI**: Simpler, but less flexible for complex routing
- **AutoGen**: Powerful, but more complex conversation patterns
- **LangGraph**: Graph-based workflows with excellent state management
- **Custom implementation**: Full control, but significant development overhead

## Decision

We will use **LangGraph** as the primary orchestration framework for agent coordination.

### Implementation Details

- **StateGraph**: Define agents as nodes in a directed graph
- **Conditional edges**: Route between agents based on state evaluation
- **TypedDict state**: Strongly-typed state management for reliability
- **Retry patterns**: Built-in support for error recovery loops

### Example Structure

```python
from langgraph.graph import StateGraph, END

workflow = StateGraph(AgentState)

# Add agent nodes
workflow.add_node("orchestrator", orchestrator_node)
workflow.add_node("pm", pm_node)
workflow.add_node("dev", dev_node)
workflow.add_node("qa", qa_node)
workflow.add_node("devops", devops_node)

# Define routing
workflow.set_entry_point("orchestrator")
workflow.add_conditional_edges("dev", route_logic, {
    "qa": "qa",
    "end": END
})

app = workflow.compile()
```

## Consequences

### Positive

✅ **Clear workflow visualization**: Graph structure makes agent flow explicit and understandable

✅ **Excellent state management**: TypedDict integration provides type safety and clear state contracts

✅ **Flexible routing**: Conditional edges allow complex decision logic without hardcoded paths

✅ **Built-in observability**: LangGraph provides execution traces and state snapshots

✅ **Active development**: LangChain team actively maintains and improves LangGraph

✅ **Retry patterns**: Native support for error recovery and retry loops

✅ **Checkpointing**: Built-in support for state persistence (future feature)

### Negative

⚠️ **Learning curve**: Team needs to understand graph-based programming model

⚠️ **Dependency**: Tied to LangChain ecosystem (mitigated by abstraction layers)

⚠️ **Debugging complexity**: Graph execution can be harder to debug than linear code

⚠️ **Version stability**: LangGraph is relatively new, API may evolve

### Mitigations

- **Documentation**: Comprehensive examples and architecture docs
- **Abstraction**: Keep agent logic independent of LangGraph specifics
- **Testing**: Extensive integration tests to catch breaking changes
- **Monitoring**: Detailed logging of state transitions

## Alternatives Considered

### CrewAI
- **Pros**: Simpler mental model, less boilerplate
- **Cons**: Limited routing flexibility, harder to implement retry loops
- **Verdict**: Not flexible enough for complex workflows

### AutoGen
- **Pros**: Powerful conversation patterns, Microsoft-backed
- **Cons**: More complex setup, conversation-focused rather than workflow-focused
- **Verdict**: Overkill for our use case

### Custom Implementation
- **Pros**: Full control, no external dependencies
- **Cons**: Significant development time, need to reinvent state management
- **Verdict**: Not worth the development cost

## Implementation Plan

1. ✅ Define AgentState TypedDict with all required fields
2. ✅ Create basic workflow graph with dev → qa loop
3. ✅ Implement conditional routing logic
4. ✅ Add retry mechanism with max attempts
5. ✅ Expand to full agent set (orchestrator, pm, devops)
6. 🔄 Add state checkpointing for long-running tasks (future)
7. 🔄 Implement workflow visualization tools (future)

## Related Decisions

- [ADR-002: Model-Agnostic Design](./002-model-agnostic-design.md)
- [ADR-005: Workspace Sandboxing](./005-workspace-sandboxing.md)

## References

- [LangGraph Documentation](https://python.langchain.com/docs/langgraph)
- [LangGraph GitHub](https://github.com/langchain-ai/langgraph)
- [State Management Patterns](https://python.langchain.com/docs/langgraph/concepts/)
