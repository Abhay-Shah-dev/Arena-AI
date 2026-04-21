"""High-level memory API used by Arena's chat loop."""
from __future__ import annotations
from typing import Any
from .db import MemoryDB


class MemoryManager:
    """Wraps MemoryDB and builds LLM-ready context."""

    def __init__(self, db: MemoryDB | None = None, history_window: int = 12):
        self.db = db or MemoryDB()
        self.history_window = history_window
        self.conversation_id = (
            self.db.latest_conversation_id() or self.db.new_conversation()
        )

    # ---- session control ----
    def start_new_session(self, title: str | None = None) -> int:
        self.conversation_id = self.db.new_conversation(title)
        return self.conversation_id

    # ---- chat I/O ----
    def remember_user(self, text: str, lang: str | None = None) -> None:
        self.db.add_message(self.conversation_id, "user", text, lang)

    def remember_assistant(self, text: str, lang: str | None = None) -> None:
        self.db.add_message(self.conversation_id, "assistant", text, lang)

    def build_context(self, system_prompt: str) -> list[dict[str, str]]:
        """Return a messages list ready to send to an LLM (Ollama / OpenAI shape)."""
        prefs = self.db.all_prefs()
        pref_block = ""
        if prefs:
            lines = [f"- {k}: {v}" for k, v in prefs.items()]
            pref_block = "\n\nKnown user preferences:\n" + "\n".join(lines)

        messages: list[dict[str, str]] = [
            {"role": "system", "content": system_prompt + pref_block}
        ]
        for m in self.db.recent_messages(self.conversation_id, self.history_window):
            messages.append({"role": m["role"], "content": m["content"]})
        return messages

    # ---- preferences / facts passthrough ----
    def set_preference(self, key: str, value: Any) -> None:
        self.db.set_pref(key, value)

    def get_preference(self, key: str, default: Any = None) -> Any:
        return self.db.get_pref(key, default)

    def remember_fact(self, topic: str, content: str) -> int:
        return self.db.add_fact(topic, content)

    def recall(self, query: str, limit: int = 5) -> list[dict[str, Any]]:
        return self.db.search_messages(query, limit)
