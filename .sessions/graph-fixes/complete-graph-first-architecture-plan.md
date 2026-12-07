# Complete Graph-First Architecture — increment plan

Notes from the person's scoping answers of 2026-12-05, kept beside the story map ([complete-graph-first-architecture.md](../../.context/increments/complete-graph-first-architecture.md)), which holds only epics, sub-epics and stories.

**Outcome:** the knowledge graph is the core of generation. A practice is built from one structure, viewed through apps whose components render its nodes, and changed and generated through graph tools. The earlier graph-fixes work (recording each graph change, the saved graph split by file, views reading links from edges) moves toward the same goal.

**Point of view:** a user, in generic language every practice reuses: a user builds a practice, a user views a practice through an app, the app renders nodes using components, a user changes nodes through graph tools, a user generates formats from nodes.

**Order:** building a practice, viewing it, then generating.

**Formats:** three kinds: code; documents, including diagrams, the whiteboard, markdown and the canvas; and TypeScript components. Every node kind implements the object model, subtyped or decorated as needed.

## Planned tasks (not stories)

- Remove the bespoke workarounds in each practice (needs analysis first).
- Join the practices' models from their structure definitions, so object models hold less navigation code.
- Make every node kind implement the object model, subtyped or decorated as needed.
- Look context up in the knowledge graph first.
