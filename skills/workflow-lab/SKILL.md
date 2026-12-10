---
name: workflow-lab
description: Run the 5-step AI Workflow Lab R&D loop (Extract mechanism -> Audit against CONTEXT.md & STACK.md -> Propose small experiment -> Sandbox -> Promote or Kill) for any blog post, GitHub repo, skill, hook, or workflow idea. Use when evaluating a new AI tool, skill, MCP server, or prompt technique for the user's setup.
---

# Workflow Lab

Treat your AI setup like an engineering system, not a pile of hype bookmarks. Every skill, hook, and rule has to earn its place.

## Mandatory Context Check

Before evaluating any new tool or workflow idea, read (if present in the workspace):
1. `CONTEXT.md` (how the user works, real bottlenecks)
2. `STACK.md` (OS, harnesses, subscriptions/token limits, existing skills/hooks)
3. `EXPERIMENTS.md` (what has already been tried, promoted, or killed)

## The 5-Step Filter

### 1. Extract the real mechanism
Strip marketing and buzzwords down to the concrete mechanism:
- Is it a **deterministic check** (linter, pre-commit hook, test runner)?
- A **context/memory structure** (rules file, progressive-disclosure skill, repo index)?
- A **delegation/routing pattern** (cheap checker model, parallel lane isolation)?
- Or just **surface hype** (rebranded prompting, macOS-only wrapper, or $200/mo brute-force loop)?

### 2. Audit against stack, OS, and token budget
- **Overlap:** Does the user already have a skill or hook that does this? Duplicate skills fight over triggers and waste context.
- **Platform:** Does it work cleanly on their OS (Windows/PowerShell, macOS, Linux) and their harnesses (T3 Code, Claude Code, Codex, Gemini, Cursor, OpenCode)?
- **Token budget:** Estimate token cost. If a technique spawns 10 expensive agents, propose a budget-friendly version (lead model plans, cheap/free model runs checks/swarms).
- **Security:** Inspect scripts before running. Never recommend unreviewed `curl | bash` scripts or tools that silently upload user code/history.

### 3. Propose a small, reversible experiment
Present a crisp 3-line proposal and wait for approval:
- **Bottleneck fixed:** Which real issue from `CONTEXT.md` this addresses.
- **Test:** One concrete repo or task to test it on.
- **Rollback:** Exact files/configs to remove if it fails.

### 4. Sandbox first
Put prototypes under `experiments/<NNN>-<slug>/` with a short `README.md`. Back up any global config file before editing.

### 5. Promote or kill cleanly
- **Promote:** If it measurably saves time, prevents repeated mistakes, or lowers token burn, move it into the user's active setup, update `STACK.md`, and mark it `promoted` in `EXPERIMENTS.md`.
- **Kill:** If it adds noise or friction without clear payoff, remove it cleanly and mark it `killed` in `EXPERIMENTS.md` with one line explaining why so you never re-test it later.

## Escalation Ladder for Repeated Mistakes

When the user has to correct the same agent mistake twice, do not just add another prose line to `CLAUDE.md`/`AGENTS.md`. Propose the strongest enforcer that fits:
1. Architecture / directory boundary
2. Types / schema validation
3. Hook / lint / pre-commit check whose error message states the fix
4. Automated regression test
5. Prose rule (only for genuine judgment calls)
