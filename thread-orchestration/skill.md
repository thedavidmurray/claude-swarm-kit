---
name: thread-orchestration
description: "Multi-agent thread orchestration using the P/C/F/B/L/Z taxonomy pattern for scalable AI workflows. Manage Primary threads, Code subagents, Feedback reviewers, Background workers, Learning extractors, and Zero-shot callers. Features complete lifecycle management, resource limits, and structured communication patterns for coordinating 2-50+ agents in complex workflows without context overflow or cascading failures."
version: 1.0.0
license: MIT
metadata:
  tags: [orchestration, multi-agent, threads, taxonomy, pcfblz]
  related_patterns: [f-thread, parallel-specialists, swarm]
---

# Thread-Based Multi-Agent Orchestration (P/C/F/B/L/Z Taxonomy)

## Overview

Structured concurrent agent work using six thread types. Each thread has a defined lifecycle, resource limits, and communication patterns.

**Taxonomy:**

| Thread | Purpose | Lifecycle | Max Concurrent |
|--------|---------|-----------|----------------|
| **P** (Primary) | Main user conversation | Session-bound | 1 |
| **C** (Code) | Implementation work | Task-bound | 5 |
| **F** (Feedback) | Code review, testing | Task-bound | 3 |
| **B** (Background) | Long-running tasks | Persistent | 10 |
| **L** (Learning) | Knowledge extraction | Batch-bound | 5 |
| **Z** (Zero-shot) | Quick lookups/calcs | Immediate | 10 |

## When to Use Each Type

- **C + F threads**: Builder/validator pattern for code tasks
- **B threads**: Swarm coordination for independent subtasks
- **L threads**: Content processing pipelines (batch extraction, summarization)
- **Z threads**: Quick calculations or lookups without polluting main context

## Core API

### Spawn a Thread

```python
from thread_coordinator import ThreadCoordinator, ThreadType

coord = ThreadCoordinator()

# C-thread for implementation
builder = coord.spawn(
    thread_type=ThreadType.CODE,
    goal="Implement User authentication",
    context="TASK: Create login endpoint...",
    toolsets=["terminal", "file"]
)

# F-thread for review (linked to builder)
validator = coord.spawn(
    thread_type=ThreadType.FEEDBACK,
    goal="Review User authentication implementation",
    context="Review builder output for spec compliance...",
    toolsets=["file"],
    parent_thread=builder.id
)
```

### Builder/Validator Pattern (C/F)

The most common pattern: one C-thread builds, one F-thread validates.

```python
from thread_coordinator import spawn_builder_validator

builder_id, validator_id = spawn_builder_validator(
    build_goal="Create User model",
    build_context="IMPLEMENT: User class with email, password...",
    review_context="VERIFY: All spec items implemented...",
    toolsets=["terminal", "file"]
)

# Monitor progress
builder = coord.get(builder_id)
validator = coord.get(validator_id)
```

### Status Dashboard

```python
dashboard = coord.get_status_dashboard()
print(f"Active threads: {dashboard['summary']['active_threads']}")

for type_code, stats in dashboard['by_type'].items():
    print(f"{type_code}: {stats['active']}/{stats['max']} threads")
```

## Thread Communication

Threads communicate via shared filesystem in `.agent-threads/`:

```
.agent-threads/
  active/      -- running thread state files
  completed/   -- finished thread state
  logs/        -- execution logs
```

## Resource Limits

| Type | Max Cost | Max Time |
|------|----------|----------|
| C | $5.00 | 30 min |
| F | $2.00 | 15 min |
| B | $10.00 | 120 min |
| L | $5.00 | 60 min |
| Z | $0.50 | 5 min |

These limits are defaults. Override per-spawn based on task complexity.

## CLI Usage

```bash
python thread_coordinator.py dashboard   # Show active threads
python thread_coordinator.py list        # List all threads
python thread_coordinator.py spawn Z "Calculate something quickly"
```

## Design Principles

1. **One thread per concern** -- don't multiplex unrelated work into one thread
2. **Z-threads for isolation** -- quick lookups that would bloat the primary context
3. **F-threads are mandatory for high-stakes C-threads** -- builder without validator is risky
4. **B-threads for async work** -- anything that should survive a session restart
5. **Respect resource limits** -- kill runaway threads, don't let them cascade

## Pattern Library

### Parallel Code Review

```
C-thread: write implementation
  |
  +---> F-thread: security review
  +---> F-thread: performance review
  +---> F-thread: test coverage review
          |
          all complete -> P-thread: synthesize findings
```

### Content Pipeline

```
L-thread: fetch + extract source 1
L-thread: fetch + extract source 2
L-thread: fetch + extract source 3
  |
  all complete -> B-thread: aggregate + store
```

### Research + Implement

```
Z-thread: quick feasibility check
  |
  B-thread: deep research (async)
    |
    complete -> C-thread: implement with research context
      |
      F-thread: verify against research findings
```
