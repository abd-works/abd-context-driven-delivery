---
name: write-handoff
description: >-
  Write a handoff into this session's work folder, .sessions/{session}/handoff-{timestamp}.md in its ticket's worktree when it has one, else in the main checkout (.sessions/main/ for the main session).
---

Write a handoff into this session's work folder, .sessions/{session}/handoff-{timestamp}.md in its ticket's worktree when it has one, else in the main checkout (.sessions/main/ for the main session).
The calling chat's prompt queue, when it holds cards, is saved beside it without being asked, as handoff-{timestamp}.prompt-queue.json, so a chat that opens this session takes the queue up exactly.
Returns the absolute path of the written file.
paths: a file, a list of files, or a folder. Pass paths. This action reads them locally. Do not pass the handoff body in content.
content: in-process text. Leave this empty on an MCP call.

Use MCP tool: `session.write_handoff(session: 'str', content: 'str' = '', paths: 'list[str] | str | None' = None)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
