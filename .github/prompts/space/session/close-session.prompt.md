---
description: 'Close this work session: when it is the open session of the calling chat, main becomes the open one.'
---

Close this work session: when it is the open session of the calling chat, main becomes the open one.

``session`` is the session's session.json; ask ``sessions.current`` for it when the user names no session.
Main, the default session, stays open, so closing it is refused with MainStaysOpenError.

Use MCP tool: `session.close(session: 'str')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
