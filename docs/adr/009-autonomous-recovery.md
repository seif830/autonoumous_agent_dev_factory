# ADR 009: Autonomous Recovery and Resilience

## Status
Accepted

## Context
As the autonomous agent factory scales, developer agents will inevitably write failing code, use incorrect dependencies, or hit context window parsing errors. If the orchestration loop terminates completely on a failure, the system is brittle. 
A mature autonomous software organization must demonstrate **Autonomous Convergence**—the ability to eventually achieve a correct implementation through memory, intelligent retries, and coordination.

## Decisions

### 1. Autonomous Recovery Rate (ARR) Metric
We establish **ARR (Autonomous Recovery Rate)** as a first-class citizen in the platform's execution metrics.
- **Definition**: The percentage of tasks that initially fail QA or Architecture Review but are eventually merged into `master` successfully.
- **Goal**: Optimize for high ARR rather than first-pass completion rate. An agent that learns from a failure and fixes it is more robust than an agent that guesses correctly the first time.

### 2. Multi-Agent Lease Expiration (Deadlock Recovery)
Tasks claimed by a Developer are given a strict SQLite `lease_until` timestamp.
- **Rule**: If a Developer process crashes (e.g. LLM timeout, API quota reached, memory overflow), the lease naturally expires. The `TaskQueue` continuously runs `_release_expired_leases()` before handing out tasks.
- **Benefit**: Deadlocked tasks are organically returned to the `pending` queue, allowing healthy parallel developer agents to absorb the slack.

### 3. Memory-Guided Retries
Retries are not just looping back to the LLM. 
- **Rule**: Every retry MUST inject the `Error Memory` and `QA Feedback` into the prompt. The developer agent is explicitly instructed to review its past failure to prevent cyclic hallucination.

### 4. Architectural Authority
The Architecture Review Agent stands as the ultimate authority over implementation. 
- **Rule**: If a developer repeatedly fails to align with the `Architectural Memory` after N retries, the task fails permanently, preserving the project's structural integrity over raw feature completion.

## Consequences
- **Positive**: The system becomes highly fault-tolerant. Transient LLM API failures no longer kill the project build. Complex tasks organically resolve through iterative testing.
- **Negative**: Increased execution time. Higher overall token consumption per successfully completed task.
