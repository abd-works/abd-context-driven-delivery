# Show File Explorer And Content Viewer As Panes > Choose one format at a time while another pane is the parent

Walked by the AI, 2026-12-19, 5dc622551, twice. Given: Specification and Implementation, Session files, the Knowledge Graph the parent, markdown alone chosen. Restored after.

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Then the panel shows code chosen and markdown no longer chosen | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:132 | then-code-only-listed.jpg | meets | markdown Off, code Master. |
| And the File Explorer lists the session's code files only | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:133 | then-code-only-listed.jpg | meets | Before: md 244, html 19, json 1. After: py 1424, ts 452, tsx 169, js 48, html 19; no md. |

Observed: the Knowledge Graph's tree still showed the story map's nodes with code alone chosen (observed-first-press-code-master.jpg, first walk); the Knowledge Graph stories (card 209ef154450c) decide whether formats narrow its tree. html files are listed under both groups.
