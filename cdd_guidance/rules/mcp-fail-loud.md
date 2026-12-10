---
description: "When a slash command or workflow names an MCP tool, call MCP only; if MCP fails, stop and report — no shell workaround; a failed node tool is reported, then its change is made by hand from the guidance"
alwaysApply: true
---

# MCP fail loud

Slash commands, skills, and `@agent_instructions` that say **Use MCP tool:** or name a tool such as `ticket.activate`, `sessions.switch`, or `repo.push_commit` require the **CDD MCP host**. Run that MCP call from the agent integration.

When the MCP call errors, times out, returns invalid parameters, or the tool is missing from the catalog, **stop**. Tell the user what failed (tool name, error text, and whether the MCP host looks running). Ask them to fix MCP — reload Cursor, restart the **cdd** server, re-run `python scripts/install.py`, check `.cursor/diagnostics.json` — before retrying.

**Do not** substitute Shell, `python -c`, `ToolsetReference.parsed(...).made()`, or `scripts/*.py` to complete the same step unless the deployed instructions explicitly say that path is the only entry (for example **`/install`** and **`/clean`**, which are `@agent_tool` without MCP).

Shell invoke tails on deployed markdown apply only to operations that are **not** on MCP. They are not a backup when MCP breaks.

Matching a problem by hiding it behind a shell path leaves MCP broken for the next turn and trains the wrong habit. Fail loud so the integration gets fixed.

## Node tools: warn, then edit by hand

A node tool writes one node of a practice's content, such as `epic.new_story`, `story.rename`, `scenario.new_step`, `domain-class.new_member`, `screen.rename` or `graph.batch`. When one fails, refuses, is missing, or answers `still_running` for more than a few minutes, report it in the chat first, with the tool name and its error, so the tool gets fixed. Then make the same change by hand, following the practice's guidance and templates for that fidelity, in every format the tool would have written (the markdown and the drawio both, for a story map), and validate the result against the fidelity's rules. The work goes on while the tool is broken, and the warning makes sure the failure is still seen and fixed. A shell script or `python -c` is still never the substitute: the hand edit follows the guidance, so it keeps the practice's rules.
