# Show File Explorer And Content Viewer As Panes > Show the node chosen in the File Explorer's graph list

Walked by the AI, 2026-12-19, live app at 5dc622551. Given: the File Explorer in its Graph view, opened from its roots (stories > Story Map > Interact With Generated Content Using Guidance Panel > Arrange Panes > Choose Panes To Show > Toggle Pane On Or Off); the Content Viewer on beside it.

First walk, with the Knowledge Graph as the Parent and the File Explorer as a Child, as the person keeps them:

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| When the Person presses the scenario *Turn a pane off from its title* there | story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/show-every-ui-as-a-pane/show_every_ui_as_a_pane_story.test.md:201 | then-content-viewer-did-not-follow.jpg | done | The File Explorer marks the scenario. |
| Then the Content Viewer shows it as it shows the same scenario pressed in the Knowledge Graph app | :202 | then-content-viewer-did-not-follow.jpg | fails | The Content Viewer kept the screen *Guidance page* the Knowledge Graph had chosen, after 7 s. |
| And both trees mark it as the one chosen | :203 | then-content-viewer-did-not-follow.jpg | fails | The Knowledge Graph did not mark it. |

Which is wrong: the scenario. A Child pane drives no other pane: only the Parent's choice is followed (`harness/windows` *Windows.since*), as the person set on 2026-12-16 ("Parent drives the others, Child follows the parent"), and *A synced pane moves the parent and every other synced pane* of Drive Child Windows From A Parent is marked Intended, not built. The scenario's Given did not say which pane is the Parent. Corrected with `step.rename`: *Given the File Explorer pane is the Parent and lists the session's graph, and the Content Viewer is on beside it*. Discrepancy raised with the lead.

Walked again with the File Explorer made the Parent (its sync toggle pressed Child, Off, Parent; the Knowledge Graph then showed Child):

| Step | Place | Screenshot | Verdict | Reason |
|---|---|---|---|---|
| Given the File Explorer pane is the Parent and lists the session's graph, and the Content Viewer is on beside it | :200 | and-both-trees-mark-it.jpg | done | File Explorer Parent, Graph view open to Toggle Pane On Or Off; Knowledge Graph and Content Viewer Child. |
| When the Person presses the scenario *Keep a pane whose UI the page does not have yet off* there | :201 | and-both-trees-mark-it.jpg | done | Pressed in the File Explorer's graph list. |
| Then the Content Viewer shows it as it shows the same scenario pressed in the Knowledge Graph app | :202 | then-content-viewer-shows-scenario-fe-parent.png | meets | Its heading, choose_panes_to_show_story.test.md, Edit, Whole file, the story test's link, its rule chips, Rendered / Source and its lines rendered: the same parts as show-the-node-chosen-in-the-knowledge-graph-app/then-content-viewer-shows-scenario.png. |
| And both trees mark it as the one chosen | :203 | and-both-trees-mark-it.jpg | meets | Marked in the File Explorer's graph list and in the Knowledge Graph. |

Put back: Knowledge Graph Parent (its toggle pressed Child, Off, Parent), File Explorer and Content Viewer Child, the File Explorer in its Folders view.
