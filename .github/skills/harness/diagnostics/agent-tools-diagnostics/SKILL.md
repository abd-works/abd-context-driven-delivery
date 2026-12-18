---
name: agent-tools-diagnostics
description: >-
  Probe space, harness, and tools MCP tools through the live host; append results under ``agent_tools`` in ``diagnostics.json``.
---

Probe space, harness, and tools MCP tools through the live host; append results under ``agent_tools`` in ``diagnostics.json``.

guidance: optional slugs when a harness tool needs ``guidance`` probe arguments. Practices, patterns, builders, and ``harness.guidance`` / ``harness.guidance_actions`` base toolsets are out of scope — use ``/guidance-diagnostics`` for those.

All probes use the live CDD MCP host already loaded in the IDE. Diagnostics do not run git clean/switch on the repo (avoids lock hangs). Light invoke uses ``_cdd-diagnostic-probe`` args where needed. It pings and does not call ``repo.push_commit`` (git), ``app.install`` (npm install and build), ``chats.open`` (opens the Claude app), or ``installer.install`` and ``installer.clean`` (use the ``/install`` and ``/clean`` shell commands); it leaves the ``session.``, ``sessions.``, ``graph.``, ``partition.``, ``catalog.``, and ``repo.`` tools to the heavy phase or skips them as mutating. Heavy session/graph uses ``cdd-diagnostic``. Progress on stderr: ``[agent-tools] phase tool: detail``. Slash or MCP ``agent-tools-diagnostics.agent_tools_diagnostics``. Read ``diagnostics.json`` in the IDE folder the install wrote (such as ``.claude/`` or ``.cursor/``) → ``agent_tools``.

Use MCP tool: `agent-tools-diagnostics.agent_tools_diagnostics(guidance: 'list[str] | None' = None)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
