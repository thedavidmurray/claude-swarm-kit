---
name: orchestrating-swarms
description: Orchestrate multi-agent swarms using Claude Code's TeammateTool and Task system. Applies when coordinating multiple agents, running parallel reviews, creating pipeline workflows with dependencies, building self-organizing task queues, or any task benefiting from divide-and-conquer patterns.
metadata:
  tags:
  - multi-agent
  - swarms
  - orchestration
  - parallel
  - teammatetool
  tier: general
  domain: workflow
when_to_apply: When orchestrating multi-agent swarms using Claude Code's TeammateTool and Task system for parallel workflows
license: MIT
---

# Claude Code Swarm Orchestration

Master multi-agent orchestration using Claude Code's TeammateTool and Task system.

## Primitives

| Primitive | What It Is |
|-----------|-----------|
| **Agent** | A Claude instance that can use tools. You are an agent. Subagents are agents you spawn. |
| **Team** | A named group of agents. One leader, multiple teammates. Config at `~/.claude/teams/{name}/config.json` |
| **Teammate** | An agent in a team. Has name, color, inbox. Spawned via Task with `team_name` + `name`. |
| **Leader** | The agent that created the team. Receives messages, approves plans/shutdowns. |
| **Task** | Work item with subject, description, status, owner, and dependencies. |
| **Inbox** | JSON file for inter-agent messages. At `~/.claude/teams/{name}/inboxes/{agent}.json` |

## Two Ways to Spawn Agents

### Method 1: Task (Subagents) -- Short-lived, focused work

```javascript
Task({
  subagent_type: "Explore",
  description: "Find auth files",
  prompt: "Find all authentication-related files",
  model: "haiku"
})
```

Runs synchronously (or async with `run_in_background: true`), returns result directly. No team needed.

### Method 2: Task + team_name + name (Teammates) -- Persistent collaboration

```javascript
Teammate({ operation: "spawnTeam", team_name: "my-project" })
Task({
  team_name: "my-project",
  name: "security-reviewer",
  subagent_type: "general-purpose",
  prompt: "Review auth code for vulnerabilities. Send findings to team-lead via Teammate write.",
  run_in_background: true
})
```

Joins team, communicates via inbox, can claim shared tasks, persists until shutdown.

| Aspect | Task (subagent) | Task + team (teammate) |
|--------|-----------------|----------------------|
| Lifespan | Until task complete | Until shutdown |
| Communication | Return value | Inbox messages |
| Task access | None | Shared task list |
| Coordination | One-off | Ongoing |

## Core Operations

### Team Lifecycle

```javascript
Teammate({ operation: "spawnTeam", team_name: "review" })              // Create
Teammate({ operation: "write", target_agent_id: "worker-a", value: "Focus on auth" }) // Message
Teammate({ operation: "broadcast", name: "team-lead", value: "Status check" })         // Broadcast
Teammate({ operation: "requestShutdown", target_agent_id: "worker-a" })                // Shutdown
Teammate({ operation: "cleanup" })                                                      // Remove team
```

### Task Pipeline

```javascript
TaskCreate({ subject: "Research", description: "Research best practices" })   // #1
TaskCreate({ subject: "Implement", description: "Build the feature" })        // #2
TaskUpdate({ taskId: "2", addBlockedBy: ["1"] })                              // #2 waits for #1
TaskUpdate({ taskId: "1", owner: "researcher", status: "in_progress" })       // Claim + start
TaskUpdate({ taskId: "1", status: "completed" })                              // Complete (auto-unblocks #2)
```

## Common Patterns

| Pattern | Use Case | Key Idea |
|---------|----------|----------|
| **Parallel Specialists** | Multi-perspective review | Spawn security, perf, simplicity reviewers in parallel |
| **Pipeline** | Sequential workflow | Chain tasks with dependencies, auto-unblock |
| **Swarm** | Many independent tasks | Workers race to claim from a task pool |
| **Research + Implement** | Informed development | Sync research subagent, then implement with findings |
| **Plan Approval** | Careful changes | Require leader approval before implementation |
| **Multi-File Refactor** | Coordinated changes | File-scoped workers with dependency on spec updates |

## Pattern Implementations

### Parallel Specialists

Three agents review the same artifact simultaneously for different concerns:

```javascript
// Spawn team
Teammate({ operation: "spawnTeam", team_name: "code-review" })

// Spawn parallel reviewers
Task({ team_name: "code-review", name: "security-agent",
  prompt: "Review src/auth.py for security vulnerabilities. Report to team-lead.",
  run_in_background: true })

Task({ team_name: "code-review", name: "perf-agent",
  prompt: "Review src/auth.py for performance issues. Report to team-lead.",
  run_in_background: true })

Task({ team_name: "code-review", name: "simplicity-agent",
  prompt: "Review src/auth.py for readability issues. Report to team-lead.",
  run_in_background: true })

// Leader waits for all 3, synthesizes
```

### Swarm (Self-Organizing Task Queue)

Multiple workers compete to claim tasks from a shared pool:

```javascript
// Create shared tasks
TaskCreate({ subject: "Fix module A", description: "..." })
TaskCreate({ subject: "Fix module B", description: "..." })
TaskCreate({ subject: "Fix module C", description: "..." })

// Spawn workers -- they self-assign
Task({ team_name: "fixers", name: "worker-a",
  prompt: "Claim any unclaimed task from the task list and fix it.", run_in_background: true })
Task({ team_name: "fixers", name: "worker-b",
  prompt: "Claim any unclaimed task from the task list and fix it.", run_in_background: true })
```

### Pipeline (Sequential with Auto-Unblock)

```javascript
// Research must finish before implementation
TaskCreate({ subject: "Research: auth patterns", description: "..." })  // #1
TaskCreate({ subject: "Implement: auth module", description: "..." })   // #2
TaskUpdate({ taskId: "2", addBlockedBy: ["1"] })                        // #2 blocked by #1

// When #1 completes, #2 auto-unblocks
TaskUpdate({ taskId: "1", status: "completed" })
// #2 is now available for any worker
```

## Error Handling

| Error | Solution |
|-------|----------|
| "Cannot cleanup with active members" | `requestShutdown` all teammates first, wait for approval |
| "Already leading a team" | `cleanup` first, or use different team name |
| "Agent not found" | Check config.json for actual registered names |

**Always shutdown gracefully:** requestShutdown -> wait for approval -> cleanup.

Crashed teammates auto-timeout after 5 minutes. Their tasks can be reclaimed.

## Best Practices

1. **Always cleanup** -- don't leave orphaned teams consuming resources
2. **Meaningful names** -- `security-reviewer` not `worker-1`
3. **Clear prompts** -- tell workers exactly what to do and how to report back
4. **Use dependencies** -- let TaskUpdate handle unblocking, not manual polling
5. **Prefer write over broadcast** -- broadcast sends N messages for N teammates
6. **Match agent type to task**:
   - `Explore` for reading/searching files
   - `Plan` for design and analysis work
   - `general-purpose` for implementation

## Quick Reference

```javascript
// Subagent (no team, one-off)
Task({ subagent_type: "Explore", description: "Find files", prompt: "..." })

// Teammate (with team, persistent)
Teammate({ operation: "spawnTeam", team_name: "my-team" })
Task({ team_name: "my-team", name: "worker-a", subagent_type: "general-purpose",
  prompt: "...", run_in_background: true })

// Message a teammate
Teammate({ operation: "write", target_agent_id: "worker-a", value: "..." })

// Task pipeline
TaskCreate({ subject: "Step 1", description: "..." })
TaskCreate({ subject: "Step 2", description: "..." })
TaskUpdate({ taskId: "2", addBlockedBy: ["1"] })

// Shutdown sequence
Teammate({ operation: "requestShutdown", target_agent_id: "worker-a" })
// Wait for approval from worker-a
Teammate({ operation: "cleanup" })
```
