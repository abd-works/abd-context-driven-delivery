# Check guidance panel app against CDD tool pattern

The person, 2026-12-18: "if you are satying guidance panel does not follow the arcghiecteu i woludlnmt be suproiese put the analuysis and potential refoasctor onthe backlog".

Seen while writing the CDD tool pattern's worked example (cdd_guidance/patterns/cdd_tool/cdd_tool.md), not yet analysed:

- panel/apps/guidance_panel holds app classes with state and logic of their own: GuidancePanel (guidance-panel.ts, 166 lines: which session is open, the read under way, retries) and the selection follower (selection-followed.ts, 141 lines).
- 13 of the app's files, tests left out, import generated files directly (`@cdd/space/session/session` in 9, also kanban/ticket, harness/graph/graph, harness/panes/pane, harness/chat/chat, session/fix-sending).
- No file of the app uses the generated session view (SessionViewGenerated, useSession); the app draws the session with its own GuidancePanelView.

Analysis: sort each file of the app into page and pane layout (stays in the app), UI logic several apps need (one hand-written sub-type of the generated view or client, beside the domain class), and logic the generated view or client already has (deleted). Say which rules of the CDD tool pattern each file breaks.

Then, if the analysis shows it: the refactor, failing page tests first, no old name kept.
