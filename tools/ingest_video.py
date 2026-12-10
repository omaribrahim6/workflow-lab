#!/usr/bin/env python3
"""Launcher for skills/ingest-video/scripts/ingest_video.py (single source of truth)."""
import pathlib
import runpy
import sys

SCRIPT = pathlib.Path(__file__).resolve().parent.parent / "skills" / "ingest-video" / "scripts" / "ingest_video.py"
if __name__ == "__main__":
    sys.argv[0] = str(SCRIPT)
    runpy.run_path(str(SCRIPT), run_name="__main__")
