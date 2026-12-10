#!/usr/bin/env python3
"""Sync SHA-pinned third-party agent skills from a JSON manifest into one or more
agent skill directories (~/.claude/skills, ~/.codex/skills, ~/.gemini/skills,
~/.cursor/skills, ~/.config/opencode/skills, ~/.agents/skills).

Never overwrites a skill directory that was not installed by workflow-lab
(marked with `.workflow-lab-source`).
"""
import argparse
import json
import pathlib
import shutil
import subprocess
import sys

MARK = ".workflow-lab-source"


def harness_dirs(home):
    return {
        "claude": home / ".claude" / "skills",
        "codex": home / ".codex" / "skills",
        "gemini": home / ".gemini" / "skills",
        "cursor": home / ".cursor" / "skills",
        "opencode": home / ".config" / "opencode" / "skills",
        "agents": home / ".agents" / "skills",
    }


def git(*args, cwd=None):
    subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)


def checkout(cache_root, repo, sha):
    path = cache_root / repo.replace("/", "_")
    if not (path / ".git").is_dir():
        path.mkdir(parents=True, exist_ok=True)
        git("init", "-q", cwd=path)
        git("remote", "add", "origin", f"https://github.com/{repo}.git", cwd=path)
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=path, capture_output=True, text=True).stdout.strip()
    if head != sha:
        git("fetch", "-q", "--depth", "1", "origin", sha, cwd=path)
        git("checkout", "-q", "--force", sha, cwd=path)
    return path


def resolve_targets(home, target_arg):
    mapping = harness_dirs(home)
    if target_arg == "detected":
        found = [d for d in mapping.values() if d.parent.exists()]
        return found or [mapping["agents"]]
    if target_arg == "all":
        return list(mapping.values())
    out = []
    for name in target_arg.split(","):
        key = name.strip().lower()
        if key not in mapping:
            raise SystemExit(f"Unknown target '{key}'. Choose from: detected, all, {', '.join(mapping)}")
        out.append(mapping[key])
    return out


def main():
    ap = argparse.ArgumentParser(description="Sync SHA-pinned third-party agent skills.")
    ap.add_argument("--manifest", default="skills-manifest.json", help="Path to skills manifest JSON")
    ap.add_argument(
        "--target", default="detected",
        help="Target harnesses: detected (default), all, or comma-separated claude,codex,gemini,cursor,opencode,agents",
    )
    ap.add_argument("--home", default=None, help="Override home directory (useful for testing)")
    args = ap.parse_args()

    manifest_path = pathlib.Path(args.manifest)
    if not manifest_path.is_file():
        raise SystemExit(
            f"Manifest not found: {manifest_path}\n"
            "Copy templates/skills-manifest.example.json to skills-manifest.json first."
        )

    home = pathlib.Path(args.home).expanduser().resolve() if args.home else pathlib.Path.home()
    cache_root = home / ".workflow-lab" / "skill-src"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    roots = {repo: checkout(cache_root, repo, sha) for repo, sha in manifest.get("repos", {}).items()}
    targets = resolve_targets(home, args.target)

    for dest_root in targets:
        dest_root.mkdir(parents=True, exist_ok=True)
        for item in manifest.get("skills", []):
            src = roots[item["repo"]] / item["path"]
            dst = dest_root / item["name"]
            if not (src / "SKILL.md").is_file():
                print(f"skip {item['name']}: no SKILL.md at {item['path']}")
                continue
            if dst.exists() and not (dst / MARK).exists():
                print(f"skip {dst}: exists and was not installed by workflow-lab")
                continue
            if dst.exists():
                shutil.rmtree(dst)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(".git"))
            sha = manifest["repos"][item["repo"]]
            (dst / MARK).write_text(f"{item['repo']}@{sha}:{item['path']}\n", encoding="utf-8")
            print(f"ok   {dst} <- {item['repo']}@{sha[:8]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
