# ADR-004: JSONL for Memory Persistence

## Status

**Accepted** - 2026-06-16

## Context

The autonomous software company needs a memory system to:

1. **Learn from failures**: Remember QA failures and their solutions
2. **Reuse patterns**: Recall successful implementation approaches
3. **Track history**: Maintain episodic memory of all tasks
4. **Enable auditing**: Full traceability of agent decisions
5. **Support learning**: Improve over time by consulting past experiences

Key requirements:
- **Append-only**: No data loss, complete audit trail
- **Simple format**: Easy to read, parse, and debug
- **Version control friendly**: Can be committed to Git if needed
- **Queryable**: Support efficient retrieval of relevant memories
- **Lightweight**: No heavy database dependencies

## Decision

We will use **JSONL (JSON Lines)** format for memory persistence with a simple append-only log structure.

### Architecture

```
memory/
├── memory.jsonl          # Append-only event log
├── store.py             # Write interface
└── retrieval.py         # Query interface
```

### Memory Schema

Each memory entry is a JSON object on a single line:

```json
{"timestamp": "2026-06-16T10:30:00Z", "type": "episodic", "agent": "dev", "task_id": "task_123", "action": "implemented_feature", "details": {"file": "app.py", "lines": 150}, "outcome": "success"}
{"timestamp": "2026-06-16T10:35:00Z", "type": "error", "agent": "qa", "task_id": "task_123", "error": "Test failed: assert 2 == 3", "context": {"test_file": "test_app.py", "line": 42}}
{"timestamp": "2026-06-16T10:40:00Z", "type": "solution", "task_id": "task_123", "problem": "Off by one error", "solution": "Changed range(n) to range(n+1)", "success": true}
```

### Memory Types

#### 1. Episodic Memory
Records of completed tasks and actions:
```python
{
    "type": "episodic",
    "timestamp": "2026-06-16T10:30:00Z",
    "agent": "dev",
    "task_id": "task_123",
    "action": "implemented_feature",
    "details": {...},
    "outcome": "success"
}
```

#### 2. Error Memory
Failed implementations and their causes:
```python
{
    "type": "error",
    "timestamp": "2026-06-16T10:35:00Z",
    "agent": "qa",
    "task_id": "task_123",
    "error": "Test failed",
    "context": {...},
    "retry_attempt": 1
}
```

#### 3. Solution Memory
Successful problem resolutions:
```python
{
    "type": "solution",
    "timestamp": "2026-06-16T10:40:00Z",
    "task_id": "task_123",
    "problem": "Description of issue",
    "solution": "How it was fixed",
    "success": true
}
```

## Consequences

### Positive

✅ **Simplicity**: JSONL is human-readable and easy to work with

✅ **Append-only**: No data corruption risk, complete history preserved

✅ **No dependencies**: No database server required

✅ **Git-friendly**: Can be version controlled if needed

✅ **Debugging**: Easy to inspect with text editors

✅ **Portability**: Works on any platform, easy to backup

✅ **Streaming**: Can process large files line-by-line

### Negative

⚠️ **Query performance**: Linear scan for complex queries

⚠️ **No indexing**: Slower than proper databases for large datasets

⚠️ **File growth**: Unbounded growth over time

⚠️ **Concurrency**: No built-in concurrent write protection

⚠️ **No relations**: Must manually link related entries

### Mitigations

- **Periodic archiving**: Move old entries to archive files
- **Indexing layer**: Add in-memory index for common queries
- **File rotation**: Rotate logs when they reach size threshold
- **Write locking**: Use file locks for concurrent access
- **Future migration**: Design allows easy migration to database later

## Implementation Details

### Write Interface (memory/store.py)

```python
import json
from datetime import datetime
from pathlib import Path

MEMORY_FILE = Path("memory/memory.jsonl")

def save_memory(entry: dict):
    """Append memory entry to JSONL file"""
    entry["timestamp"] = datetime.utcnow().isoformat() + "Z"
    
    with open(MEMORY_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")

def save_episodic(agent: str, task_id: str, action: str, details: dict, outcome: str):
    save_memory({
        "type": "episodic",
        "agent": agent,
        "task_id": task_id,
        "action": action,
        "details": details,
        "outcome": outcome
    })

def save_error(agent: str, task_id: str, error: str, context: dict):
    save_memory({
        "type": "error",
        "agent": agent,
        "task_id": task_id,
        "error": error,
        "context": context
    })

def save_solution(task_id: str, problem: str, solution: str, success: bool):
    save_memory({
        "type": "solution",
        "task_id": task_id,
        "problem": problem,
        "solution": solution,
        "success": success
    })
```

### Query Interface (memory/retrieval.py)

```python
import json
from typing import List, Dict, Callable
from pathlib import Path

MEMORY_FILE = Path("memory/memory.jsonl")

def query_memories(filter_fn: Callable[[dict], bool], limit: int = 100) -> List[dict]:
    """Query memory entries with custom filter"""
    results = []
    
    with open(MEMORY_FILE, "r") as f:
        for line in f:
            if not line.strip():
                continue
            
            entry = json.loads(line)
            if filter_fn(entry):
                results.append(entry)
                
                if len(results) >= limit:
                    break
    
    return results

def get_errors_for_task(task_id: str) -> List[dict]:
    """Retrieve all errors for a specific task"""
    return query_memories(
        lambda e: e.get("type") == "error" and e.get("task_id") == task_id
    )

def get_recent_solutions(limit: int = 10) -> List[dict]:
    """Get most recent successful solutions"""
    solutions = query_memories(
        lambda e: e.get("type") == "solution" and e.get("success") == True,
        limit=limit
    )
    return list(reversed(solutions))  # Most recent first

def get_similar_errors(error_pattern: str) -> List[dict]:
    """Find errors matching a pattern"""
    return query_memories(
        lambda e: e.get("type") == "error" and error_pattern in e.get("error", "")
    )
```

### Usage Example

```python
# Developer implements feature
from memory.store import save_episodic

save_episodic(
    agent="dev",
    task_id="task_123",
    action="implemented_login",
    details={"file": "auth.py", "lines": 50},
    outcome="success"
)

# QA finds error
from memory.store import save_error

save_error(
    agent="qa",
    task_id="task_123",
    error="Login test failed: invalid token",
    context={"test": "test_login", "line": 42}
)

# Developer fixes and records solution
from memory.store import save_solution

save_solution(
    task_id="task_123",
    problem="Token validation failed due to wrong key",
    solution="Updated secret key in .env file",
    success=True
)

# Later: Query for similar issues
from memory.retrieval import get_similar_errors

past_errors = get_similar_errors("token")
# Returns all token-related errors from history
```

## Alternatives Considered

### SQLite Database
- **Pros**: Fast queries, relations, indexes, ACID guarantees
- **Cons**: Binary format, requires database management, harder to inspect
- **Verdict**: Overkill for initial implementation, consider later

### PostgreSQL
- **Pros**: Full-featured RDBMS, excellent query performance
- **Cons**: Requires server, complex setup, heavy dependency
- **Verdict**: Too complex for this use case

### MongoDB
- **Pros**: JSON-native, flexible schema, good for document storage
- **Cons**: Requires server, added complexity, potential overkill
- **Verdict**: Not needed for current scale

### Vector Database (Pinecone, Weaviate)
- **Pros**: Semantic search, similarity queries, AI-native
- **Cons**: Requires external service, added cost, complex
- **Verdict**: Future enhancement for semantic memory

### Plain JSON Array
- **Pros**: Simple, one file
- **Cons**: Must load entire file, can't append efficiently, corruption risk
- **Verdict**: Not scalable

## Implementation Plan

1. ✅ Create memory directory and JSONL file
2. ✅ Implement basic save() function
3. ⏳ Implement query interface
4. ⏳ Add memory type-specific save functions
5. ⏳ Integrate with agent workflows
6. ⏳ Add archival/rotation mechanism
7. ⏳ Implement in-memory index for performance
8. ⏳ Add semantic search with embeddings (future)

## Performance Considerations

### File Size Growth

Estimated growth rate:
- ~500 bytes per entry average
- ~1000 entries per day = 500KB/day
- 365 days = ~180MB/year

Mitigation: Rotate/archive after 100K entries (~50MB)

### Query Performance

- Linear scan: O(n) where n = number of entries
- Acceptable for <100K entries
- Add indexing if performance becomes issue

### Concurrency

- File locks prevent corruption
- Single writer at a time
- Multiple readers allowed

## Future Enhancements

### 1. Semantic Search
Add vector embeddings for similarity search:
```python
def find_similar_solutions(problem_description: str, top_k: int = 5):
    # Embed problem description
    query_vector = embed(problem_description)
    
    # Find similar past solutions
    similar = vector_search(query_vector, top_k)
    return similar
```

### 2. Automatic Archival
```python
def archive_old_memories(days_old: int = 90):
    cutoff_date = datetime.now() - timedelta(days=days_old)
    # Move old entries to archive file
```

### 3. Memory Consolidation
```python
def consolidate_memories():
    # Identify patterns in memories
    # Create higher-level insights
    # Store as "wisdom" entries
```

## Related Decisions

- [ADR-001: LangGraph Orchestration](./001-langgraph-orchestration.md)
- [ADR-003: MCP Tool Layer](./003-mcp-tool-layer.md)

## References

- [JSONL Format](https://jsonlines.org/)
- [Append-only Logs](https://engineering.linkedin.com/distributed-systems/log-what-every-software-engineer-should-know-about-real-time-datas-unifying)
- [Event Sourcing](https://martinfowler.com/eaaDev/EventSourcing.html)
