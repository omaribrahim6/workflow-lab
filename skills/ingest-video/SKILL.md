---
name: ingest-video
description: Download any TikTok, Instagram Reel, YouTube video/Short, or X clip, extract its transcript/captions and a timestamped keyframe contact sheet, then audit the workflow or tool shown against the user's actual stack and token budget. Use whenever the user shares a social video link and says "check this out", "add this to my workflow", "see if this fits my setup", "ingest this video", or "analyze this reel/tiktok/youtube".
---

# Ingest Video

Turn saved AI TikToks, Reels, and YouTube videos into real, audited workflow upgrades instead of bookmarks you never open.

## 1. Run the ingestion script

Find `scripts/ingest_video.py` next to this `SKILL.md` (or `tools/ingest_video.py` in a Workflow Lab repo) and run it:

```bash
python3 <skill-dir>/scripts/ingest_video.py "<URL>"
```

Useful flags:
- `--out <dir>` - custom output directory (default: `references/<YYYY-MM-DD>-<slug>/` inside the current workspace, or `./ingested-videos/<YYYY-MM-DD>-<slug>/` if no `references/` dir exists).
- `--interval <sec>` - seconds between keyframes (default: `3.0` for short-form <= 180s, `10.0` for long videos).
- `--max-frames <n>` - max frames extracted into the contact sheet (default: `24`).
- `--no-transcribe` - skip local Whisper transcription and use platform captions only.
- `--keep-video` - keep the downloaded `.mp4` after extracting frames and transcript (by default, the `.mp4` is kept inside the output folder unless `--delete-video` is passed).

If `yt-dlp` or `ffmpeg` is missing, tell the user the exact install command printed by the script and stop.

## 2. Read BOTH the transcript and the visuals

Never rely on the transcript alone. Creators frequently flash GitHub URLs, terminal commands, file trees, or diagrams on screen without reading them aloud.

1. Read `<out>/meta.json` (title, creator, description, links in description).
2. Read `<out>/transcript.txt` (if present).
3. Open `<out>/frames_sheet.jpg` (or the keyframe PNGs in `<out>/frames/` if Pillow is not installed) using your image-reading tool.
4. Note every GitHub repo, CLI command, skill name, hook, or architecture shown on screen. If a GitHub repo is mentioned, inspect its README/code before recommending it.

## 3. Run the 5-step Anti-Hype Filter

Before recommending or installing anything, check `CONTEXT.md` and `STACK.md` in the current workspace (if present) and evaluate:

1. **Real mechanism:** What actually creates value here (a hook, verifier, skill, prompt pattern, cost-routing trick), stripped of hype and clickbait?
2. **Stack & OS fit:** Does it work on the user's actual OS (Windows / macOS / Linux) and agent harnesses (T3 Code, Claude Code, Codex, Cursor, Gemini, OpenCode)? Does it overlap with something they already have?
3. **Budget & token fit:** Does it assume an unlimited $200/month plan? If so, how can it be adapted to the user's real subscriptions and token limits (for example, routing sweeps/verifications to a cheap or free model)?
4. **Security & safety check:** If it references a third-party repo or script, check for hidden telemetry, blind `curl | bash` installs, credential access, or auto-publishing actions. Flag anything risky.
5. **Actionable verdict:** Pick one:
   - **Recommend & adapt:** Propose a concrete, reversible experiment (2-3 lines: what bottleneck it fixes, how to test it, how to roll back).
   - **Skip:** Explain clearly why it is hype, redundant, or a bad fit for their stack/budget.

## 4. Save the note and ask before installing

Write a concise summary to `<out>/notes.md` (source link, creator, mechanism, repo links/pinned SHAs if inspected, stack/budget verdict).

**Do not modify global agent configs (`~/.claude/`, `~/.codex/`, `~/.gemini/`, `~/.cursor/`) or install third-party repos without the user's explicit go-ahead.** Once they say yes, test in a sandbox or install cleanly and log the result in `EXPERIMENTS.md` (if in a Workflow Lab repo).
