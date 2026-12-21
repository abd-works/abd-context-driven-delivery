---
description: "Mark the next loop in this session's log (slash ``/mark-loop``); returns its number."
---

Mark the next loop in this session's log (slash ``/mark-loop``); returns its number.

``session`` is the session's session.json; ask ``sessions.current`` for it when the user names no session.
Pass ``conversation_id``, ``transcript_path``, and ``transcript_lines`` (cumulative JSONL range for this chat)
on the call; the ``--- N`` marker carries that chat's pointer.

Use MCP tool: `session.mark_loop(session: 'str')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
