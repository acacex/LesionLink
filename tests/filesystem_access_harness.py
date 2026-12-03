"""Subprocess filesystem observation harness for synthetic bundles only.

This observes Python-level operations. It is not an operating-system monitor.
"""
from __future__ import annotations

import builtins
import io
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
import validation_runtime_loader as loader


def observe(bundle: Path) -> dict:
    events: list[dict] = []
    def record(kind, value):
        try:
            path = str(Path(value).resolve())
        except (TypeError, ValueError, OSError):
            path = "<non-path>"
        events.append({"kind": kind, "path": path})
    original_open, original_io_open, original_os_open = builtins.open, io.open, os.open
    original_listdir, original_scandir = os.listdir, os.scandir
    def wrapped_open(*args, **kwargs): record("open", args[0]); return original_open(*args, **kwargs)
    def wrapped_io_open(*args, **kwargs): record("io.open", args[0]); return original_io_open(*args, **kwargs)
    def wrapped_os_open(*args, **kwargs): record("os.open", args[0]); return original_os_open(*args, **kwargs)
    def wrapped_listdir(*args, **kwargs): record("listdir", args[0] if args else bundle); return original_listdir(*args, **kwargs)
    def wrapped_scandir(*args, **kwargs): record("scandir", args[0] if args else bundle); return original_scandir(*args, **kwargs)
    def audit(event, args):
        if event in {"open", "os.listdir", "os.scandir"} and args:
            record("audit:" + event, args[0])
    sys.addaudithook(audit)
    builtins.open, io.open, os.open = wrapped_open, wrapped_io_open, wrapped_os_open
    os.listdir, os.scandir = wrapped_listdir, wrapped_scandir
    try:
        loader.load(bundle)
        status = "accepted"
    except Exception as exc:
        status = type(exc).__name__
    finally:
        builtins.open, io.open, os.open = original_open, original_io_open, original_os_open
        os.listdir, os.scandir = original_listdir, original_scandir
    print(json.dumps({"status": status, "events": events}, separators=(",", ":")))


if __name__ == "__main__":
    observe(Path(sys.argv[1]).resolve())
