---
description: "Append a correction or audit note to this session's log (slash ``/append-log``)."
---

Append a correction or audit note to this session's log (slash ``/append-log``).

**Agent steps:** name the session by its session.json in ``session`` (ask ``sessions.current`` when the user
names none); resolve ``loop`` (argument or latest loop with entries — use ``read_loop`` to inspect); capture
conversation id, transcript JSONL path, and line range for this turn; write a short ``note`` (what changed,
``paths``, cross-refs to earlier ``session.log`` lines); call MCP ``session.append_log`` with those fields.

Omit ``loop`` to target the latest loop with log lines. Pass ``conversation_id``,
``transcript_path``, and ``transcript_lines`` on the call so the note points at this chat.
Do not edit ``session.log`` by hand.

**Session artifacts:** write large or temporary outputs (MCP ``graph_return_nodes`` JSON, diagnostics dumps,
probe results) under the session's work folder (``.sessions/{name}/``, in its ticket's worktree when it has one),
not only under Cursor
``.cursor/projects/.../agent-tools``. Reference those files in ``paths`` on this call.

Use MCP tool: `session.append_log(session: 'str', note: 'str' = '', loop: 'int | None' = None, paths: 'list[str] | None' = None)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
