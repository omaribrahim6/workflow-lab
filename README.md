# AI Workflow Lab

Stop saving AI TikToks, Reels, and YouTube videos "for later" and never setting them up.

Drop any video link into your coding agent. It pulls the video, keyframes, and transcript, filters out the hype, checks what actually fits your habits and token budget, tests it in a sandbox, and installs what earns its place.

Works with **T3 Code**, **Claude Code**, **Codex**, **Gemini / Antigravity**, **Cursor**, **OpenCode**, and any agent that supports `SKILL.md` or `AGENTS.md`. Runs on **macOS, Linux, and Windows**.

---

## Two Ways to Use It

### Option 1: Drop the skills straight into your existing setup (fastest)

If you use the Agent Skills CLI (`npx skills`), install all 5 skills into Claude Code, Codex, Cursor, Gemini, OpenCode, or T3 Code with one command:

```bash
npx skills add omaribrahim6/workflow-lab
```

Or clone and run the cross-platform Python installer (no Node required):

```bash
git clone https://github.com/omaribrahim6/workflow-lab.git
cd workflow-lab
python3 install.py --skills-only
```

On Windows PowerShell:

```powershell
git clone https://github.com/omaribrahim6/workflow-lab.git
cd workflow-lab
python install.py --skills-only
```

### Option 2: Use the full AI Workflow Lab workspace (recommended)

Clone the repo, initialize your personal `CONTEXT.md`, `STACK.md`, and `EXPERIMENTS.md`, and open the folder in **T3 Code**, **Claude Code**, **Codex**, **Cursor**, or **Antigravity**:

```bash
git clone https://github.com/omaribrahim6/workflow-lab.git
cd workflow-lab
python3 install.py
python3 tools/doctor.py
```

Then run your first two prompts inside the workspace:

1. **Audit how you actually use AI** (local-only, never uploads anything):
   > "Audit my AI usage and help me fill out CONTEXT.md and STACK.md for my budget and subscriptions."
2. **Send it any TikTok, Instagram Reel, YouTube video, or GitHub repo:**
   > "Ingest this video and see what fits my workflow: https://..."

---

## What's Included

### 5 Universal Agent Skills (`skills/`)

| Skill | What it does |
|---|---|
| `ingest-video` | Downloads a TikTok, IG Reel, YouTube, or X video via `yt-dlp`, extracts captions/transcript + a timestamped keyframe contact sheet via `ffmpeg`, and runs a 5-step anti-hype audit against your stack and budget. |
| `audit-my-ai` | Scans your local Claude Code, Claude.ai export, Codex, Gemini, Cursor, and T3 Code history locally (privacy-safe, secret-scrubbed) to measure your real habits and generate `CONTEXT.md` + `STACK.md`. |
| `workflow-lab` | Runs the 5-step R&D loop: Extract mechanism -> Audit against your stack -> Propose small experiment -> Sandbox -> Promote or Kill. |
| `verify` | Proof-driven verification skill: finds the cheapest real check in any repo (tests, typecheck, CLI output, render frames) and refuses "should work" hand-waves. |
| `lane-brief` | Structured hand-off contract for parallel subagents or delegated tasks (file boundaries, acceptance test, blast-radius tier, model routing). |

### Workspace Tools (`tools/`)
- `tools/doctor.py` checks `python3`, `git`, `ffmpeg`, `yt-dlp`, local whisper options, and detected agent harnesses.
- `tools/ingest_video.py` pulls video metadata, captions/transcript, and a timestamped frame contact sheet into `references/<YYYY-MM-DD>-<slug>/`.
- `tools/audit_usage.py` inspects local AI history directories or exported `conversations.json` files and writes a clean JSON/Markdown audit report.
- `tools/sync_skills.py` pins third-party GitHub skills by commit SHA and syncs them cleanly across your chosen agent harnesses without overwriting custom skills.

### Optional Safety Hooks (`hooks/`)
- `hooks/git_guard.py` blocks destructive git commands (`push --force`, `reset --hard`, `clean -f`, `branch -D`, `--no-verify`) in Claude Code.
- `hooks/prompt_secret_guard.py` catches live-looking API keys, tokens, and private keys before they enter a prompt or transcript.

See [hooks/README.md](hooks/README.md) to opt in.

---

## Requirements

- **Required:** Python 3.9+ and `git` (zero third-party Python packages required for the installer, audit script, or skill syncer).
- **For `ingest-video`:**
  - `yt-dlp` (`pip install yt-dlp`, `brew install yt-dlp`, or `winget install yt-dlp.yt-dlp`)
  - `ffmpeg` (`brew install ffmpeg`, `apt install ffmpeg`, or `winget install Gyan.FFmpeg`)
  - Optional: `pillow` (stitches keyframes into a single contact sheet image) and `faster-whisper` / `openai-whisper` / `whisperx` (local audio transcription when a video has no subtitles).

Run `python3 tools/doctor.py` to see what is ready and copy-paste install hints for anything missing.

---

## Privacy & Safety

- Your personal `CONTEXT.md`, `STACK.md`, `EXPERIMENTS.md`, and downloaded video files are **gitignored by default**.
- `audit_usage.py` runs 100% locally and never sends raw chat transcripts over the network.
- Third-party skills synced by `sync_skills.py` are pinned to exact commit SHAs and never overwrite skills you wrote yourself.

---

## License

MIT
