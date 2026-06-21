# Autonomous Benchmark Suite

The Autonomous Agent Factory includes a robust, technology-agnostic benchmarking suite to evaluate the orchestration capabilities of the Product Manager, Project Manager, Developer, and QA agents.

Benchmarks strictly define objectives and acceptance criteria but **do not mandate specific languages, frameworks, or libraries**. The agents autonomously negotiate the optimal tech stack.

## Running a Benchmark

You can trigger a benchmark by referencing its ID via the CLI:
```bash
python main.py --benchmark benchmark_1
```

## Benchmark List

### Benchmark 1: CLI Game
**Objective**: Build a command-line Tic-Tac-Toe game.
**Criteria**:
- Playable from terminal
- Turn switching
- Win detection
- Draw detection
- Invalid move handling
- Automated tests
- Successful build & execution

### Benchmark 2: REST API
**Objective**: Build a simple CRUD API.
**Criteria**:
- Create, Read, Update, Delete operations
- Automated tests
- API documentation
- Successful execution

### Benchmark 3: Todo Application
**Objective**: Build a web-based todo application.
**Criteria**:
- Create, Edit, Delete tasks
- Persistence
- Browser validation
- Automated tests

### Benchmark 4: Mobile Notes Application
**Objective**: Build a mobile notes application.
**Criteria**:
- Create, Edit, Delete notes
- Local persistence
- Application launches successfully
- Automated tests

### Benchmark 5: Backend Service
**Objective**: Build a backend service exposing business functionality.
**Criteria**:
- API endpoints
- Data persistence
- Automated tests
- Documentation
- Successful execution

## Evaluation Rules
A benchmark is only considered **Passed** if:
1. Required files physically exist.
2. The dynamic build/test commands succeed.
3. The QA Agent provides hard evidence of execution.
4. Git commit is finalized in the workspace.
