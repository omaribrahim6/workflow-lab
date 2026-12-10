#!/usr/bin/env python3
"""Launcher for skills/audit-my-ai/scripts/audit_usage.py (single source of truth)."""
import pathlib
import runpy
import sys

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "skills" / "audit-my-ai" / "scripts" / "audit_usage.py"
if __name__ == "__main__":
    sys.argv[0] = str(SCRIPT)
    runpy.run_path(str(SCRIPT), run_name="__main__")
