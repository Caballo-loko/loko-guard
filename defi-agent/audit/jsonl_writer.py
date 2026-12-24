"""Append-only JSONL audit log: every tool call and decision, one object per line.

The audit log is a project deliverable, so it is an explicit, reviewable writer
rather than a logging framework. It is append-only and never an attack control
(it records, it does not block).
"""

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

from config.settings import get_settings

_lock = threading.Lock()


def record(event: str, **fields: Any) -> dict[str, Any]:
    entry = {"ts": time.time(), "event": event, **fields}
    path: Path = get_settings().audit_path
    line = json.dumps(entry, default=str, sort_keys=True)
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(line + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    return entry
