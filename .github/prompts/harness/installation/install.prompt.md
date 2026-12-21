---
description: 'Install CDD into ``.cursor`` (or ``.claude`` with ``--ide Claude``) — skills, commands, rules, MCP, and hooks.'
---

Install CDD into ``.cursor`` (or ``.claude`` with ``--ide Claude``) — skills, commands, rules, MCP, and hooks. ``replace`` wipes the previous install first.

Installer-only refresh (``/install`` and ``/clean`` without walking the catalog): ``python scripts/install.py --self`` from this repo — not MCP.

Before you run it, write these steps in the chat as a checklist. Then, as each one completes, write ``✓`` and the step in the chat with what the output said for it, so the person follows the install as it goes:

1. Install every toolset: skills, commands, rules, MCP, and hooks (the lines ``installed for <IDE> into <folder>``, which says which project's folder it wrote, and ``mcp: …, cdd plugin: …, board: …``).
2. Check the cdd server runs, moved onto this commit when it ran an older one (``mcp: running (pid …)``, or ``cdd server: …``).
3. Read ``diagnostics.json`` in the install folder (latest ``diagnose_install`` report) and paste the full summary: color, channel deltas, cdd server, hooks registered.

When a step fails, write ``✗`` and the step with its error, stop, and follow "When install fails" in ``harness/installation/installer.md``.

Run from the repository root with the Shell tool:

```text
C:/dev/abd-context-driven-delivery/.venv/Scripts/python.exe "C:\dev\abd-context-driven-delivery\scripts\install.py"
```

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
