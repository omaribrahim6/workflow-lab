---
name: audit-my-ai
description: Privately audit the user's local AI coding and chat history (Claude Code, Claude.ai export, Codex, Gemini/Antigravity, Cursor, T3 Code) plus their subscriptions and token limits, then generate personalized CONTEXT.md and STACK.md files so future workflow recommendations fit how they actually work. Use when the user asks to "audit my AI usage", "bootstrap my workflow lab", "analyze my prompts", or "set up CONTEXT.md and STACK.md".
---

# Audit My AI

Before copying anyone else's AI setup, measure how you actually work and what token budget you actually have.

## 1. Run the local, read-only usage scanner

Find `scripts/audit_usage.py` next to this `SKILL.md` (or `tools/audit_usage.py`) and run it:

```bash
python3 <skill-dir>/scripts/audit_usage.py
```

If the user exported a Claude.ai or ChatGPT archive (`conversations.json` or a folder of exports), pass it with `--export`:

```bash
python3 <skill-dir>/scripts/audit_usage.py --export /path/to/conversations.json
```

Useful flags:
- `--out <path>` - write the Markdown summary report to a file (default prints to stdout).
- `--json` - output machine-readable JSON stats.
- `--days <n>` - restrict time-window stats to the last N days (default: all history).

The script runs **100% locally**, only computes aggregate counts, active hours, prompt lengths, installed skills/harnesses, and top project directories, and **never dumps raw secrets or full private transcripts**.

## 2. Ask the user only what the scan cannot know

After reviewing the scan output, ask 3-5 short, direct questions in one message (skip anything already clear from the scan):

1. **Subscriptions & budget:** Which AI plans or APIs are you paying for right now (e.g., Claude Pro $20, ChatGPT Plus, Cursor, Gemini, OpenRouter free/capped), and are there hard monthly caps?
2. **Primary goals & projects:** What are you mainly building over the next 1-3 months?
3. **Biggest annoyances:** What do your agents mess up or repeat most often?
4. **Hardware / OS:** Any secondary machine, homelab, or mobile workflow to account for?

## 3. Generate `CONTEXT.md` and `STACK.md`

Using the real scan numbers + the user's answers:

1. Write `CONTEXT.md` (from `templates/CONTEXT.template.md` if present):
   - Role, active projects, goals.
   - Measured harness split, prompt counts, median prompt length, active hours.
   - Top 3-5 real bottlenecks to target first.
2. Write `STACK.md` (from `templates/STACK.template.md` if present):
   - Machines & OS.
   - Exact subscriptions, token limits, and a practical **model-routing table** tailored to their budget (lead model for planning/architecture, co-lead if any, cheap/free model for verifications, sweeps, and high-volume tasks).
   - Currently detected skills, hooks, and MCP servers so future video/tool audits catch overlap immediately.
3. Propose **3 concrete starter experiments** directly addressing the top bottlenecks discovered (never generic advice), and log them in `EXPERIMENTS.md` if in a Workflow Lab repo.

## Privacy Rules

- Never commit `CONTEXT.md`, `STACK.md`, or chat export files to a public repository. Verify `.gitignore` excludes them before committing anything.
- Never print API keys, tokens, or raw sensitive prompt text found in local files.
