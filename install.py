#!/usr/bin/env python3
"""Cross-platform drop-in installer for AI Workflow Lab (macOS, Linux, Windows).

Installs the 5 universal skills (`ingest-video`, `audit-my-ai`, `workflow-lab`,
`verify`, `lane-brief`) into all detected agent harnesses (Claude Code, Codex,
Gemini/Antigravity, Cursor, OpenCode, ~/.agents) or into a project-local folder,
and optionally initializes local CONTEXT.md, STACK.md, and EXPERIMENTS.md files.

Usage:
  python3 install.py                         # Initialize workspace + install skills into detected harnesses
  python3 install.py --skills-only           # Only install skills (do not create CONTEXT.md / STACK.md)
  python3 install.py --target claude,codex   # Choose specific harnesses
  python3 install.py --local /path/to/repo   # Install into a project's .agents/skills and .claude/skills
"""
import argparse
import pathlib
import shutil
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parent
SKILLS_SRC = REPO_ROOT / "skills"
TEMPLATES_DIR = REPO_ROOT / "templates"
MARK = ".workflow-lab-source"


def harness_skill_dirs(home):
    return {
        "claude": home / ".claude" / "skills",
        "codex": home / ".codex" / "skills",
        "gemini": home / ".gemini" / "skills",
        "cursor": home / ".cursor" / "skills",
        "opencode": home / ".config" / "opencode" / "skills",
        "agents": home / ".agents" / "skills",
    }


def resolve_destinations(home, target_arg, local_dir):
    if local_dir:
        base = pathlib.Path(local_dir).expanduser().resolve()
        return [base / ".agents" / "skills", base / ".claude" / "skills"]

    mapping = harness_skill_dirs(home)
    if target_arg == "detected":
        # Install into every harness whose root directory exists, plus ~/.agents/skills if none found
        found = [path for path in mapping.values() if path.parent.exists()]
        return found or [mapping["agents"]]
    if target_arg == "all":
        return list(mapping.values())

    out = []
    for raw in target_arg.split(","):
        key = raw.strip().lower()
        if key not in mapping:
            raise SystemExit(f"Unknown target '{key}'. Options: detected, all, {', '.join(mapping)}")
        out.append(mapping[key])
    return out


def install_skills(destinations, force=False):
    skill_dirs = sorted(p for p in SKILLS_SRC.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())
    installed = 0
    for dest_root in destinations:
        dest_root.mkdir(parents=True, exist_ok=True)
        for src in skill_dirs:
            dst = dest_root / src.name
            if dst.exists() and not (dst / MARK).exists() and not force:
                print(f"  [SKIP] {dst} (exists and was not installed by workflow-lab; pass --force to overwrite)")
                continue
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            (dst / MARK).write_text(f"workflow-lab:skills/{src.name}\n", encoding="utf-8")
            print(f"  [OK]   {dst}")
            installed += 1
    return installed


def init_workspace(workspace_dir):
    copies = [
        ("CONTEXT.template.md", "CONTEXT.md"),
        ("STACK.template.md", "STACK.md"),
        ("EXPERIMENTS.template.md", "EXPERIMENTS.md"),
    ]
    for src_name, dst_name in copies:
        dst = workspace_dir / dst_name
        if dst.exists():
            print(f"  [KEEP] {dst_name} already exists")
        else:
            shutil.copyfile(TEMPLATES_DIR / src_name, dst)
            print(f"  [INIT] Created {dst_name} from templates/{src_name}")


def main():
    ap = argparse.ArgumentParser(description="Install AI Workflow Lab skills and initialize local templates.")
    ap.add_argument("--skills-only", action="store_true", help="Only install skills; skip initializing workspace templates")
    ap.add_argument(
        "--target", default="detected",
        help="Global harness targets: detected (default), all, or comma-separated claude,codex,gemini,cursor,opencode,agents",
    )
    ap.add_argument("--local", default=None, help="Install skills into a specific project directory (.agents/skills + .claude/skills)")
    ap.add_argument("--home", default=None, help="Override home directory (useful for testing)")
    ap.add_argument("--force", action="store_true", help="Overwrite existing skills with the same name")
    args = ap.parse_args()

    home = pathlib.Path(args.home).expanduser().resolve() if args.home else pathlib.Path.home()
    destinations = resolve_destinations(home, args.target, args.local)

    print("Installing AI Workflow Lab skills:")
    install_skills(destinations, force=args.force)

    if not args.skills_only and not args.local:
        print("\nInitializing local workspace files (gitignored):")
        init_workspace(REPO_ROOT)

    print("\nDone! Next steps:")
    print("  1. Run `python3 tools/doctor.py` to check yt-dlp and ffmpeg.")
    print("  2. Open this folder (or any project) in T3 Code, Claude Code, Codex, Cursor, or Gemini.")
    print('  3. Try: "Audit my AI usage and fill out CONTEXT.md and STACK.md for my budget."')
    print('  4. Try: "Ingest this video and see what fits my workflow: <TikTok/Reel/YouTube URL>"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
