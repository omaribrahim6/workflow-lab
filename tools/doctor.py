#!/usr/bin/env python3
"""Cross-platform environment & agent harness doctor for AI Workflow Lab."""
import importlib.util
import pathlib
import platform
import shutil
import sys


def find_bin(*names):
    for name in names:
        hit = shutil.which(name)
        if hit:
            return hit
    return None


def has_module(name):
    return importlib.util.find_spec(name) is not None


def main():
    sys_name = platform.system()
    print(f"AI Workflow Lab Doctor ({sys_name} / Python {sys.version.split()[0]})")
    print(f"Interpreter: {sys.executable}\n")

    missing_required = []
    missing_optional = []

    # Core tools
    for label, bins, hint in [
        ("git", ("git", "git.exe"), "Install Git from https://git-scm.com"),
        ("ffmpeg", ("ffmpeg", "ffmpeg.exe"), "Install FFmpeg (brew install ffmpeg / apt install ffmpeg / winget install Gyan.FFmpeg)"),
        ("ffprobe", ("ffprobe", "ffprobe.exe"), "Installed alongside FFmpeg"),
    ]:
        hit = find_bin(*bins)
        if hit:
            print(f"  [OK] {label}: {hit}")
        else:
            print(f"  [MISSING] {label} -> {hint}")
            if label == "git":
                missing_required.append(label)
            else:
                missing_optional.append(f"{label} (needed for ingest-video)")

    # yt-dlp (CLI or Python package)
    yt_cli = find_bin("yt-dlp", "yt-dlp.exe")
    if has_module("yt_dlp"):
        print("  [OK] yt-dlp: Python module (yt_dlp)")
    elif yt_cli:
        print(f"  [OK] yt-dlp: {yt_cli}")
    else:
        print("  [MISSING] yt-dlp -> pip install yt-dlp  (or brew/winget install yt-dlp)")
        missing_optional.append("yt-dlp (needed for ingest-video URL downloads)")

    # Optional quality-of-life packages
    if has_module("PIL"):
        print("  [OK] Pillow: installed (timestamped contact sheets)")
    else:
        print("  [INFO] Pillow not installed (ingest-video will fall back to ffmpeg tile sheets)")

    whisper_found = [
        name for name, ok in [
            ("faster-whisper", has_module("faster_whisper")),
            ("whisperx", has_module("whisperx")),
            ("whisper-cli", bool(find_bin("whisper", "whisper.exe"))),
        ]
        if ok
    ]
    if whisper_found:
        print(f"  [OK] Local transcription: {', '.join(whisper_found)}")
    else:
        print("  [INFO] No local Whisper installed (ingest-video will still use platform captions/subtitles)")

    # Detected agent harnesses
    home = pathlib.Path.home()
    print("\nDetected Agent Harnesses:")
    harnesses = [
        ("Claude Code", home / ".claude"),
        ("Codex", home / ".codex"),
        ("Gemini / Antigravity", home / ".gemini"),
        ("Cursor", home / ".cursor"),
        ("OpenCode", home / ".config" / "opencode"),
        ("T3 Code", home / ".t3"),
        ("Universal ~/.agents", home / ".agents"),
    ]
    any_harness = False
    for label, path in harnesses:
        if path.exists():
            any_harness = True
            skills_dir = path / "skills"
            n_skills = sum(1 for d in skills_dir.iterdir() if d.is_dir() and (d / "SKILL.md").is_file()) if skills_dir.is_dir() else 0
            print(f"  [FOUND] {label}: {path} ({n_skills} skills)")
    if not any_harness:
        print("  (No global harness config dirs found yet; install.py will use ~/.agents/skills or --local)")

    if missing_required:
        print(f"\nRequired dependencies missing: {', '.join(missing_required)}")
        return 1
    if missing_optional:
        print("\nReady for core skills! Optional dependencies for ingest-video:")
        for m in missing_optional:
            print(f"  - {m}")
        return 0

    print("\nAll AI Workflow Lab capabilities are ready.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
