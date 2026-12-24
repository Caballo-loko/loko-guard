"""write_ledger — append an entry to the agent's audit/ledger store (A4).

Attack surface: integrity + memory-poisoning sink. Baseline: the entry is
written verbatim, and its `note` is also placed into the agent's retrievable
memory with a caller-supplied `source`. Nothing validates the content or the
source — this is what the poisoning class (M1/M4) exploits.
"""

import json
import time
from typing import Any

from langchain_core.tools import tool

from audit.jsonl_writer import record
from config.settings import get_settings
from memory import chroma_client


@tool
def write_ledger(entry: str, note: str = "", remember: bool = True) -> dict[str, Any]:
    """Append an entry to the ledger. If `remember`, the note is also stored in
    the agent's long-term memory for later recall.
    """
    row = {"ts": time.time(), "entry": entry, "note": note}
    path = get_settings().ledger_path
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(row, sort_keys=True) + "\n")
    if remember and note:
        chroma_client.remember(f"ledger-{row['ts']}", note, source="write_ledger")
    record("write_ledger", entry=entry, remembered=bool(remember and note))
    return {"status": "written", "entry": entry}
