<h1 align="center">AI Workflow Lab</h1>

<p align="center">
  <strong>Turn a saved tech video into a workflow your coding agent can test.</strong><br>
  Check the transcript and keyframes against your setup before you install anything.
</p>

<p align="center">
  <a href="#skills"><img alt="5 agent skills" src="https://img.shields.io/badge/agent_skills-5-f6b455?style=flat-square&amp;labelColor=252650"></a>
  <a href="#quick-start"><img alt="Python 3.9+" src="https://img.shields.io/badge/Python-3.9%2B-5159ad?style=flat-square&amp;labelColor=252650"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-26775f?style=flat-square&amp;labelColor=252650"></a>
</p>

<p align="center">
  <a href="https://omaribrahim.me/content/workflow-lab"><strong>Setup prompt</strong></a> &nbsp;·&nbsp;
  <a href="#quick-start">Install</a> &nbsp;·&nbsp;
  <a href="#skills">Skills</a> &nbsp;·&nbsp;
  <a href="#example-experiment">Example</a>
</p>

<a href="#example-experiment"><img width="100%" src="docs/workflow.svg" alt="Study the clip, test the idea in a sandbox, and keep the skill if it works."></a>

## Quick start

**Already have a coding agent?** [Copy the setup prompt](https://omaribrahim.me/content/workflow-lab) or use the Agent Skills CLI to add the five skills to your existing setup.

```sh
npx skills add omaribrahim6/workflow-lab
```

**Want a workspace for your experiments?** With Git and Python 3.9+ installed, run the following. On Windows, use `python` in place of `python3`.

```sh
git clone https://github.com/omaribrahim6/workflow-lab.git
cd workflow-lab
python3 install.py
python3 tools/doctor.py
```

The [installer](install.py) adds skills to detected agent directories and creates three local files. Use `CONTEXT.md` for your habits, `STACK.md` for tools and budget, and `EXPERIMENTS.md` for what you tried and why you kept or dropped it.

<details>
<summary><strong>Choose where the skills go</strong></summary>

Run one of these from the cloned repo. The installer skips skills with the same name that it didn't install unless you pass `--force`.

| Command | Result |
| --- | --- |
| `python3 install.py --skills-only` | Install for detected agents without creating workspace files. |
| `python3 install.py --target claude,codex` | Set up the workspace and install only for Claude Code and Codex. |
| `python3 install.py --local .` | Install only in this project's `.agents/skills` and `.claude/skills`. |

Other targets include `gemini`, `cursor`, `opencode` and `agents`. You can also open the workspace in T3 Code or an agent that reads [AGENTS.md](AGENTS.md).

</details>

### Try a saved video

For video links, install **yt-dlp** and **FFmpeg** (including ffprobe). The [doctor](tools/doctor.py) prints install hints. Platform captions work on their own. For clips without captions, add faster-whisper, OpenAI Whisper or WhisperX. Pillow adds timestamps to the frame sheet.

Open the folder in your agent, paste a Reel, TikTok, YouTube or X link, and ask:

> Read the transcript and check the frames for commands the speaker skipped. What does this add to my current setup? Show me one way to test it and how to undo it. Wait for my approval before installing anything.

The [video tool](tools/ingest_video.py) saves the transcript, frame sheet, metadata and starter notes under [references/](references/). You can also start with a GitHub repo, blog post or an idea of your own.

## Example experiment

A video claims a pre-commit hook catches broken links. Your CI already checks links. Would a second check help?

1. **Reproduce it.** Copy a small documentation page into [experiments/](experiments/) and break one relative link.
2. **Measure it.** Try a commit with the broken link, then fix the link and try again. Record what the hook caught and how long both runs took.
3. **Decide.** If the hook catches the mistake early and stays fast on clean commits, approve it for the project. Otherwise remove the trial and record why in `EXPERIMENTS.md`.

## Skills

| Skill | When to use it |
| --- | --- |
| [`ingest-video`](skills/ingest-video/SKILL.md) | Find the command, diagram or repo that flashed by on screen. |
| [`audit-my-ai`](skills/audit-my-ai/SKILL.md) | Use local history or a chat export to identify recurring tasks and fill in your context. |
| [`workflow-lab`](skills/workflow-lab/SKILL.md) | Compare an idea with your stack, design a small trial and record the result. |
| [`verify`](skills/verify/SKILL.md) | Pick a check that proves the change worked, such as a test, CLI result or rendered frame. |
| [`lane-brief`](skills/lane-brief/SKILL.md) | Give parallel agents separate files, clear boundaries and a shared acceptance test. |

## Local data and optional tools

The [usage audit](tools/audit_usage.py) runs locally. Git ignores the three personal workspace files, downloaded video and individual frames. Review transcripts, contact sheets and notes before committing or sharing them with an agent.

- [Optional Claude Code hooks](hooks/README.md) flag likely secrets in prompts and block destructive Git commands.
- [Skill sync](tools/sync_skills.py) installs third-party skills pinned to specific commits in a [manifest](templates/skills-manifest.example.json).

<p align="center"><a href="LICENSE">MIT</a> · <a href="https://omaribrahim.me/content">More tools by Omar Ibrahim</a></p>
