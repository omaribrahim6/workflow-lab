#!/usr/bin/env python3
"""Local-only, privacy-safe AI usage & stack scanner.

Scans local agent directories (Claude Code, Codex, Gemini/Antigravity, Cursor,
OpenCode, T3 Code) and optional exported web chat JSON archives (Claude.ai or
ChatGPT `conversations.json`) to produce quantitative workflow stats without
printing sensitive raw prompts or secrets.

Zero third-party dependencies (Python 3.9+ stdlib only). Works on macOS, Linux, Windows.
"""
import argparse
import collections
import datetime
import json
import os
import pathlib
import platform
import statistics
import sys


def safe_read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return None


def read_jsonl(path):
    """Yield the JSON objects in a .jsonl file, skipping anything else."""
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            obj = json.loads(line)
        except Exception:
            continue
        if isinstance(obj, dict):
            yield obj


def names_in(config, key):
    """Return the names under config[key], never the values."""
    section = config.get(key) if isinstance(config, dict) else None
    return set(section) if isinstance(section, dict) else set()


def list_skill_names(directory):
    if not directory.is_dir():
        return []
    out = []
    for child in sorted(directory.iterdir()):
        if child.name.startswith("."):
            continue
        if child.is_dir() and (child / "SKILL.md").is_file():
            out.append(child.name)
    return out


def parse_timestamp(val):
    if val is None:
        return None
    if isinstance(val, (int, float)):
        # Handle milliseconds vs seconds
        ts = val / 1000.0 if val > 1e12 else float(val)
        try:
            return datetime.datetime.fromtimestamp(ts)
        except Exception:
            return None
    if isinstance(val, str):
        s = val.strip().replace("Z", "+00:00")
        try:
            dt = datetime.datetime.fromisoformat(s)
            return dt.astimezone().replace(tzinfo=None) if dt.tzinfo else dt
        except Exception:
            return None
    return None


def scan_claude_code(home, cutoff):
    root = home / ".claude"
    if not root.exists():
        return {"detected": False}

    prompt_lengths = []
    hours = collections.Counter()
    projects = collections.Counter()
    history_file = root / "history.jsonl"
    if history_file.is_file():
        for obj in read_jsonl(history_file):
            dt = parse_timestamp(obj.get("timestamp"))
            if cutoff and dt and dt < cutoff:
                continue
            text = obj.get("display") or obj.get("prompt") or ""
            if isinstance(text, str) and text.strip():
                prompt_lengths.append(len(text.strip()))
            if dt:
                hours[dt.hour] += 1
            proj = obj.get("project")
            if isinstance(proj, str) and proj.strip():
                projects[pathlib.Path(proj).name] += 1

    proj_dir = root / "projects"
    project_folders = 0
    session_files = 0
    if proj_dir.is_dir():
        for child in proj_dir.iterdir():
            if child.is_dir():
                project_folders += 1
                session_files += sum(1 for f in child.glob("*.jsonl"))

    settings = safe_read_json(root / "settings.json")
    state = safe_read_json(home / ".claude.json")
    mcp_servers = names_in(settings, "mcpServers") | names_in(state, "mcpServers")
    for project in names_in(state, "projects"):
        mcp_servers |= names_in(state["projects"][project], "mcpServers")

    return {
        "detected": True,
        "history_prompts": len(prompt_lengths),
        "median_prompt_chars": int(statistics.median(prompt_lengths)) if prompt_lengths else None,
        "project_folders": project_folders,
        "session_files": session_files,
        "skills": list_skill_names(root / "skills"),
        "hook_events": sorted(names_in(settings, "hooks")),
        "mcp_servers": sorted(mcp_servers),
        "top_projects": projects.most_common(8),
        "peak_hours": hours.most_common(5),
    }


def scan_codex(home, cutoff):
    root = home / ".codex"
    if not root.exists():
        return {"detected": False}
    sessions_dir = root / "sessions"
    session_count = sum(1 for _ in sessions_dir.rglob("*.jsonl")) if sessions_dir.is_dir() else 0
    prompt_lengths = []
    hist = root / "history.jsonl"
    if hist.is_file():
        for obj in read_jsonl(hist):
            dt = parse_timestamp(obj.get("ts") or obj.get("timestamp"))
            if cutoff and dt and dt < cutoff:
                continue
            text = obj.get("text") or obj.get("prompt") or ""
            if isinstance(text, str) and text.strip():
                prompt_lengths.append(len(text.strip()))
    return {
        "detected": True,
        "session_files": session_count,
        "history_prompts": len(prompt_lengths),
        "median_prompt_chars": int(statistics.median(prompt_lengths)) if prompt_lengths else None,
        "skills": list_skill_names(root / "skills"),
    }


def scan_simple_harnesses(home):
    results = {}
    # Gemini / Antigravity
    gem = home / ".gemini"
    results["gemini"] = {
        "detected": gem.exists(),
        "skills": list_skill_names(gem / "skills"),
        "has_manual": (gem / "GEMINI.md").is_file(),
    }
    # Cursor
    cur = home / ".cursor"
    results["cursor"] = {
        "detected": cur.exists(),
        "skills": list_skill_names(cur / "skills"),
        "mcp_servers": sorted(names_in(safe_read_json(cur / "mcp.json"), "mcpServers")),
    }
    # OpenCode
    oc = home / ".config" / "opencode"
    results["opencode"] = {
        "detected": oc.exists(),
        "skills": list_skill_names(oc / "skills"),
    }
    # Universal ~/.agents/skills
    agents = home / ".agents"
    results["agents_universal"] = {
        "detected": agents.exists(),
        "skills": list_skill_names(agents / "skills"),
    }
    # T3 Code
    t3 = home / ".t3"
    results["t3_code"] = {
        "detected": t3.exists(),
        "has_userdata": (t3 / "userdata").is_dir(),
    }
    return results


def scan_export(export_path, cutoff):
    """Parse Claude.ai or ChatGPT conversations.json export (counts & lengths only)."""
    p = pathlib.Path(export_path)
    if p.is_dir():
        cand = p / "conversations.json"
        if cand.is_file():
            p = cand
    data = safe_read_json(p)
    if not isinstance(data, list):
        return {"path": str(p), "error": "Expected a JSON list (Claude.ai or ChatGPT conversations.json)"}

    conv_count = 0
    prompt_lengths = []
    hours = collections.Counter()

    for conv in data:
        if not isinstance(conv, dict):
            continue
        # Claude.ai format: chat_messages list with sender == "human"
        if "chat_messages" in conv and isinstance(conv["chat_messages"], list):
            conv_count += 1
            for msg in conv["chat_messages"]:
                if (msg.get("sender") or "").lower() not in ("human", "user"):
                    continue
                dt = parse_timestamp(msg.get("created_at"))
                if cutoff and dt and dt < cutoff:
                    continue
                text = msg.get("text") or ""
                if isinstance(text, str) and text.strip():
                    prompt_lengths.append(len(text.strip()))
                if dt:
                    hours[dt.hour] += 1
        # ChatGPT format: mapping dict with message.author.role == "user"
        elif "mapping" in conv and isinstance(conv["mapping"], dict):
            conv_count += 1
            for node in conv["mapping"].values():
                msg = (node or {}).get("message") or {}
                role = ((msg.get("author") or {}).get("role") or "").lower()
                if role != "user":
                    continue
                dt = parse_timestamp(msg.get("create_time"))
                if cutoff and dt and dt < cutoff:
                    continue
                parts = (msg.get("content") or {}).get("parts") or []
                text = " ".join(str(x) for x in parts if isinstance(x, str)).strip()
                if text:
                    prompt_lengths.append(len(text))
                if dt:
                    hours[dt.hour] += 1

    return {
        "path": str(p),
        "conversations": conv_count,
        "user_prompts": len(prompt_lengths),
        "median_prompt_chars": int(statistics.median(prompt_lengths)) if prompt_lengths else None,
        "peak_hours": hours.most_common(5),
    }


def median_note(info):
    chars = info["median_prompt_chars"]
    return "" if chars is None else f" (median {chars} chars)"


def render_markdown(report):
    lines = [
        "# Local AI Usage Audit",
        "",
        f"- **Generated:** {report['generated_at']}",
        f"- **OS:** {report['system']['os']} ({report['system']['arch']})",
        f"- **Window:** {report['window']}",
        "",
        "## Detected Harnesses & Skills",
    ]
    cc = report["claude_code"]
    if cc.get("detected"):
        lines.append(
            f"- **Claude Code:** {cc['history_prompts']} history prompts"
            f"{median_note(cc)}, {cc['project_folders']} project folders, "
            f"{cc['session_files']} session logs, {len(cc['skills'])} skills"
        )
        if cc["skills"]:
            lines.append(f"  - Skills: {', '.join(cc['skills'])}")
        if cc["hook_events"]:
            lines.append(f"  - Hook events: {', '.join(cc['hook_events'])}")
        if cc["mcp_servers"]:
            lines.append(f"  - MCP servers: {', '.join(cc['mcp_servers'])}")
        if cc["top_projects"]:
            top_p = ", ".join(f"{name} ({cnt})" for name, cnt in cc["top_projects"])
            lines.append(f"  - Most active folders: {top_p}")
        if cc["peak_hours"]:
            hrs = ", ".join(f"{h:02d}:00 ({cnt})" for h, cnt in cc["peak_hours"])
            lines.append(f"  - Peak hours (local): {hrs}")
    else:
        lines.append("- **Claude Code:** not detected")

    cx = report["codex"]
    if cx.get("detected"):
        lines.append(
            f"- **Codex:** {cx['session_files']} session files, {cx['history_prompts']} history prompts"
            f"{median_note(cx)}, {len(cx['skills'])} skills"
        )
    else:
        lines.append("- **Codex:** not detected")

    for name, info in report["other_harnesses"].items():
        if info.get("detected"):
            extra = []
            if info.get("skills"):
                extra.append(f"{len(info['skills'])} skills: {', '.join(info['skills'])}")
            if info.get("mcp_servers"):
                extra.append(f"MCPs: {', '.join(info['mcp_servers'])}")
            suffix = f" ({'; '.join(extra)})" if extra else ""
            lines.append(f"- **{name}:** detected{suffix}")

    if report["exports"]:
        lines.append("")
        lines.append("## Exported Chat Archives")
        for ex in report["exports"]:
            if "error" in ex:
                lines.append(f"- `{ex['path']}`: {ex['error']}")
            else:
                hrs = ", ".join(f"{h:02d}:00 ({c})" for h, c in ex.get("peak_hours") or [])
                lines.append(
                    f"- `{ex['path']}`: {ex['conversations']} chats, {ex['user_prompts']} user prompts"
                    f"{median_note(ex)}"
                    + (f", peak hours: {hrs}" if hrs else "")
                )

    lines.append("")
    lines.append("## Next Step")
    lines.append("Use these numbers + your active subscriptions and token limits to fill out `CONTEXT.md` and `STACK.md`.")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="Privacy-safe local audit of AI harnesses, skills, and prompt stats.")
    ap.add_argument("--home", default=None, help="Override home directory (useful for testing)")
    ap.add_argument("--export", action="append", default=[], help="Path to Claude.ai or ChatGPT conversations.json export")
    ap.add_argument("--days", type=int, default=None, help="Only count prompts from the last N days")
    ap.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    ap.add_argument("-o", "--out", help="Write report to file instead of stdout")
    args = ap.parse_args()

    home = pathlib.Path(args.home).expanduser().resolve() if args.home else pathlib.Path.home()
    cutoff = (datetime.datetime.now() - datetime.timedelta(days=args.days)) if args.days else None

    report = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "system": {"os": platform.system(), "release": platform.release(), "arch": platform.machine()},
        "window": f"last {args.days} days" if args.days else "all history",
        "claude_code": scan_claude_code(home, cutoff),
        "codex": scan_codex(home, cutoff),
        "other_harnesses": scan_simple_harnesses(home),
        "exports": [scan_export(p, cutoff) for p in args.export],
    }

    output = json.dumps(report, indent=2) + "\n" if args.json else render_markdown(report)
    if args.out:
        out_path = pathlib.Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(output, encoding="utf-8")
        print(f"Wrote audit report -> {out_path}")
    else:
        sys.stdout.write(output)


if __name__ == "__main__":
    main()
