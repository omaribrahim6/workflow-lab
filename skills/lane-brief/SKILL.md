---
name: lane-brief
description: Write a self-contained hand-off contract for a delegated subagent or parallel worker lane so lanes do not collide on files and every lane returns verifiable proof. Use before spawning subagents, fanning out work, or delegating tasks across models.
---

# Lane Brief

Every delegated agent should receive a self-contained brief with explicit file ownership, an acceptance test, and clear limits so it needs zero hidden chat context.

## Before splitting work

1. **Split on clean file seams:** Two parallel write lanes must never edit the same file. If they touch shared state, serialize them or make one lane read-only.
2. **Use isolated checkouts for parallel writers:** Use worktrees or separate branches when multiple agents edit code simultaneously.
3. **Classify blast radius:**
   - **Green:** docs, isolated tests, brand-new standalone files. Any capable model; no extra review needed.
   - **Yellow:** shared modules, public APIs, data schemas. Lead model reviews the diff.
   - **Red:** auth, billing, migrations, deploy configs, secrets, irreversible operations. Strongest model only + explicit human approval before merge/deploy.
4. **Match model tier to task (check `STACK.md` if present):**
   - Use your strongest model for planning, architecture, and red-tier changes.
   - Offload high-volume sweeps, verification runs, and routine checks to your fast/cheap model tier to protect rate limits.

## Brief template (fill every line)

```text
Goal: <one sentence describing the outcome, not step-by-step micromanagement>
Repo / branch: <path>, base <branch>, isolated worktree yes/no
You own: <exact files or directories this lane may edit>
Do not touch: <files owned by other lanes or the user>
Context: <3-5 concrete facts not obvious from the repo>
Done when: <exact acceptance test command and expected result>
Proof to return: <command output lines, diff stat, or artifact paths>
Tier: green | yellow | red
Limits: no deploys, no pushes to main, no paid API calls, never weaken checks to pass
Report: 5 lines max (what changed, proof, what remains, any uncertainty)
```

## After lanes return

- Re-run or independently verify each lane's acceptance command before trusting "done".
- Merge lanes one at a time, re-running tests after each merge.
- Surface any uncertainty flagged by a lane directly to the user.
