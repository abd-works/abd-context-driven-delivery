# Show File Explorer And Content Viewer As Panes > Show part of a file that renders only whole

Walked by the AI, 2026-12-19, live app at 5dc622551. Given: UX on; in the Knowledge Graph, ux > guidance page > Screen *Guidance page* opened; the Content Viewer on as Child.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| When the Content Viewer shows it (the screen *Guidance page* pressed in the Knowledge Graph) | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:185 | when-screen-pressed.jpg | meets | The Content Viewer headed *Guidance page* with harness/.context/ux/ux.json, Edit and Whole file beside it. |
| Then it shows those lines in the source view, with no Rendered toggle | show_every_ui_as_a_pane_story.test.md:186 | then-json-lines-in-source-view.png | meets | The node's lines of ux.json shown as source, line-numbered, with only Wrap lines above them: no Rendered toggle. |

Observed, for the lead (not this scenario's fault): the graph names only line 32 (`"name": "Guidance page"`) for the screen, where its JSON object runs from line 30 over many lines, so the Content Viewer shows one line. Which lines a UX screen covers in ux.json is the UX reading's choice (Python, layer 2), not the Content Viewer's.
