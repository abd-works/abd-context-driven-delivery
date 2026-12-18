---
description: "Merge the latest release (origin's newest v* tag, not the tip of main) and reinstall CDD on it, restarting every server, so this chat and the apps run the latest released code."
---

Merge the latest release (origin's newest v* tag, not the tip of main) and reinstall CDD on it, restarting every
server, so this chat and the apps run the latest released code.

Before you run it, put these seven steps in your task list (in Claude Code, the plan the app shows under your message) and write them in the chat as a checklist:

1. Fetch origin's tags and merge the latest release into this checkout. A fetch or merge that fails or conflicts, or an origin with no release tag, stops here, before anything is stopped: tell the person and wait.
2. Stop every app's server.
3. Restart the cdd server on this checkout's commit: its lane (stable from main, dev from a ticket's worktree) serves the release just merged, and the chats point at that lane, so the chat bar's version shows it.
4. Install every toolset: skills, commands, rules, MCP, and hooks, then start again the app servers step 2 stopped, on the code just installed, so a board the person has open comes back. This is the long step, about a minute.
5. Ping the cdd server.
6. Reconnect this chat: when the cdd server reads failed, reconnect it, or ask the person to run ``/reload-plugins``.
7. Read ``diagnostics.json`` in the install folder (latest ``diagnose_install`` report) and paste the summary: color, channel deltas, cdd server.

Run the command in the background and watch its output as it runs, rather than waiting for it to end, so the person sees each step finish as it happens. The script writes ``▶ n/7 <step>`` as a step starts and ``✓ n/7 <step>: <result>`` as it is done. On each ``✓`` line, mark that step done in your task list and write the same line in the chat; on a ``✗ n/7`` line, write it, stop, and follow "When install fails" in ``harness/installation/installer.md``. Steps 6 and 7 are yours: mark and write each the same way once you have done it.

Other chats share the cdd server, so message their sessions before you run it.

Run from the repository root with the Shell tool:

```text
C:/dev/abd-context-driven-delivery/.venv/Scripts/python.exe "C:\dev\abd-context-driven-delivery\scripts\install-latest.py"
```

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
