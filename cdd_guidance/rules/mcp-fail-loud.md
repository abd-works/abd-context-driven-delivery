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

**A call that takes 10 seconds or more, or never ends, is a failure**, even when it ends well, because it stops somebody's work. Two kinds are left out: a call that is slow only just after the server started or on the first read of a repository, which comes once, and one whose tool says its ordinary work takes minutes, such as a check of the whole repository, which is held to 10 minutes; a call that waits 10 seconds behind such work is still a failure. A shorter call over its speed target is only logged: make no card, send no message and go on, because small overruns reported one by one hold back the big problems. Each size of edit, and each refresh and check of written files, has a speed target, kept in one place: the Then step of the scenario that shows it, where the Performance overlay reads it and reports a miss as a violation. The scenarios are under three stories of CDD's own story map, in the abd-context-driven-delivery repository, each linked there to its scenarios file: *Keep Node Edit In Change Log* (one edit, and batches by size; split a batch larger than the largest there), *Refresh Graph After Generate* (refreshing one written file, several, and the story map) and *Edit And Validate Stories Nodes* (checking the same). The figures measured for them are in that repository's `.context/measured-facts/`.

The target covers the change log, the source file and the graph, because every CDD tool and screen reads from those. Drawings and other rendered documents have no target and are written in the background, because nothing waits for them; one that fails is still told to the person, or the drawing stays wrong with nobody knowing. Code files are the exception: tests and editors open them directly and never see the log, so a code file is written before its tests run or anything opens it.

Count CDD's own working time for the whole action, over every call it takes: an edit that answers `still_running` and is called again is one action. Leave out the time the agent spends thinking between calls, because that says nothing about the tool. At each action of 10 seconds or more, tell the person which one and how long it took, and put its cause, with the data below, on the one open card about slow calls, which `queue.show` lists with `(about slow-calls)`, or on a new card when there is none, made with `about: slow-calls` so that the cdd server and every later chat find it; a longer wait, a retry or a raised target is never the fix.

A node tool writes one node of a practice's content, such as `epic.new_story`, `story.rename`, `scenario.new_step`, `domain-class.new_member`, `screen.rename` or `graph.batch`. When one fails, refuses, is missing, or takes 10 seconds or more, never make the change by hand. Send the failure to the chat that fixes CDD's tools, with everything needed to make it happen again: the tool name, the exact arguments of the call, the error text word for word, the session, branch and commit, and the files and lines the call reads or writes. That chat reproduces it, fixes it, tests the fix, and answers when it is shipped; then run the same call again. Do this for every failure, each time it happens. A hand edit hides the failure, so the tool stays broken for every later call and the edit misses formats and rules the tool keeps; a shell script or `python -c` is never the substitute either.
