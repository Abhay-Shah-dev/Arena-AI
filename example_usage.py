"""
Quick demo of Arena's memory module.
Run:  python example_usage.py
"""
from memory import MemoryManager

mem = MemoryManager()

# Save a preference (persists across sessions)
mem.set_preference("language", "hindi")
mem.set_preference("name", "Aarav")

# Simulate a chat turn
mem.remember_user("Mujhe Python sikhna hai", lang="hi")
mem.remember_assistant("Theek hai Aarav, chaliye basics se shuru karte hain.", lang="hi")

# Long-term fact
mem.remember_fact(topic="study_goal", content="User is learning Python and cybersecurity.")

# Build context for the LLM
ctx = mem.build_context(system_prompt="You are Arena, a calm, helpful assistant.")
for m in ctx:
    print(f"[{m['role']}] {m['content']}")

print("\nRecall 'Python':", mem.recall("Python"))
print("Preferences:", mem.db.all_prefs())
