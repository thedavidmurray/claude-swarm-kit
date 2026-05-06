# claude-swarm-kit

Multi-agent orchestration patterns for Claude Code. Thread taxonomy, swarm coordination, consensus, and rate limiting.

## What's Included

A collection of patterns and tools for coordinating multiple Claude Code agents. Each pattern solves a different coordination problem. Use them independently or combine them.

| Pattern | Directory | When to Use |
|---------|-----------|-------------|
| Thread Taxonomy (P/C/F/B/L/Z) | `thread-orchestration/` | Structured concurrent work with lifecycle management |
| Swarm Orchestration | `orchestrating-swarms/` | Self-organizing task queues, pipeline workflows, parallel specialists |
| Parallel Agent Dispatch | `dispatching-parallel-agents/` | Fan-out independent problems to concurrent agents |
| Consensus (F-Thread) | See [claude-f-thread](https://github.com/thedavidmurray/claude-f-thread) | Same prompt to N agents, synthesize for higher confidence |
| Harness Design | `n-agentic-harnesses/` | Design or evaluate the infrastructure layer your agents run on |
| Discord Integration | `discord-backroom/` | Safe bot patterns for multi-agent Discord workflows |
| Rate Limiter | `rate-limiter/` | Per-agent cooldown and close-detection for shared channels |

## When to Use Which Pattern

```
You have ONE task to execute well
  └── Single agent (no kit needed)

You have MULTIPLE independent tasks
  └── dispatching-parallel-agents/  (fan-out, collect results)

You have a COMPLEX task requiring sequential steps
  └── orchestrating-swarms/  (pipeline with dependencies)

You need HIGH CONFIDENCE on a single decision
  └── f-thread  (consensus across N agents)

You want ONGOING COORDINATION between persistent agents
  └── orchestrating-swarms/  (TeammateTool + shared task list)

You're building the AGENT INFRASTRUCTURE itself
  └── n-agentic-harnesses/  (design/evaluate the harness layer)

You want STRUCTURED CONCURRENCY with resource limits
  └── thread-orchestration/  (P/C/F/B/L/Z taxonomy)
```

## Patterns

### Thread Orchestration (`thread-orchestration/`)

Six thread types with defined lifecycles and resource limits:

| Thread | Purpose | Max Concurrent |
|--------|---------|----------------|
| **P** (Primary) | Main conversation | 1 |
| **C** (Code) | Implementation | 5 |
| **F** (Feedback) | Review/testing | 3 |
| **B** (Background) | Long-running | 10 |
| **L** (Learning) | Batch extraction | 5 |
| **Z** (Zero-shot) | Quick lookups | 10 |

Most useful pattern: C + F (builder + validator). One agent builds, another validates. Hard to mess up when the reviewer is structurally separate from the implementer.

### Swarm Orchestration (`orchestrating-swarms/`)

Six coordination patterns using Claude Code's native TeammateTool:

- **Parallel Specialists** -- Three reviewers examine the same artifact for different concerns
- **Pipeline** -- Sequential tasks with automatic dependency unblocking
- **Swarm** -- Workers compete to claim tasks from a shared pool
- **Research + Implement** -- Sync research subagent, then implement with findings
- **Plan Approval** -- Require leader approval before destructive actions
- **Multi-File Refactor** -- Coordinated changes with file-scoped workers

### Dispatching Parallel Agents (`dispatching-parallel-agents/`)

When you have N independent problems, dispatch N agents concurrently instead of solving them sequentially. The key discipline: each agent must have a truly independent scope. Shared files = conflicts.

### Harness Design (`n-agentic-harnesses/`)

Most agent systems break at the harness layer, not the model layer: unclear tool boundaries, missing approval policy, brittle state, sloppy context assembly, no evaluation loop. This pattern framework turns vague harness issues into concrete primitives and phases.

Covers: tool boundaries, permission policy, workflow state, context assembly, evaluation, observability.

### Discord Backroom (`discord-backroom/`)

Safe patterns for exposing agents through Discord bots: mention-only reply mode, listen vs. speak channel separation, token handling, rollout checklist.

### Rate Limiter (`rate-limiter/`)

Filesystem-based per-agent cooldown and close-detection for shared channels. Prevents agent spam after a conversation concludes naturally.

Features:
- Configurable cooldown per agent (default 5 minutes)
- Close-detection via tags (`[TYPE:CLOSE]`) and natural language patterns ("thanks", "got it", "all done")
- Post suppression window after close signal (default 10 minutes)
- Mention exceptions: always allow responses to direct @-mentions
- Zero dependencies beyond Python stdlib

## Philosophy

These patterns share common design principles:

1. **Filesystem as state** -- directory moves are atomic, no database needed
2. **Explicit boundaries** -- each agent has a defined scope and communication contract
3. **Graceful degradation** -- crashed agents don't cascade into broader failures
4. **Observability by default** -- every state transition is logged
5. **Lean by default** -- start single-agent, add coordination only when justified

## Quick Start

### Parallel Agents (Simplest)

```javascript
// 3 independent problems, 3 concurrent agents
Task({ subagent_type: "general-purpose", run_in_background: true,
  prompt: "Fix tests in tests/test_auth.py. Return root cause + changes." })

Task({ subagent_type: "general-purpose", run_in_background: true,
  prompt: "Fix tests in tests/test_db.py. Return root cause + changes." })

Task({ subagent_type: "general-purpose", run_in_background: true,
  prompt: "Fix tests in tests/test_api.py. Return root cause + changes." })

// Wait for all, then integrate
```

### Swarm with Shared Task Queue

```javascript
// Create tasks
TaskCreate({ subject: "Refactor module A", description: "..." })
TaskCreate({ subject: "Refactor module B", description: "..." })
TaskCreate({ subject: "Refactor module C", description: "..." })

// Spawn workers -- they self-assign
Teammate({ operation: "spawnTeam", team_name: "refactors" })
Task({ team_name: "refactors", name: "worker-a",
  prompt: "Claim and complete unclaimed refactor tasks.", run_in_background: true })
Task({ team_name: "refactors", name: "worker-b",
  prompt: "Claim and complete unclaimed refactor tasks.", run_in_background: true })
```

### Rate Limiter

```python
from rate_limiter.rate_limiter import AgentRateLimiter

limiter = AgentRateLimiter(channel_id="my-discord-channel", cooldown_seconds=300)

can, reason = limiter.can_post("agent-a", is_mention=False)
if can:
    # send message
    limiter.record_post("agent-a", message_content)
```

## License

MIT -- see [LICENSE](LICENSE).
