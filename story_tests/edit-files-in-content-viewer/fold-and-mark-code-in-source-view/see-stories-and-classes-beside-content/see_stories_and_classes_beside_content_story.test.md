---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: See Stories And Classes Beside Content

### Domain terms

- [Content Viewer](../../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview) — the pane that shows the files of the nodes open in it, the selected node's file first, at the node's lines.
- [node callout](../../../../space/session/files/.context/files-model.md#nodecallout) — one edge of the knowledge graph from a node written on a file's lines, labelled by the edge's kind and the node it reaches, which opens that node's lines in place under the line.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, See Stories And Classes Beside Content (partly built, checked 2026-12-06) | Built: the same callouts beside content; missing: stories and classes shown in them is not confirmed |
| `space/session/files/.context/files-model.md`, NodeCallout; `.context/main-sketch.md`, session/files | A callout reaches a node of any practice: a story test step's invokes, a markdown link to a class heading, a story's realizes, a screen's shows |
| `cdd_guidance/practices/ux/.context/ux-model.md`, UxMockupView | The UX graph's shown on, shows and shows steps edges join screens to stories, scenarios and steps |

#### Scenario Outline: The callouts beside a line name the stories and classes its node reaches

*Given* {node} is written on its line of {file}
*And* {node} reaches {reached} by its {edge} edge
*When* the Person opens {file} in the [Content Viewer](../../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview)

```realization
file = fileManager.file({file})
callouts = file.callouts
```

*Then* the line of {node} carries a [node callout](../../../../space/session/files/.context/files-model.md#nodecallout) labelled {edge} {reached}
*And* the callout holds the lines of {reached} as {reached file} holds them now

##### Examples

| example | file | node | edge | reached | reached file |
| --- | --- | --- | --- | --- | --- |
| ++a class beside a story++ | *.context/story-map.md* | the story *Add Book To Cart* | realized by | the operation *Cart.add* of the class *Cart* | *cart.py* |
| ++a class beside a step++ | *add_book_to_cart_story.test.md* | the step *the Person adds a book to the cart*, which links the term *Cart* | links | the class *Cart* | the heading *Cart* of *class-model.md* |
| ++an operation beside a code step++ | Delete Ticket's Python shared story test | the When that deletes the ticket | invokes | the operation *Ticket.delete* of the class *Ticket* | *space/kanban/ticket.py* |
| ++a story beside a screen++ | the UX map | the screen *Cart* | shows | the story *Add Book To Cart* | *.context/story-map.md* |
