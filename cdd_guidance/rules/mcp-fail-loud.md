---
description: "When a slash command or workflow names an MCP tool, call MCP only; if MCP fails, stop and report — no shell workaround; a failed node tool is sent with the exact data to reproduce it to the chat that fixes CDD tools, fixed and retested there, then called again, never done by hand"
alwaysApply: true
---

# MCP fail loud

Slash commands, skills, and `@agent_instructions` that say **Use MCP tool:** or name a tool such as `ticket.activate`, `sessions.switch`, or `repo.push_commit` require the **CDD MCP host**. Run that MCP call from the agent integration.

When the MCP call errors, times out, returns invalid parameters, or the tool is missing from the catalog, **stop**. Tell the user what failed (tool name, error text, and whether the MCP host looks running). Ask them to fix MCP — reload Cursor, restart the **cdd** server, re-run `python scripts/install.py`, check `.cursor/diagnostics.json` — before retrying.

**Do not** substitute Shell, `python -c`, `ToolsetReference.parsed(...).made()`, or `scripts/*.py` to complete the same step unless the deployed instructions explicitly say that path is the only entry (for example **`/install`** and **`/clean`**, which are `@agent_tool` without MCP).

Shell invoke tails on deployed markdown apply only to operations that are **not** on MCP. They are not a backup when MCP breaks.

Matching a problem by hiding it behind a shell path leaves MCP broken for the next turn and trains the wrong habit. Fail loud so the integration gets fixed.

## Node tools: send the failure to be fixed, then try again

**Each edit has a time limit set by its size**, at or below what that size usually took on 2026-12-14, so an edit is never allowed to become slower than it was:

| Work | Limit |
|---|---|
| One edit, or a batch of up to 5 nodes | 1 second |
| A batch of 6 to 20 nodes | 3 seconds |
| A batch of 21 to 50 nodes; split a larger one | 5 seconds |
| Refreshing or checking one written file | 5 seconds each, and 1 more for each further file |
| Refreshing or checking the story map | 10 seconds each |

The limit covers the change log, the source file and the graph, because every CDD tool and screen reads from those. Drawings and other rendered documents have no limit and are written in the background, because nothing waits for them; one that fails is still told to the person, or the drawing stays wrong with nobody knowing. Code files are the exception: tests and editors open them directly and never see the log, so a code file is written before its tests run or anything opens it.

Work that takes longer is a hard failure, even when it ends well. Count CDD's own working time for the whole action, over every call it takes: an edit that answers `still_running` and is called again is one action. Leave out the time the agent spends thinking between calls, because that says nothing about the tool. The person asked for this on 2026-12-14 because slow edits were waited out instead of fixed, so every later edit stayed slow. At each one, in this order: tell the person at once (which edit, how long it took), send it to be fixed with the data below, and have its root cause found and fixed ahead of every other card; a longer wait, a retry or a raised limit is never the fix.

A node tool writes one node of a practice's content, such as `epic.new_story`, `story.rename`, `scenario.new_step`, `domain-class.new_member`, `screen.rename` or `graph.batch`. When one fails, refuses, is missing, or takes longer than its limit, never make the change by hand. Send the failure to the chat that fixes CDD's tools, with everything needed to make it happen again: the tool name, the exact arguments of the call, the error text word for word, the session, branch and commit, and the files and lines the call reads or writes. That chat reproduces it, fixes it, tests the fix, and answers when it is shipped; then run the same call again. Do this for every failure, each time it happens. A hand edit hides the failure, so the tool stays broken for every later call and the edit misses formats and rules the tool keeps; a shell script or `python -c` is never the substitute either.
