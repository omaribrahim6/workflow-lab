# Global Agent Operating Manual (Starter)

Copy or sync this to `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md`, or your preferred harness rules file.

## Communication
- Keep replies short, direct, and concrete.
- When asked to brainstorm or discuss, talk through options before editing files.

## Engineering & Verification
- Turn every task into a real check (failing test, repro script, build command, or visual check), then loop until it passes. Report the proof, not "should work".
- Write the minimum code that solves the problem. No speculative abstractions or unasked refactors.
- Never weaken checks to get green (no skipped tests, stripped assertions, or blanket lint disables).
- Look up facts in the codebase, git history, or official docs before guessing or asking.

## Git & Safety
- Make small, clear commits.
- Never commit secrets, API keys, `.env` files, or private keys.
- Never run destructive git commands (`push --force`, `reset --hard`, `clean -f`, `branch -D`, `--no-verify`) without explicit approval.

## Autonomy Limits
- Go ahead without asking: local edits, tests, read-only checks, local commits/branches.
- Ask first: production deploys, merging PRs, spending paid API credits, posting/publishing externally, or modifying global system configs.
