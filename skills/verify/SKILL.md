---
name: verify
description: Prove a change works in any repo by running the cheapest real verification check (tests, typecheck, build, CLI repro, or visual frame check) and reporting concrete evidence. Use before claiming a task is done, for "verify this", "prove it works", or before opening a PR.
---

# Verify

"Done" means there is proof. Never report "should work" when you can run a real check.

## 1. Locate the repo's real checks

Check in order:
1. A project-specific `verify*` skill under `.claude/skills/`, `.agents/skills/`, or `skills/`.
2. Documented verification commands in `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`, `package.json`, `pyproject.toml`, or `Makefile`.
3. If none exist, run the most direct check matching the change type below.

## 2. Match proof to the change

| Change type | Minimum proof |
|---|---|
| Bug fix / logic | Run a test or repro that fails before the fix and passes after. |
| Types / refactor | Run typecheck + existing test suite before and after. |
| CLI / script | Run the command on real or fixture input; inspect exit code and output. |
| API / backend | Hit the real handler/endpoint with test input; check status and response body. |
| Build / packaging | Run the full build or installer locally (in a temp dir if it touches `$HOME`). |
| Visual / media pipeline | Render output and inspect resulting frames/images directly. |

## 3. Report evidence concisely

Output one compact block:
- **Checked:** what was verified
- **Command:** exact command run
- **Result:** exit code + key output lines (pass/fail counts, generated artifacts)
- **Not covered:** anything skipped because of missing env, credentials, or paid APIs (state plainly; never hide skipped checks)

## Rules

- Never lower the bar to get green: no skipped/deleted tests, stripped assertions, or blanket `@ts-ignore` / `eslint-disable`.
- Never deploy to production or spend paid API credits just to verify a local edit.
- Clean up temporary test files before finishing.
