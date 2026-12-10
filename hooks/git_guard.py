#!/usr/bin/env python3
"""PreToolUse guard for Bash/PowerShell: blocks destructive git commands.

Normal commits and pushes stay allowed. Opt a repo into main/master push
protection with:
  git config guard.protectMain true

Blocked everywhere: force push / mirror / remote branch delete, reset --hard,
clean -f, branch -D, checkout/restore that discards the whole worktree,
checkout -f, stash clear, and --no-verify on commit/push.
"""
import json
import os
import re
import shlex
import subprocess
import sys

SEPARATORS = {";", "&&", "||", "|", "&", "\n"}
PROTECTED = {"main", "master"}


def segments(command):
    try:
        lex = shlex.shlex(command.replace("\r", ""), posix=True, punctuation_chars=";&|")
        lex.whitespace_split = True
        lex.commenters = ""
        tokens = list(lex)
    except ValueError:
        tokens = command.split()
    out, cur = [], []
    for tok in tokens:
        if tok in SEPARATORS or set(tok) <= set(";&|"):
            if cur:
                out.append(cur)
            cur = []
        else:
            cur.append(tok)
    if cur:
        out.append(cur)
    return out


def git_call(tokens):
    i = 0
    while i < len(tokens) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i]):
        i += 1
    if i < len(tokens) and tokens[i] in ("sudo", "command", "exec", "&"):
        i += 1
    if i >= len(tokens):
        return None
    exe = os.path.basename(tokens[i].strip("'\"")).lower()
    if exe not in ("git", "git.exe"):
        return None
    i += 1
    repo = None
    while i < len(tokens) and tokens[i].startswith("-"):
        opt = tokens[i]
        if opt in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") and i + 1 < len(tokens):
            if opt == "-C":
                repo = tokens[i + 1]
            i += 2
        else:
            i += 1
    if i >= len(tokens):
        return None
    return repo, tokens[i], tokens[i + 1 :]


def short_flags(args):
    letters = set()
    for a in args:
        if re.match(r"^-[A-Za-z]+$", a):
            letters |= set(a[1:])
    return letters


def current_branch(repo):
    try:
        return subprocess.run(
            ["git", "-C", repo, "branch", "--show-current"],
            capture_output=True, text=True, timeout=3,
        ).stdout.strip()
    except Exception:
        return ""


def protects_main(repo):
    try:
        val = subprocess.run(
            ["git", "-C", repo, "config", "--get", "--bool", "guard.protectMain"],
            capture_output=True, text=True, timeout=3,
        ).stdout.strip()
        return val == "true"
    except Exception:
        return False


def check(repo, sub, args):
    flags = short_flags(args)
    longs = {a.split("=")[0] for a in args if a.startswith("--")}
    positional = [a for a in args if not a.startswith("-")]

    if sub in ("commit", "push", "merge", "rebase") and "--no-verify" in longs:
        return "--no-verify skips repo hooks and secret checks. Fix what the hook flags instead."
    if sub == "commit" and "n" in flags:
        return "commit -n is --no-verify. Fix what the hook flags instead."

    if sub == "push":
        if longs & {"--force", "--force-with-lease", "--force-if-includes", "--mirror", "--delete", "--prune"} or flags & {"f", "d"}:
            return "force push / remote delete rewrites shared history."
        refspecs = positional[1:] if positional else []
        if any(r.startswith("+") or r.startswith(":") for r in refspecs):
            return "+refspec / :branch force-pushes or deletes a remote branch."
        if protects_main(repo):
            dsts = [r.split(":")[-1].replace("refs/heads/", "") for r in refspecs]
            if (dsts and any(d in PROTECTED for d in dsts)) or (not dsts and current_branch(repo) in PROTECTED) or (
                "HEAD" in dsts and current_branch(repo) in PROTECTED
            ):
                return "this repo protects main (guard.protectMain). Push a branch and open a PR."
    if sub == "reset" and "--hard" in longs:
        return "reset --hard throws away uncommitted work. Use `git stash` or a new branch."
    if sub == "clean" and ("f" in flags or "--force" in longs) and not ("n" in flags or "--dry-run" in longs):
        return "clean -f deletes untracked files permanently. Run `git clean -n` and remove specific paths."
    if sub == "branch" and ("D" in flags or ("--delete" in longs and "--force" in longs) or ("d" in flags and "f" in flags)):
        return "branch -D deletes unmerged work. Use `git branch -d` instead."
    if sub == "checkout":
        if "f" in flags or "--force" in longs:
            return "checkout -f discards local changes."
        after_dd = args[args.index("--") + 1 :] if "--" in args else positional
        if any(p in (".", ":/", "*", ":/*") for p in after_dd):
            return "checkout . discards every uncommitted change. Name specific files or stash."
    if sub == "restore":
        staged_only = ("--staged" in longs or "S" in flags) and not ("--worktree" in longs or "W" in flags)
        if not staged_only and any(p in (".", ":/", "*", ":/*") for p in positional):
            return "restore . discards every uncommitted change. Name specific files or stash."
    if sub == "stash" and positional[:1] == ["clear"]:
        return "stash clear deletes every stash."
    return None


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    command = (data.get("tool_input") or {}).get("command") or ""
    if "git" not in command:
        return 0
    cwd = data.get("cwd") or os.getcwd()
    repo_dir = cwd
    for tokens in segments(command):
        if tokens and tokens[0] in ("cd", "Set-Location", "pushd") and len(tokens) > 1:
            repo_dir = tokens[1] if os.path.isabs(tokens[1]) else os.path.join(repo_dir, tokens[1])
            continue
        call = git_call(tokens)
        if not call:
            continue
        repo, sub, args = call
        if repo:
            repo_dir = repo if os.path.isabs(repo) else os.path.join(repo_dir, repo)
        try:
            reason = check(repo_dir, sub, args)
        except Exception:
            reason = None
        if reason:
            print(json.dumps({
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": "deny",
                    "permissionDecisionReason": (
                        f"Blocked by git guard: {reason} "
                        "If this is truly needed, ask the user to run it directly."
                    ),
                }
            }))
            return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
