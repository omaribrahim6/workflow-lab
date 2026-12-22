#!/usr/bin/env python3
"""PreToolUse guard for Bash/PowerShell: blocks destructive git commands.

Normal commits and pushes stay allowed. Opt a repo into main/master push
protection with:
  git config guard.protectMain true

Blocked everywhere: force push / mirror / remote branch delete, reset --hard,
clean -f, branch -D, checkout/restore that discards the whole worktree,
checkout/switch -f, stash clear, and --no-verify on commit/push.
"""
import json
import os
import re
import subprocess
import sys

PROTECTED = {"main", "master"}
WHOLE_TREE = {".", "./", ".\\", "*", "./*", ".\\*", ":/", ":/*", ":(top)"}
CHANGE_DIR = {"cd", "set-location", "sl", "pushd", "push-location"}
POSIX_SHELLS = {"sh", "bash", "zsh"}

HEREDOC = re.compile(r"(?<!<)<<-?[ \t]*(['\"]?)([A-Za-z_]\w*)\1([^\n]*)\n(?:.*?\n)??[ \t]*\2(?=[ \t]*(?:\n|\)|$))", re.S)
HERE_STRING = re.compile(r"@(['\"])[ \t]*\n.*?\n\1@", re.S)
REDIRECT = re.compile(r"<<<|<>|<&|>>|>&|>\||[<>]")
KEYWORDS = {"if", "then", "elif", "else", "do", "while", "until", "time", "!"}
WRAPPERS = {"sudo": "CDghpRrTtUu", "env": "Cu", "timeout": "ks", "exec": "a", "command": "", "nohup": ""}
VALUE_FLAGS = {"commit": "CFSctmu", "checkout": "Bb", "switch": "Cc", "push": "o", "clean": "e", "branch": "u"}


def segments(command, powershell=False):
    """Split a command into simple commands, each a list of unquoted words."""
    text = command.replace("\r\n", "\n")
    text = HERE_STRING.sub("''", text) if powershell else HEREDOC.sub(r"\3", text)
    escape = "`" if powershell else "\\"
    out, words, word, quote = [], [], None, ""
    i = depth = 0
    target = False

    def end_word():
        nonlocal word, target
        if word is not None:
            if not target:
                words.append(word)
            target = False
        word = None

    def end_command():
        nonlocal words, target
        end_word()
        if words:
            out.append(words)
        words, target = [], False

    while i < len(text):
        ch, nxt = text[i], text[i + 1 : i + 2]
        if ch == escape and nxt and quote != "'" and (not quote or powershell or nxt in '$`"\\\n'):
            if nxt != "\n":
                word = (word or "") + nxt
            i += 2
            continue
        if quote:
            if ch == quote:
                quote = ""
            else:
                word += ch
        elif ch in "'\"":
            quote, word = ch, word or ""
        elif ch == "#" and word is None:
            i = text.find("\n", i)
            if i < 0:
                break
            continue
        elif ch in " \t":
            end_word()
        elif ch in "<>" or (ch == "&" and nxt == ">"):
            if word is not None and (word.isdigit() or word == "*"):
                word = None
            end_word()
            i = REDIRECT.search(text, i).end()
            target = True
            continue
        elif ch in ";&|\n" or (ch == "{" and word is None and nxt.isspace()):
            end_command()
        elif (ch == "(" and word is None) or (ch == ")" and depth):
            end_command()
            depth += 1 if ch == "(" else -1
        else:
            word = (word or "") + ch
        i += 1
    end_command()
    return out


def program(word):
    name = re.split(r"[\\/]", word)[-1].lower()
    return name[:-4] if name.endswith(".exe") else name


def command_words(tokens):
    """Drop env assignments, shell keywords and wrappers like sudo in front of the program."""
    i = 0
    while i < len(tokens):
        name = program(tokens[i])
        if name in WRAPPERS:
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 2 if tokens[i][1:] in tuple(WRAPPERS[name]) else 1
            if name == "timeout":
                i += 1
        elif tokens[i] in KEYWORDS or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i]):
            i += 1
        else:
            break
    return tokens[i:]


def wrapped_command(tokens):
    """Return (command, is_powershell) for `bash -c "..."` style calls."""
    name = program(tokens[0])
    for i, arg in enumerate(tokens[1:], start=1):
        rest = tokens[i + 1 :]
        if name in POSIX_SHELLS and re.match(r"^-[a-z]*c$", arg):
            return (rest[0] if rest else ""), False
        if name in ("pwsh", "powershell") and arg.lower() in ("-c", "-command"):
            return " ".join(rest), True
        if name == "cmd" and arg.lower() in ("/c", "//c"):
            return " ".join(rest), True
    return None


def resolve_dir(base, target):
    target = os.path.expanduser(target)
    if os.name == "nt":
        target = re.sub(r"^/([A-Za-z])(?=/|$)", r"\1:/", target)
    return os.path.join(base, target)


def git_call(tokens):
    if program(tokens[0]) != "git":
        return None
    i = 1
    repo = None
    while i < len(tokens) and tokens[i].startswith("-"):
        opt = tokens[i]
        if opt in ("-C", "-c", "--git-dir", "--work-tree", "--namespace") and i + 1 < len(tokens):
            if opt in ("-C", "--git-dir"):
                repo = tokens[i + 1]
            i += 2
        else:
            if opt.startswith("--git-dir="):
                repo = opt.split("=", 1)[1]
            i += 1
    if i >= len(tokens):
        return None
    return repo, tokens[i], tokens[i + 1 :]


def short_flags(sub, args):
    """Letters of bundled short options, without the value attached to one (`-mfinal` is only m)."""
    letters = set()
    for a in args:
        if a.startswith("--") or not a.startswith("-"):
            continue
        for letter in a[1:]:
            letters.add(letter)
            if letter in VALUE_FLAGS.get(sub, ""):
                break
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
    flags = short_flags(sub, args)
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
                {"HEAD", "@"} & set(dsts) and current_branch(repo) in PROTECTED
            ):
                return "this repo protects main (guard.protectMain). Push a branch and open a PR."
    if sub == "reset" and "--hard" in longs:
        return "reset --hard throws away uncommitted work. Use `git stash` or a new branch."
    if sub == "clean" and ("f" in flags or "--force" in longs) and not ("n" in flags or "--dry-run" in longs):
        return "clean -f deletes untracked files permanently. Run `git clean -n` and remove specific paths."
    force = "f" in flags or "--force" in longs
    if sub == "branch" and ("D" in flags or (force and ("d" in flags or "--delete" in longs))):
        return "branch -D deletes unmerged work. Use `git branch -d` instead."
    if sub == "switch" and (force or "--discard-changes" in longs):
        return "switch --discard-changes throws away local changes. Commit or stash them first."
    if sub == "checkout":
        if force:
            return "checkout -f discards local changes."
        after_dd = args[args.index("--") + 1 :] if "--" in args else positional
        if any(p in WHOLE_TREE for p in after_dd):
            return "checkout . discards every uncommitted change. Name specific files or stash."
    if sub == "restore":
        staged_only = ("--staged" in longs or "S" in flags) and not ("--worktree" in longs or "W" in flags)
        if not staged_only and any(p in WHOLE_TREE for p in positional):
            return "restore . discards every uncommitted change. Name specific files or stash."
    if sub == "stash" and positional[:1] == ["clear"]:
        return "stash clear deletes every stash."
    return None


def blocked_reason(command, cwd, powershell, unwrap=True):
    repo_dir = cwd
    for tokens in segments(command, powershell):
        tokens = command_words(tokens)
        if not tokens:
            continue
        if tokens[0].lower() in CHANGE_DIR:
            target = [t for t in tokens[1:] if not t.startswith("-")]
            if target:
                repo_dir = resolve_dir(repo_dir, target[0])
            continue
        inner = wrapped_command(tokens) if unwrap else None
        if inner:
            reason = blocked_reason(inner[0], repo_dir, inner[1], unwrap=False)
        else:
            call = git_call(tokens)
            if not call:
                continue
            repo, sub, args = call
            reason = check(resolve_dir(repo_dir, repo) if repo else repo_dir, sub, args)
        if reason:
            return reason
    return None


def main():
    try:
        data = json.load(sys.stdin)
        command = (data.get("tool_input") or {}).get("command") or ""
        if "git" not in command.lower():
            return 0
        reason = blocked_reason(command, data.get("cwd") or os.getcwd(), data.get("tool_name") == "PowerShell")
    except Exception:
        return 0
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


if __name__ == "__main__":
    sys.exit(main())
