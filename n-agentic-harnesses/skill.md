---
name: n-agentic-harnesses
description: Design, evaluate, and improve agentic harnesses for developer tools, assistants, workflow runtimes, copilots, and AI-powered products. Use when work involves tool-use architecture, permissions, approval gates, workflow state, durability, context and memory systems, evaluation strategy, observability, or phased implementation plans for an AI system. Trigger when symptoms imply harness gaps too -- stale context, surprising tool calls, sessions that die on crash, missing approval controls, or costs spiraling without clear visibility.
author: Jonathan Edwards
version: 1.0.0
license: MIT
---

# N Agentic Harnesses

## Problem

Most AI products do not break because the model is too weak. They break at the harness layer: unclear tool boundaries, missing approval policy, brittle state, sloppy context assembly, no evaluation loop, and weak operator visibility. This skill turns those vague issues into concrete primitives, boundaries, phases, and checks.

## Trigger Conditions

- You are designing or rebuilding an agent, assistant, copilot, or AI workflow
- The request mentions harness architecture, tool-use architecture, tool registries, permission layers, approval gates, workflow state, session persistence, retries, resumability, memory, evals, observability, or multi-agent design
- You want to evaluate an existing harness for risks, missing primitives, UX gaps, or operational weakness
- The symptoms point to harness problems even if the word "harness" never appears:
  - tools fire without clear permission
  - sessions fail on crash or long waits
  - context gets stale or bloated
  - operators cannot see what happened or why
  - costs, retries, or handoffs are drifting out of control

## Default Posture

- Bias toward lean, solo-maintainable architecture
- Start with a single-agent design unless clear constraints justify more
- Require an evaluation plan even for greenfield builds
- Prefer explicit system boundaries, permission policy, and workflow state over prompt cleverness
- Translate ideas into implementation phases, success criteria, and failure tests

## Step 0: Gather Context

Before routing, confirm you have enough to work with.

For **design** work:
- What product or system the harness serves
- What actions the agent will take
- Who the users are
- Any known constraints (solo maintenance, existing stack, timeline)

For **evaluation** work:
- Read the codebase, agent config, skills, hooks, or architecture docs
- If evidence is missing, ask for the narrowest missing input and keep moving
- Do not evaluate from vibes alone

## Step 1: Classify The Request

Choose one mode before going deeper.

### `design`
Use when creating a new harness, planning a major rebuild, or asking for architecture, MVP shape, or implementation sequencing.

Key questions:
- What shape is this system? (code agent, chat assistant, workflow orchestrator, internal copilot, embedded feature, hybrid)
- What tools does it need access to?
- Who approves actions and when?
- How does it recover from failure?

### `evaluation`
Use when you already have a harness and want gaps, risks, missing primitives, UX upgrades, or architectural cleanup.

Key questions:
- What's breaking or surprising operators?
- What primitives are missing or weak?
- What's the upgrade priority?

### `design + evaluation`
Use when you want a target architecture AND a way to verify it against an existing system.

## Step 2: Classify The Product Shape

| Shape | Description |
|-------|-------------|
| Code agent | Writes, tests, and ships code autonomously |
| Chat assistant | Conversational, retrieval-augmented, bounded tool use |
| Workflow orchestrator | Manages multi-step task graphs, state machines |
| Internal copilot | Assists human operators, requires approval gates |
| Embedded AI feature | AI component inside a larger product |
| Hybrid | Combines multiple of the above |

If ambiguous, pick the closest shape and state the assumption.

## Step 3: Core Harness Primitives

Every harness needs a position on each of these:

### Tool Boundaries
- What tools exist and what they can do
- Which tools are read-only vs. write/destructive
- How tools are called and what validation happens

### Permission Policy
- Who can invoke which tools (human vs. agent vs. automated)
- Approval gates for destructive or expensive actions
- Audit trail for all tool calls

### Workflow State
- Where state lives (in-memory, filesystem, database)
- How state survives restarts and crashes
- Idempotency for retried operations

### Context Assembly
- What goes into each agent invocation
- How context stays fresh and avoids bloat
- Memory retrieval strategy

### Evaluation
- What defines correct behavior
- How regressions are detected
- Replay tests for known failure modes

### Observability
- What operators can see in real time
- Cost and latency tracking
- Alerting thresholds

## Output Contract

### For `design`
- Recommended harness shape
- Core primitives and subsystem boundaries
- MVP boundary
- Phased implementation plan
- Verification and acceptance criteria

### For `evaluation`
- Findings ordered by severity or leverage
- Missing or weak primitives
- User experience and operational gaps
- Prioritized upgrade path
- Tests or checks that confirm the fixes

### For `design + evaluation`
- Target architecture
- Comparison against current or likely failure modes
- Implementation phases
- Acceptance criteria
- Evaluation plan covering regressions, safety, and UX

## Final Check Before Responding

- Is the design lean enough for a solo developer unless the request clearly demanded more?
- Did you avoid recommending multi-agent coordination by default?
- Did you include evaluation, not just construction?
- Did you give an operational path forward instead of abstract theory?
