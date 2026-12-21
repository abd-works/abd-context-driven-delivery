---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: See Edge Callouts Beside Node Content

### Domain terms

- [Content Viewer](../../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview) — the pane that shows the files of the nodes open in it, the selected node's file first, at the node's lines.
- [node callout](../../../../space/session/files/.context/files-model.md#nodecallout) — one edge of the knowledge graph from a node written on a file's lines, labelled by the edge's kind and the node it reaches, which opens that node's lines in place under the line.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, See Edge Callouts Beside Node Content (partly built, checked 2026-12-06) | Built: callouts drawn beside a file's content from the session (`panel/apps/guidance_panel/shared/files/file-callouts.spec.ts`); missing: edge callouts as their own kind |
| `space/session/files/.context/files-model.md`, FileGeneratedFromGraph and NodeCallout | One NodeCallout for each edge from a node written on the file's lines, any kind and any practice; its label is the edge's kind; `missing` says what the edge names that is not there |
| `harness/content_viewer/.context/content-viewer-model.md`, NodeCalloutView | Every callout drawn the same way: the edge's kind and the node's name as its label, what is missing said in place |
| `panel/apps/guidance_panel/shared/source/source-callouts.ts` (Built) | While a line's callouts are closed, a mark beside the line and a label after it name what they open |

#### Scenario: Label each edge of a node beside its line

*Given* the story *Add Book To Cart* is written on its line of *.context/story-map.md*
*And* the story has scenarios in *add_book_to_cart_story.test.md*, is realized by the operation *Cart.add*, and is shown on the *Cart* screen
*When* the Person opens *.context/story-map.md* in the [Content Viewer](../../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview)

```realization
file = fileManager.file(".context/story-map.md")
callouts = file.callouts
```

*Then* the story's line carries a mark beside it, its [node callouts](../../../../space/session/files/.context/files-model.md#nodecallout) closed
*And* the labels after the line name each edge by its kind and the node it reaches: scenarios *Add Book To Cart*, realized by *Cart.add*, shown on *Cart*

#### Scenario: Say beside the line what an edge names that is not there

*Given* the story *Add Book To Cart* is written on its line of *.context/story-map.md*
*And* the story is realized by the operation *Cart.remove*, which no file holds
*When* the Person opens *.context/story-map.md* in the [Content Viewer](../../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview)

```realization
file = fileManager.file(".context/story-map.md")
callouts = file.callouts
```

*Then* the story's line carries a [node callout](../../../../space/session/files/.context/files-model.md#nodecallout) labelled realized by *Cart.remove*
*And* it says *Cart.remove* is not there, in place of the operation's lines

#### Scenario: A node with no edges carries no callout

*Given* the story *Browse Books* is written on its line of *.context/story-map.md*
*But* it has no scenarios, realizes nothing and is shown on no screen
*When* the Person opens *.context/story-map.md* in the [Content Viewer](../../../../harness/content_viewer/.context/content-viewer-model.md#contentviewerview)

```realization
file = fileManager.file(".context/story-map.md")
callouts = file.callouts
```

*Then* the line of *Browse Books* carries no mark and no label
