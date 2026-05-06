---
name: dispatching-parallel-agents
description: >
  Use when facing 2+ independent tasks that can be worked on without shared state
  or sequential dependencies. Dispatch one agent per independent problem domain
  for concurrent resolution.
version: 1.0
license: MIT
metadata:
  tags: [parallel, agents, subagents, concurrency, superpowers]
  tier: general
  domain: workflow
when_to_apply: When facing 2 or more independent tasks that can be investigated without shared state or sequential dependencies
---

# Dispatching Parallel Agents

## Overview

When you have multiple unrelated failures (different test files, different subsystems, different bugs), investigating them sequentially wastes time. Each investigation is independent and can happen in parallel.

**Core principle:** Dispatch one agent per independent problem domain. Let them work concurrently.

## When to Use

**Use when:**
- 3+ test files failing with different root causes
- Multiple subsystems broken independently
- Each problem can be understood without context from others
- No shared state between investigations

**Don't use when:**
- Failures are related (fix one might fix others)
- Need to understand full system state first
- Agents would interfere with each other (editing same files)

## The Pattern

### 1. Identify Independent Domains

Group problems by what's broken. Each domain must be independently fixable — solving one must not affect or depend on solving another.

### 2. Create Focused Agent Tasks

Each agent gets:
- **Specific scope:** One test file, one subsystem, one bug
- **Clear goal:** Make these tests pass / fix this bug / analyze this component
- **Constraints:** Don't change other code / only read, don't write / etc.
- **Expected output:** Summary of what you found and fixed

### 3. Dispatch in Parallel

```javascript
// All agents run concurrently
Task({ subagent_type: "general-purpose", run_in_background: true,
  description: "Fix auth module tests",
  prompt: "Investigate and fix failing tests in tests/test_auth.py. Root cause and summary required." })

Task({ subagent_type: "general-purpose", run_in_background: true,
  description: "Fix database module tests",
  prompt: "Investigate and fix failing tests in tests/test_db.py. Root cause and summary required." })

Task({ subagent_type: "general-purpose", run_in_background: true,
  description: "Fix API module tests",
  prompt: "Investigate and fix failing tests in tests/test_api.py. Root cause and summary required." })
```

### 4. Review and Integrate

When agents return:
- Read each summary
- Verify fixes don't conflict
- Run full test suite
- Integrate all changes

## Agent Prompt Structure

Good agent prompts are:

1. **Focused** -- One clear problem domain
2. **Self-contained** -- All context needed to understand the problem
3. **Specific about output** -- What should the agent return?

### Template

```
Investigate [specific problem in specific location].

Context: [paste relevant error messages, test output, etc.]

Scope: Only modify [specific files/directories]. Do not touch [out-of-scope areas].

Required output: Summary of (1) root cause, (2) changes made, (3) verification that the fix works.
```

## Common Mistakes

**Too broad:** "Fix all the tests" -- agent gets lost. Be specific about which tests.

**No context:** "Fix the race condition" -- paste error messages and test names.

**No constraints:** Agent might refactor everything. Add explicit boundaries.

**Vague output:** "Fix it" -- specify "Return summary of root cause and changes."

**Shared files:** If both agents might edit the same file, they will conflict. Separate domains.

## Verification

After agents return:

1. Read each summary
2. Check for conflicting changes (same file edited by multiple agents)
3. Run full test suite (agents can introduce regressions)
4. Spot check -- agents can make systematic errors

## When NOT to Use

- **Related failures:** Fixing one might fix others -- investigate together first
- **Need full context:** Understanding requires seeing the entire system
- **Exploratory debugging:** You don't know what's broken yet
- **Shared state:** Agents would interfere (editing same files)

## Scaling Notes

For very large fan-outs (10+ parallel agents):
- Consider a swarm with a shared task queue instead (see `orchestrating-swarms/`)
- Monitor for resource contention (tmux sessions, file locks)
- Batch results before integration to avoid merge conflicts

## Related Patterns

- **F-Thread** (`../f-thread/`) -- same prompt to N agents for consensus, not decomposition
- **Swarm** (`../orchestrating-swarms/`) -- workers claim from shared task pool
- **Pipeline** -- agents work sequentially with dependencies
