# Optional Safety Hooks (Claude Code / Compatible Harnesses)

These opt-in Python hooks protect you from the two most common fast-sprint AI mistakes:
1. **`git_guard.py`** (`PreToolUse` on `Bash`/`PowerShell`): blocks destructive git commands (`push --force`, `reset --hard`, `clean -f`, `branch -D`, `checkout .`, `restore .`, `switch -f`, `stash clear`, `--no-verify`). Opt into protecting `main`/`master` per repo with `git config guard.protectMain true`.
2. **`prompt_secret_guard.py`** (`UserPromptSubmit`): catches live-looking API keys, tokens, DB passwords, and private keys before your prompt reaches the model or transcript. Append `#allow-secret` to override for fake/test tokens.

The git guard is a seat belt for commands an agent types directly, not a sandbox. It does not see through git aliases, shell variables, scripts, `eval`/`xargs`, `if`/`for` blocks, `python -c`, or edits made inside `.git/`.

## How to Enable in Claude Code

Copy the scripts somewhere stable (e.g. `~/.workflow-lab/hooks/`) and add them to `~/.claude/settings.json`:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash|PowerShell",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ~/.workflow-lab/hooks/git_guard.py"
          }
        ]
      }
    ],
    "UserPromptSubmit": [
      {
        "hooks": [
          {
            "type": "command",
            "command": "python3 ~/.workflow-lab/hooks/prompt_secret_guard.py"
          }
        ]
      }
    ]
  }
}
```

On Windows, replace `python3` with `python` and `~/.workflow-lab/hooks/...` with `%USERPROFILE%\\.workflow-lab\\hooks\\...`.
