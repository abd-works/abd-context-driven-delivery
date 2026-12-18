"""Search every prompt queue and the Backlog for words naming a failure group. Read only.

Usage: python coverage.py "term one" "term two" ...
Queues read: the graph-fixes session queues in both checkouts, every chat's queue under
~/.claude/cdd-chats, and every session's latest-prompt-queue.json in the main checkout.
"""
import json
import sys
from pathlib import Path

HOME_CHATS = Path.home() / ".claude" / "cdd-chats"
MAIN = Path(r"C:\dev\abd-context-driven-delivery")
WORKTREE = Path(r"C:\dev\abd-cdd-graph-fixes")
BACKLOG = MAIN / ".sessions" / "_backlog"

queues = [WORKTREE / ".sessions" / "graph-fixes" / "latest-prompt-queue.json"]
queues += sorted((MAIN / ".sessions").glob("*/latest-prompt-queue.json"))
queues += sorted(HOME_CHATS.glob("*/prompt-queue.json"))

cards, seen = [], set()
for queue in queues:
    try:
        data = json.loads(queue.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        continue
    for card in data.get("prompts", []):
        if card["id"] in seen:
            continue
        seen.add(card["id"])
        text = card.get("text", "") + " " + json.dumps(card.get("steps", ""))
        cards.append((card["id"], bool(card.get("is_done")), text.lower()))

items = [(f.name, f.read_text(encoding="utf-8", errors="replace").lower()) for f in BACKLOG.rglob("*.md")]

print(f"{len(cards)} cards on {len(queues)} queues; {len(items)} Backlog files")
for term in sys.argv[1:]:
    t = term.lower()
    open_cards = [cid for cid, done, text in cards if t in text and not done]
    done_cards = [cid for cid, done, text in cards if t in text and done]
    backlog = [name for name, text in items if t in text]
    print(f"{term!r}: open {open_cards[:6]} | done {done_cards[:4]} | backlog {backlog[:4]}")
