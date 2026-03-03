"""
Query Memory Service
====================
Maintains per-session conversation history so the LLM can handle
follow-up questions (e.g. "How about last month?" after a prior query).

Each memory entry stores:
    - turn index
    - user's original question
    - generated SQL
    - result summary (column names + row count)
    - timestamp
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional


@dataclass
class MemoryEntry:
    """A single question-answer turn."""
    turn:           int
    question:       str
    sql:            str
    result_summary: str          # e.g. "3 rows, columns: region, total_revenue"
    chart_type:     str = ""
    timestamp:      str = field(default_factory=lambda: datetime.utcnow().isoformat())


class ConversationMemory:
    """
    In-memory conversation store with optional JSON persistence.

    Usage::

        memory = ConversationMemory()
        memory.add("Top products?", "SELECT ...", "5 rows, cols: name, revenue")
        ctx = memory.build_context()   # inject into next LLM prompt
    """

    MAX_CONTEXT_TURNS = 5   # how many recent turns to include in LLM context

    def __init__(self, persist_path: Optional[str] = None):
        """
        Args:
            persist_path: If provided, history is appended to this JSON file.
        """
        self._history: list[MemoryEntry] = []
        self._persist_path = persist_path

    # Public API
    def add(
        self,
        question: str,
        sql: str,
        result_summary: str,
        chart_type: str = "",
    ) -> None:
        """Record a completed turn."""
        entry = MemoryEntry(
            turn=len(self._history) + 1,
            question=question,
            sql=sql,
            result_summary=result_summary,
            chart_type=chart_type,
        )
        self._history.append(entry)
        if self._persist_path:
            self._persist(entry)

    def build_context(self) -> str:
        """
        Build a concise context block for the LLM prompt.
        Includes the last N turns so the model can resolve follow-up references.

        Returns:
            Formatted string ready to inject into a prompt.
        """
        recent = self._history[-self.MAX_CONTEXT_TURNS :]
        if not recent:
            return ""

        lines = ["=== CONVERSATION HISTORY (most recent first) ==="]
        for entry in reversed(recent):
            lines.append(f"\nTurn {entry.turn}:")
            lines.append(f"  User asked : {entry.question}")
            lines.append(f"  SQL used   : {entry.sql}")
            lines.append(f"  Result     : {entry.result_summary}")

        lines.append(
            "\nUse the above history to resolve pronouns like 'it', "
            "'that', 'last time', 'compare with last month', etc."
        )
        return "\n".join(lines)

    def get_history(self) -> list[dict]:
        """Return full history as a list of dicts (for API / UI display)."""
        return [asdict(e) for e in self._history]

    def clear(self) -> None:
        """Reset conversation history."""
        self._history.clear()

    def __len__(self) -> int:
        return len(self._history)

    # Persistence
    def _persist(self, entry: MemoryEntry) -> None:
        """Append one entry to the JSON file."""
        try:
            if os.path.exists(self._persist_path):
                with open(self._persist_path, "r") as f:
                    data = json.load(f)
            else:
                data = []
            data.append(asdict(entry))
            with open(self._persist_path, "w") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass  # persistence failure must not break the main flow


# Module-level singleton (shared across all API requests in a process)
conversation_memory = ConversationMemory()
