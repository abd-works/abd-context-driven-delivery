# Every View Reads The Knowledge Graph

Every association between nodes, within a practice and across practices, is read from the knowledge graph, never by a view's own parsing; every filter is the same graph query, whatever front end shows it. Branched from knowledge-graph-improvements.

## What the person asked (2026-11-30)

- All associations across nodes, practices and so on use the graph, not custom parsing; filtering the same way.
- Suspected: the story explorer uses bespoke code. Check every rendered form and UI: the board, the story editor, the story explorer, the Files app, the design canvas, the whiteboard, and the rest. Each should always traverse and filter through the knowledge graph. Where the edge it needs does not exist, the edge is created in the graph.
- No content attribute is custom parsed: each is a fact on a node, or a first-class property, in the graph or in the model.
- This ticket does the analysis, and refactors where required.

## Known leads

- Story explorer class boxes read the markdown links of step terms to model files (`cdd_guidance/practices/ux/model/claude_design/class_cards.py`), not graph edges, so a class a scenario's code calls without a linked term never shows (backlog: Consistent Linked Model Rendering Across Formats).
- Filtering from the built graph without rebuilding is the ticket cached-knowledge-graph-that-filters-never-rebuild; this ticket uses that, not duplicates it.

## Done means

- An inventory of every view and render: for each association and attribute it shows, whether it comes from a graph edge or fact, or from its own parsing.
- Each one that parses on its own reads the graph instead, with the missing edge or fact added to the practice's reading and schema.
- One filter, the graph's, behind every view's filtering.
