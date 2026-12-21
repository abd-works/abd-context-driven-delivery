---
name: debug-session
description: >-
  Debug what went wrong in this session: capture as much context as can be found, always log it as a defect on GitHub, then fix it or leave it logged for a person or an agent to fix.
---

Debug what went wrong in this session: capture as much context as can be found, always log it as a defect on GitHub, then fix it or leave it logged for a person or an agent to fix. The chat bar's debug button starts this with no choice; its Fix buttons start it with {{choice}} set to fix and {{details}} naming the failure. Pass the same session argument to every session tool this calls.

Use MCP tool: `session.debug_session(choice: 'str' = '', details: 'str' = '')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
