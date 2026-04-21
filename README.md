# Arena — Memory Module (SQLite)

Local, persistent memory for the Arena CLI assistant.

## What it stores
- **conversations / messages** — full chat history per session
- **preferences** — key/value user settings (language, name, etc.)
- **facts** — topical long-term notes Arena should recall

DB location: `~/.arena/memory.db` (auto-created).

## Install
No external deps — uses Python's stdlib `sqlite3`.

```bash
# from your Arena project root
cp -r memory/ your_arena_project/
```

## Use in Arena's chat loop

```python
from memory import MemoryManager

mem = MemoryManager()

# inside your loop:
user_text = input("You > ")
mem.remember_user(user_text)

messages = mem.build_context(
    system_prompt="You are Arena, a calm, helpful bilingual (Hindi/English) assistant."
)
# send `messages` to Ollama / your LLM
reply = call_llm(messages)

mem.remember_assistant(reply)
print("Arena >", reply)
```

## Preferences

```python
mem.set_preference("language", "hindi")
mem.set_preference("admin_mode", False)
lang = mem.get_preference("language", default="english")
```

## Recall past discussions

```python
hits = mem.recall("cybersecurity")
for h in hits:
    print(h["created_at"], h["role"], h["content"])
```

## New session vs continue

By default, `MemoryManager()` resumes the latest conversation.
Start fresh with:

```python
mem.start_new_session(title="Linux automation help")
```

## Schema (auto-created)
- `conversations(id, started_at, title)`
- `messages(id, conversation_id, role, content, created_at, lang)`
- `preferences(key, value, updated_at)`
- `facts(id, topic, content, created_at)`

## Next steps
- Add embeddings (e.g. `sentence-transformers`) for semantic recall instead of LIKE search.
- Add a `summary` column on `conversations` and periodically summarize old messages with the LLM to keep context small.
