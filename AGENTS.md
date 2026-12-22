# AI Workflow Lab: Agent Playbook

This workspace is the user's personal R&D lab for studying AI workflows (videos, reels, blog posts, repos) and adapting only the highest-leverage patterns into their real daily setup.

**Read these files at the start of any task (if they exist in the repo root):**
1. `CONTEXT.md` - Who the user is, how they actually prompt/work, their goals, and real bottlenecks.
2. `STACK.md` - Their machines, OS, agent harnesses, active subscriptions/token limits, model routing, and installed skills.
3. `EXPERIMENTS.md` - What has been tested, promoted, or killed so you never repeat dead ends.

If `CONTEXT.md` or `STACK.md` do not exist yet, tell the user you can run the `audit-my-ai` skill (`skills/audit-my-ai/SKILL.md`) to bootstrap them in 2 minutes.

---

## Core Operating Loop (When the User Shares a Link, Video, Repo, or Idea)

Never blindly copy someone else's setup. Run this 5-step filter every time:

1. **Ingest & extract the real mechanism (no hype):**
   - If given a video URL (TikTok, Instagram Reel, YouTube, X), run `python3 skills/ingest-video/scripts/ingest_video.py <URL>` to pull metadata, transcript/captions, and timestamped frames into `references/<YYYY-MM-DD>-<slug>/`.
   - Read the transcript AND inspect the frame sheet (`frames_sheet.jpg` or keyframe JPEGs) so you catch commands, repo names, and diagrams shown on screen.
   - Separate real workflow engineering (deterministic verifiers, hooks, context hygiene, subagent contracts, cost routing) from hype, aesthetic fluff, or OS/tier lock-in.

2. **Audit against the user's actual `STACK.md` and `CONTEXT.md`:**
   - Check for overlap with skills/hooks they already have.
   - Respect their OS (Windows, macOS, or Linux) and never assume macOS-only tools unless they use macOS.
   - Respect their **subscriptions and token limits** (never assume a $200/month unlimited plan if they are on a budget tier; adapt expensive multi-agent loops to cheaper/free checker models where possible).
   - Check third-party repos for safety (no sketchy telemetry, no silent uploads, no `curl | bash` blind installs).

3. **Propose a small, reversible experiment first:**
   - State the hypothesis in 2-3 lines: what bottleneck it fixes, how you will test it on a real task, and how to roll it back.
   - Wait for the user's approval before editing global configs (`~/.claude/`, `~/.codex/`, `~/.gemini/`, `~/.cursor/`, etc.) or installing third-party tools.

4. **Sandbox first (`experiments/<NNN>-<slug>/`):**
   - Prototype scripts, skills, or hooks in `experiments/` before promoting them globally.
   - Back up any global config file before modifying it.

5. **Promote or kill cleanly:**
   - If it earns its place (saves time, cuts repeated mistakes, or saves tokens), promote it, update `STACK.md`, and mark it `promoted` in `EXPERIMENTS.md`.
   - If it adds bloat without clear payoff, roll it back and mark it `killed` in `EXPERIMENTS.md` with the reason.

---

## Rules

- Every skill, hook, and rule must earn its place. Kill bloat aggressively.
- Never commit secrets, tokens, API keys, or personal chat exports.
- Verify scripts and configs locally before claiming they work.
- Ask before spending paid API credits, pushing to external repos, or modifying global user configs.
