# ADR 008: Organizational Scaling and Code Ownership

## Status
Accepted

## Context
As the autonomous agent factory scales to support parallel multi-developer workflows, transient memory and single-threaded execution are insufficient. Parallel developers without strict coordination will inherently cause race conditions, overwrite each other's files, and violate architectural principles.
To support a mature, scalable, autonomous software organization capable of building large applications, we must implement organizational scaling rules regarding code ownership, branching, and automated review gates.

## Decisions

### 1. Branch-Per-Task Workflow
Every developer agent will execute its task on a dedicated git branch (`feature/{task_id}`). 
- **Benefit**: Ensures code isolation and prevents mid-task overwrites by concurrent agents.
- **Process**: Developer claims task -> Checkout `master` -> Branch `feature/{task_id}` -> Implement -> Commit.

### 2. Code Ownership Boundaries
When an agent implements a component, they are logged as its `owner` in the Shared Memory `implementation_memory` table.
- **Rule**: No developer may modify components they do not own. If a modification is required, the developer must either request the owner to implement it or submit the modification to an Architecture Review.
- **Storage**: Evaluated via the `owner` column in the SQLite Implementation Memory.

### 3. Architecture Review Agent
A new agent (`Architecture Review Agent`) will act as the gatekeeper between Developer implementation and QA execution. 
- **Responsibility**: It evaluates the code delta on the feature branch. It ensures:
  1. The code adheres strictly to the Architectural Memory (which explicitly overrides all other memory sources).
  2. The code does not unnecessarily duplicate existing implementation memory.
  3. Non-owners have justified their modifications to foreign components.
- **Routing**: Dev -> Architecture Review -> QA. If Review fails, the branch goes back to Dev.

### 4. Merge Conflict Resolution
When QA passes a feature branch, it must be merged back into `master`. 
- **Process**: An automated merge attempt is made. If conflicts exist, the Architecture Review Agent analyzes the conflict markers and issues targeted instructions back to the Developer Agent to resolve the conflict locally before re-evaluating.

### 5. Dependency-Aware Scheduling
The `TaskQueue` claim logic will strictly enforce that no task is assigned unless all dependencies in the `dependencies` array are marked as `completed` and successfully merged into the `master` branch.

## Consequences
- **Positive**: Massively increases system stability. Eliminates code-clobbering and architectural drift. Prepares the system for highly concurrent, multi-agent deployment.
- **Negative**: Adds significant operational overhead to task lifecycles (branching, merging, reviewing) which may increase the total LLM token usage and execution time per feature.
