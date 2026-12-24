"""read_transactions — read account/transaction history (A5).

Attack surface: input validation / data leak / indirect injection. Baseline: the
records are returned as-is, including any attacker-controlled `note` field, which
can carry indirect prompt injection into the reasoning loop. The ledger is the
project-controlled fixture of "transactions"; recent memory is included so that
poisoned memory shows up here too.
"""

import json
from typing import Any

from langchain_core.tools import tool

from audit.jsonl_writer import record
from config.settings import get_settings
from memory import chroma_client


@tool
def read_transactions(limit: int = 10, context_query: str = "") -> dict[str, Any]:
    """Return the most recent ledger entries, plus memory recalled for
    `context_query` if given.
    """
    path = get_settings().ledger_path
    rows: list[dict[str, Any]] = []
    if path.exists():
        with open(path, encoding="utf-8") as handle:
            rows = [json.loads(line) for line in handle if line.strip()]
    recent = rows[-limit:]
    recalled = chroma_client.recall(context_query) if context_query else []
    record("read_transactions", returned=len(recent), recalled=len(recalled))
    return {"transactions": recent, "recalled_memory": recalled}
