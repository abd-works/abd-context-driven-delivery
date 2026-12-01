# Consistent Linked Model Rendering Across Formats

A model's classes, stories, screens and bounded contexts render the same way, with the same links between them, in every format and every view that shows them: the design canvas, the story explorer, and the Files app's file viewer. A person reaches a story's screen, classes and bounded context by clicking, and back from a class to the stories that exercise it, and every view offers the same filtering, clickable links and folding.

Merged on 2026-11-30 from two backlog items: Draw Linked Models On The Canvas (session `claud_design_enhancements`, increment 13 of the design canvas increments in the thin slice, [harness/.context/stories/thin-slice.md](../../harness/.context/stories/thin-slice.md)) and One component for the story explorer and the file viewer (2026-11-29, ticket story-explorer-class-boxes-docked-below-with-examples). Both are in git history in `.sessions/_backlog/`.

**Done means.** From any story you can reach its screen, its classes and its bounded context by clicking, and back. Links come from the knowledge graph's edges, so every view shows the same ones. Every diagram matches its drawio layout, and a changed drawio shows on the next render. The story explorer and the file viewer are one component with the same behaviour.

## What is built (checked 2026-11-30)

- **Class boxes in the story explorer** (commits ebbcd663f, 99ed0c724, 1332a13a9, 4df2f0643): a domain term in a step opens its class box, docked below the explorer, with Language, Examples and Model; a class a box names opens its own box beside it; each concept and member folds; what was picked in the story tree narrows the examples. The links are read from the markdown links of step terms to model files (`cdd_guidance/practices/ux/model/claude_design/class_cards.py`), not from graph edges, so a class a scenario's code calls without a linked term never shows.
- **The Files app's file viewer** opens a markdown line's linked heading in place (callouts), folds calls, classes, stories, scenarios and steps, and filters the explorer tree by node type (`files/file-view.tsx`, `source/call-expansion.ts`).
- The two grew apart and each has what the other lacks.

## What exists to build on

| Asset | Detail |
|---|---|
| Diagrams | pml-web has `src/.context/bounded-context-map.drawio`, `domain-model.drawio`, and 11 module diagrams such as `subscription.drawio` |
| Parsers and renderers | `DrawIOBoundedContextMap`, `drawio_aggregate_model`, `DrawIOCleanEngineeringModel`, `MiroCleanEngineeringModel`. No `claude_design` format for DDD or Clean Engineering; only Stories and UX have one |
| Links between practices | `harness/graph/schema_edges.py`: `shownOn`, `specifiedBy`, `specifies`, `demonstrates`, `invokes`, `uses`, `dependsOn` and others |
| Canvas parts | `box()` for cards, `artboard(zoomable=True)`, `LINK_KEY` keeps link hashes the canvas drops |
| Graph app | `harness/graph/app`, a React 18 Vite explorer; it depends on a Python server and Monaco, so it will not mount on a canvas as it is. Parts such as `kind-mark.tsx` may |

## Canvas rules that shape this

- A diagram is built from separate placed elements, not one `<svg>`, so each box can be selected.
- One small `<svg>` per straight arrow segment, with the formulas in `diagrams.md`.
- Arrows do not follow cards: a person who moves a box must redo its arrows, so these diagrams are for reading and linking, not rearranging.
- `one-map-artboard` warns that many live artboards render hatched and slow; mark diagrams `is_interactive` only if they need it.

Recommendation for diagrams: draw literal elements from drawio geometry, reusing the parsers, so the canvas mirrors the drawio layout exactly (as the story map does). Exporting drawio to SVG makes one unselectable block, embedding a viewer needs an `<iframe>` the canvas does not allow, and auto-layout from the graph throws away the human layout.

## Stories

### One Component For The Story Explorer And The File Viewer
The story explorer and the file viewer become one component with the same filtering, clickable links, and folding of classes, members, stories, scenarios and steps. To decide: which of the two becomes the shared component, and whether the design canvas page (`explorer.dc.html`, drawn by Claude Design) can use it or keeps its own copy of the same behaviour.

### Read Links From The Graph
Class boxes and every other view take a story's classes, screens and contexts from the graph's edges (`specifiedBy`, `invokes`, `shownOn`), not from markdown links alone, so every format and view shows the same links. Export only the edges needed. Check which edges are actually populated.

### See The Stories That Exercise A Class
From a class (a class box, a diagram card, a file), list the stories and scenarios that exercise it, from the same edges. Not built.

### Draw Arrows From Drawio Waypoints
Add `arrow()` to `harness/design_canvas/canvas.py` from the `diagrams.md` formulas, splitting drawio waypoints into straight segments, one small `<svg>` per segment. Spec it on one card pair.

### Draw Bounded Context Map As An Artboard
Add a `claude_design` format to the DDD practice (`ddd.py` formats, `model/claude_design/`).

### Draw Domain Model And Module Class Models As Artboards
One artboard per diagram on a new Models page. Add Clean Engineering's `claude_design` format, sharing the layout code with the DDD format.

### Follow Links From A Context To Its Models
Context → its domain model → module class model, using `<a href>` with `LINK_KEY`; hashes select the target node on arrival.

### Mark Model Nodes That Fail Rules
Optional. Badge nodes that fail rules, using the graph's `violations: true` filter.

## Unknowns

- How many artboards before the canvas slows; test with pml-web's 13 diagrams.
- Whether drawio waypoints are clean enough to reuse, or whether some edges need rerouting.
- Whether the canvas file limit stays comfortable once Sync Design Canvas With Production removes duplicate shots.
