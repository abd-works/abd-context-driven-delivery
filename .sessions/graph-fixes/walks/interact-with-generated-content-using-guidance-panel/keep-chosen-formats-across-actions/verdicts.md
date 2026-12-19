# Filter All UIs By Format > Keep Chosen Formats Across Actions

Walked by the AI, 2026-12-19, on the live app at 6173 (live checkout at 21ceb684d), session graph-fixes, in a tab of its own. Scenarios: the story's section of story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-format/filter_all_uis_by_format_story.test.md.

The band's action switch is on the chat bar in the desktop app, not on the guidance page. The chat bar runs, for the action it shows, the command the guidance selection holds for that action (`commands` in every answer of the session's toggle-guidance). So the When was walked by reading, after each press in the panel, the command the selection answered for each action. Each chip's state is read from its title (Off, On, Master, Master at a stage).

At the start no pane of this new tab showed Parent (all three Child), and the panes' layout names no parent, so two formats can be chosen together without making the File Explorer the parent.

| Scenario | Step | Screenshot | Seen | Verdict |
|---|---|---|---|---|
| The picked formats stay picked when the action changes | Given the diagram, markdown and code formats picked: Discovery turned on beside Implementation, then diagram and code pressed | picked-diagram-markdown-code.jpg | diagram "Master at Discovery", markdown "On", code "Master at Implementation"; the answer (version 314) has all three chosen | given holds |
| | When the action switched from generate to render, sketch, iterate and document; Then the three stay picked and each action writes them | picked-diagram-markdown-code.jpg | One selection serves every action: the chips do not change with the action, and the commands of generate, render, sketch, iterate and document each end in format=drawio,claude_artifact,markdown,python,typescript,javascript (diagram, markdown and code) | MEETS, for all four examples |
| Turning a format off applies to every later action | When code turned off in the panel | code-off-diagram-markdown-left.png | code from "Master at Implementation" took two presses to reach Off (Master, then Off): a chip goes Off, On, Master in turn, as Toggle Formats says. Answer version 316: diagram Master, markdown On, code Off | when done |
| | Then generate, render, sketch, iterate and document write diagram and markdown only | code-off-diagram-markdown-left.png | each of the five commands ends in format=drawio,claude_artifact,markdown; partition and validate name no format, as before | MEETS |

Not on the page: the band's action switch itself (the chat bar's). The e2e spec reads the command for each action from the toggle-guidance answer, as the chat bar does.

Seen on the way, not this story's: the commands name ddd-bounded-context and ddd-tactics because DDD was on in the session at that moment. It showed off when the tab opened; another Refactor robot turned it on in its own tab while checking the deployed TreesKept (the lead, 2026-12-19), and later off again.

Left by this walk: turning code off from "Master at Implementation" made diagram, "Master at Discovery" before, the master at every stage ("Master"). Whether a master set at one stage should spread to every stage when another stage's master is set off is said by no scenario: see show-only-chosen-formats-in-every-open-ui/verdicts.md.
