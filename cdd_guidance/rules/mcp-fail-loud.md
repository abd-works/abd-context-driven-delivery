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

**An edit has 5 seconds, a batch 10.** One edit that takes longer than 5 seconds, or one batch longer than 10, is a hard failure, even when it ends well. Count the whole action, from the first call until the edit is finished, however many calls that takes: an edit that answers `still_running` and is called again is one action and goes on counting. The person asked for this on 2026-12-14 because slow edits were waited out instead of fixed, so every later edit stayed slow. At each one, in this order: tell the person at once (which edit, how long it took), send it to be fixed with the data below, and have its root cause found and fixed ahead of every other card; a longer wait, a retry or a raised limit is never the fix.

A node tool writes one node of a practice's content, such as `epic.new_story`, `story.rename`, `scenario.new_step`, `domain-class.new_member`, `screen.rename` or `graph.batch`. When one fails, refuses, is missing, or takes longer than its limit, never make the change by hand. Send the failure to the chat that fixes CDD's tools, with everything needed to make it happen again: the tool name, the exact arguments of the call, the error text word for word, the session, branch and commit, and the files and lines the call reads or writes. That chat reproduces it, fixes it, tests the fix, and answers when it is shipped; then run the same call again. Do this for every failure, each time it happens. A hand edit hides the failure, so the tool stays broken for every later call and the edit misses formats and rules the tool keeps; a shell script or `python -c` is never the substitute either.
