# Memory System Design

## Overview

The memory system enables the Autonomous Software Company to learn from past experiences, avoid repeating mistakes, and reuse successful patterns. It implements a simple yet effective JSONL-based persistence layer with three types of memory.

---

## Architecture

```
Memory System
├── Episodic Memory (What happened)
├── Error Memory (What went wrong)
└── Solution Memory (What worked)
```

### Storage Format

- **Format**: JSONL (JSON Lines)
- **File**: `memory/memory.jsonl`
- **Pattern**: Append-only log
- **Schema**: One JSON object per line

---

## Memory Types

### 1. Episodic Memory

**Purpose**: Record of all tasks and actions performed by agents.

**Schema**:
```python
{
    "type": "episodic",
    "timestamp": "2026-06-20T13:45:00Z",
    "agent": "dev",
    "task_id": "task_123",
    "action": "implemented_feature",
    "details": {
        "file": "app.py",
        "lines_of_code": 150,
        "functions_added": ["login", "logout"]
    },
    "outcome": "success"
}
```

**Use Cases**:
- Track agent activity over time
- Analyze productivity patterns
- Debug workflow issues
- Generate project history reports

**Example**:
```python
from memory.store import save_episodic

save_episodic(
    agent="dev",
    task_id="task_123",
    action="implemented_authentication",
    details={"file": "auth.py", "lines": 200},
    outcome="success"
)
```

### 2. Error Memory

**Purpose**: Record of failures, bugs, and issues encountered.

**Schema**:
```python
{
    "type": "error",
    "timestamp": "2026-06-20T13:50:00Z",
    "agent": "qa",
    "task_id": "task_123",
    "error": "AssertionError: Expected 200, got 401",
    "context": {
        "test_file": "test_auth.py",
        "line": 42,
        "code_snippet": "assert response.status_code == 200"
    },
    "retry_attempt": 1
}
```

**Use Cases**:
- Learn from past failures
- Avoid repeating same mistakes
- Provide context for retry attempts
- Identify patterns in failures

**Example**:
```python
from memory.store import save_error

save_error(
    agent="qa",
    task_id="task_123",
    error="Login test failed: invalid credentials",
    context={
        "test": "test_login_success",
        "expected": "200 OK",
        "actual": "401 Unauthorized"
    }
)
```

### 3. Solution Memory

**Purpose**: Record of successful problem resolutions.

**Schema**:
```python
{
    "type": "solution",
    "timestamp": "2026-06-20T14:00:00Z",
    "task_id": "task_123",
    "problem": "Authentication failing due to missing secret key",
    "solution": "Added SECRET_KEY to environment variables and updated config loader",
    "success": true,
    "related_errors": ["error_id_456"],
    "pattern": "configuration_issue"
}
```

**Use Cases**:
- Reuse proven solutions
- Build knowledge base
- Suggest fixes for similar problems
- Train agents on best practices

**Example**:
```python
from memory.store import save_solution

save_solution(
    task_id="task_123",
    problem="API authentication test failing with 401",
    solution="Added JWT token validation and fixed secret key configuration",
    success=True
)
```

---

## Implementation

### Write Interface (`memory/store.py`)

```python
import json
from datetime import datetime
from pathlib import Path

MEMORY_FILE = Path("memory/memory.jsonl")

def save(entry: dict):
    """Append memory entry to JSONL file"""
    # Add timestamp if not present
    if "timestamp" not in entry:
        entry["timestamp"] = datetime.utcnow().isoformat() + "Z"
    
    # Append to file
    with open(MEMORY_FILE, "a") as f:
        f.write(json.dumps(entry) + "\n")

def save_episodic(agent: str, task_id: str, action: str, details: dict, outcome: str):
    """Save episodic memory entry"""
    save({
        "type": "episodic",
        "agent": agent,
        "task_id": task_id,
        "action": action,
        "details": details,
        "outcome": outcome
    })

def save_error(agent: str, task_id: str, error: str, context: dict):
    """Save error memory entry"""
    save({
        "type": "error",
        "agent": agent,
        "task_id": task_id,
        "error": error,
        "context": context
    })

def save_solution(task_id: str, problem: str, solution: str, success: bool):
    """Save solution memory entry"""
    save({
        "type": "solution",
        "task_id": task_id,
        "problem": problem,
        "solution": solution,
        "success": success
    })
```

### Query Interface (`memory/retrieval.py`)

```python
import json
from typing import List, Dict, Callable
from pathlib import Path

MEMORY_FILE = Path("memory/memory.jsonl")

def query_memories(filter_fn: Callable[[dict], bool], limit: int = 100) -> List[dict]:
    """
    Query memory entries with custom filter function
    
    Args:
        filter_fn: Function that takes a memory entry and returns True if it matches
        limit: Maximum number of results to return
        
    Returns:
        List of matching memory entries
    """
    if not MEMORY_FILE.exists():
        return []
    
    results = []
    
    with open(MEMORY_FILE, "r") as f:
        for line in f:
            if not line.strip():
                continue
            
            try:
                entry = json.loads(line)
                if filter_fn(entry):
                    results.append(entry)
                    
                    if len(results) >= limit:
                        break
            except json.JSONDecodeError:
                continue  # Skip malformed lines
    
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
        lambda e: e.get("type") == "error" and error_pattern.lower() in e.get("error", "").lower()
    )

def get_agent_history(agent: str, limit: int = 50) -> List[dict]:
    """Get recent actions by a specific agent"""
    return query_memories(
        lambda e: e.get("agent") == agent,
        limit=limit
    )

def get_successful_patterns(pattern_type: str = None) -> List[dict]:
    """Get successful solution patterns"""
    if pattern_type:
        return query_memories(
            lambda e: (e.get("type") == "solution" and 
                      e.get("success") == True and
                      e.get("pattern") == pattern_type)
        )
    else:
        return query_memories(
            lambda e: e.get("type") == "solution" and e.get("success") == True
        )
```

---

## Usage Patterns

### During Development

**Developer Agent** records implementation:
```python
# Before starting task
from memory.store import save_episodic

save_episodic(
    agent="dev",
    task_id=current_task_id,
    action="started_implementation",
    details={"task": current_task.title},
    outcome="in_progress"
)

# After completing task
save_episodic(
    agent="dev",
    task_id=current_task_id,
    action="completed_implementation",
    details={"files_created": list(new_files.keys())},
    outcome="success"
)
```

### During QA Testing

**QA Agent** records test results:
```python
from memory.store import save_error, save_episodic

# Run tests
test_results = execute_tests()

if test_results["failures"]:
    # Record each failure
    for failure in test_results["failures"]:
        save_error(
            agent="qa",
            task_id=current_task_id,
            error=failure["error"],
            context=failure["context"]
        )
else:
    # Record success
    save_episodic(
        agent="qa",
        task_id=current_task_id,
        action="tests_passed",
        details={"tests_run": test_results["total"]},
        outcome="success"
    )
```

### During Retry Loops

**Developer Agent** consults memory before retry:
```python
from memory.retrieval import get_errors_for_task, get_similar_errors

# Get errors from this task
task_errors = get_errors_for_task(current_task_id)

# Get similar errors from history
similar_errors = get_similar_errors(task_errors[0]["error"])

# Look for past solutions
from memory.retrieval import get_successful_patterns

past_solutions = []
for error in similar_errors:
    solutions = query_memories(
        lambda e: (e.get("type") == "solution" and 
                  error["task_id"] in e.get("related_errors", []))
    )
    past_solutions.extend(solutions)

# Use past solutions to inform retry
if past_solutions:
    print(f"Found {len(past_solutions)} similar solutions in memory")
    # Apply learnings...
```

### Recording Solutions

After fixing an issue:
```python
from memory.store import save_solution

save_solution(
    task_id=current_task_id,
    problem="API endpoint returning 500 error on POST requests",
    solution="Added input validation and fixed SQL injection vulnerability in user creation endpoint",
    success=True
)
```

---

## Query Examples

### Find All Failures for a Specific Agent

```python
from memory.retrieval import get_agent_history

qa_history = get_agent_history("qa", limit=100)
failures = [h for h in qa_history if h.get("type") == "error"]

print(f"QA agent has recorded {len(failures)} failures")
```

### Analyze Success Rate Over Time

```python
import json
from collections import Counter

def analyze_success_rate():
    with open("memory/memory.jsonl") as f:
        memories = [json.loads(line) for line in f if line.strip()]
    
    episodic = [m for m in memories if m.get("type") == "episodic"]
    
    outcomes = Counter(m.get("outcome") for m in episodic)
    
    total = sum(outcomes.values())
    success_rate = (outcomes["success"] / total * 100) if total > 0 else 0
    
    return {
        "total_tasks": total,
        "successful": outcomes["success"],
        "failed": outcomes.get("failed", 0),
        "success_rate": f"{success_rate:.1f}%"
    }
```

### Find Most Common Error Patterns

```python
from collections import Counter
from memory.retrieval import query_memories

def find_common_errors(limit=10):
    errors = query_memories(lambda e: e.get("type") == "error")
    
    # Extract error types
    error_types = []
    for error in errors:
        error_msg = error.get("error", "")
        # Simple categorization (can be improved)
        if "AssertionError" in error_msg:
            error_types.append("assertion_failure")
        elif "404" in error_msg or "500" in error_msg:
            error_types.append("http_error")
        elif "TypeError" in error_msg or "AttributeError" in error_msg:
            error_types.append("type_error")
        else:
            error_types.append("other")
    
    return Counter(error_types).most_common(limit)
```

---

## Maintenance

### File Rotation

When memory file grows too large:

```python
from pathlib import Path
import shutil
from datetime import datetime

def rotate_memory_file(max_size_mb=50):
    """Rotate memory file when it exceeds max size"""
    memory_file = Path("memory/memory.jsonl")
    
    if not memory_file.exists():
        return
    
    file_size_mb = memory_file.stat().st_size / (1024 * 1024)
    
    if file_size_mb > max_size_mb:
        # Create archive filename
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        archive_name = f"memory/archive/memory_{timestamp}.jsonl"
        
        # Move current file to archive
        Path("memory/archive").mkdir(exist_ok=True)
        shutil.move(str(memory_file), archive_name)
        
        # Create new empty file
        memory_file.touch()
        
        print(f"Rotated memory file to {archive_name}")
```

### Archival

Archive old memories:

```python
from datetime import datetime, timedelta
import json

def archive_old_memories(days_old=90):
    """Move memories older than specified days to archive"""
    cutoff_date = datetime.now() - timedelta(days=days_old)
    cutoff_str = cutoff_date.isoformat() + "Z"
    
    recent_memories = []
    archived_memories = []
    
    with open("memory/memory.jsonl", "r") as f:
        for line in f:
            if not line.strip():
                continue
            
            memory = json.loads(line)
            if memory.get("timestamp", "") < cutoff_str:
                archived_memories.append(memory)
            else:
                recent_memories.append(memory)
    
    # Write recent memories back
    with open("memory/memory.jsonl", "w") as f:
        for memory in recent_memories:
            f.write(json.dumps(memory) + "\n")
    
    # Write archived memories
    if archived_memories:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        with open(f"memory/archive/old_memories_{timestamp}.jsonl", "w") as f:
            for memory in archived_memories:
                f.write(json.dumps(memory) + "\n")
    
    print(f"Archived {len(archived_memories)} old memories")
    print(f"Kept {len(recent_memories)} recent memories")
```

---

## Future Enhancements

### 1. Semantic Search with Embeddings

Add vector similarity search for finding related memories:

```python
from openai import OpenAI

client = OpenAI()

def embed_text(text: str) -> List[float]:
    """Generate embedding for text"""
    response = client.embeddings.create(
        model="text-embedding-ada-002",
        input=text
    )
    return response.data[0].embedding

def find_similar_solutions(problem_description: str, top_k: int = 5):
    """Find similar solutions using semantic search"""
    # Embed the problem
    query_vector = embed_text(problem_description)
    
    # Load all solutions with embeddings
    solutions = query_memories(lambda e: e.get("type") == "solution")
    
    # Calculate similarities
    similarities = []
    for solution in solutions:
        if "embedding" in solution:
            similarity = cosine_similarity(query_vector, solution["embedding"])
            similarities.append((similarity, solution))
    
    # Return top k
    similarities.sort(reverse=True, key=lambda x: x[0])
    return [s[1] for s in similarities[:top_k]]
```

### 2. Memory Consolidation

Periodically consolidate memories into higher-level insights:

```python
def consolidate_memories():
    """Create higher-level patterns from individual memories"""
    errors = query_memories(lambda e: e.get("type") == "error")
    solutions = query_memories(lambda e: e.get("type") == "solution")
    
    # Group errors by pattern
    error_patterns = group_by_pattern(errors)
    
    # Create wisdom entries
    for pattern, pattern_errors in error_patterns.items():
        related_solutions = [s for s in solutions 
                           if any(e["task_id"] in s.get("related_errors", []) 
                                 for e in pattern_errors)]
        
        if related_solutions:
            save({
                "type": "wisdom",
                "pattern": pattern,
                "occurrences": len(pattern_errors),
                "common_solutions": extract_common_solutions(related_solutions),
                "success_rate": calculate_success_rate(related_solutions)
            })
```

### 3. Memory Statistics Dashboard

```python
def generate_memory_stats():
    """Generate statistics about memory contents"""
    with open("memory/memory.jsonl") as f:
        memories = [json.loads(line) for line in f if line.strip()]
    
    stats = {
        "total_memories": len(memories),
        "by_type": Counter(m.get("type") for m in memories),
        "by_agent": Counter(m.get("agent") for m in memories if "agent" in m),
        "date_range": {
            "earliest": min(m.get("timestamp") for m in memories),
            "latest": max(m.get("timestamp") for m in memories)
        },
        "success_rate": calculate_overall_success_rate(memories)
    }
    
    return stats
```

---

## Best Practices

### 1. Always Add Context

Include enough context to understand the memory later:

```python
# ❌ Bad - not enough context
save_error(agent="qa", task_id="123", error="Test failed", context={})

# ✅ Good - rich context
save_error(
    agent="qa",
    task_id="123",
    error="Authentication test failed: JWT token validation returned 401",
    context={
        "test_file": "test_auth.py",
        "test_function": "test_jwt_authentication",
        "line": 42,
        "expected": "200 OK with valid user data",
        "actual": "401 Unauthorized",
        "token_used": "eyJhbGciOiJIUzI1...",
        "environment": "development"
    }
)
```

### 2. Link Related Memories

Connect errors to their solutions:

```python
# Save error and get its task_id
save_error(agent="qa", task_id="task_456", error="Bug XYZ", context={...})

# Later, when fixed
save_solution(
    task_id="task_456",
    problem="Bug XYZ",
    solution="Fixed by doing ABC",
    success=True
)
```

### 3. Query Before Acting

Check memory before starting work:

```python
# Before implementing a feature
similar_tasks = query_memories(
    lambda e: (e.get("type") == "episodic" and 
              "authentication" in e.get("action", "").lower())
)

if similar_tasks:
    print("Found similar past implementations:")
    for task in similar_tasks:
        print(f"  - {task['action']}: {task['outcome']}")
```

### 4. Regular Maintenance

```python
# Run periodically
def maintain_memory():
    rotate_memory_file(max_size_mb=50)
    archive_old_memories(days_old=90)
    stats = generate_memory_stats()
    print(f"Memory maintenance complete. Stats: {stats}")
```

---

## References

- [ADR-004: JSONL Memory](./adr/004-jsonl-memory.md)
- [Architecture Overview](./ARCHITECTURE.md)
- [Agent Specifications](./AGENTS.md)
