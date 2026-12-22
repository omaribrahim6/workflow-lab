#!/usr/bin/env python3
"""UserPromptSubmit guard: stops a prompt that contains a live-looking secret
before it reaches the model or transcript.

Add `#allow-secret` anywhere in the prompt to override for fake/revoked/test keys.
"""
import json
import re
import sys

PATTERNS = [
    ("AWS access key", r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    ("GitHub token", r"\b(gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{60,})\b"),
    ("Anthropic key", r"\bsk-ant-[A-Za-z0-9_-]{30,}"),
    ("OpenAI-style key", r"\bsk-(proj-|svcacct-)?[A-Za-z0-9_-]{32,}"),
    ("OpenRouter key", r"\bsk-or-v1-[a-f0-9]{40,}"),
    ("Google API key", r"\bAIza[0-9A-Za-z_-]{35}\b"),
    ("Slack token", r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    ("Stripe live key", r"\b(sk|rk)_live_[A-Za-z0-9]{20,}"),
    ("Vercel token", r"\bvercel_[A-Za-z0-9]{24,}"),
    ("Private key block", r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY"),
    ("Discord bot token", r"\b[MN][A-Za-z\d]{23,25}\.[\w-]{6}\.[\w-]{27,38}\b"),
    ("DB URL with password", r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|rediss?|amqps?)(?:\+[a-z0-9_]+)?://[^\s:/@]*:[^\s@]{6,}@"),
]


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return 0
    prompt = data.get("prompt") or ""
    if "#allow-secret" in prompt:
        return 0
    hits = [name for name, rx in PATTERNS if re.search(rx, prompt)]
    if not hits:
        return 0
    print(json.dumps({
        "decision": "block",
        "reason": (
            "Prompt held back: it looks like it contains a secret ("
            + ", ".join(hits)
            + "). Put it in an env var or secret manager instead. "
            "If it is safe (revoked, fake, test), resend with #allow-secret."
        ),
    }))
    return 0


if __name__ == "__main__":
    sys.exit(main())
