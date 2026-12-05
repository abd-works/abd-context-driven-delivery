---
format: markdown
fidelity: modules
---

# Increment modules: Complete Graph-First Architecture

**Sources / context:** the person's scoping answer of 2026-12-05 (confirmed in chat), [complete-graph-first-architecture.md](complete-graph-first-architecture.md), [module-context.md](../module-context.md)

Names, seams and one-way dependencies only, at the Scaffold detail.

# harness/guidance
*Practice Schema*, *Fidelity*, *Practice Catalogue*

- **Purpose:** read each practice's schema from its markdown header, so guideline data, schema and rules are declared in one place
- **Seam (terms):** Practice Schema, Fidelity, Practice Catalogue
- **Dependencies (one-way):** harness/markdown

# harness/graph
*Knowledge Graph*, *Node*, *Edge*, *Graph Change*, *Graph Tools*

- **Purpose:** build the knowledge graph by joining the models the practice schemas define, and create, edit and record nodes through one set of graph tools
- **Seam (terms):** Knowledge Graph, Node, Edge, Graph Change, Graph Tools
- **Dependencies (one-way):** harness/guidance

# harness/graph_views `? assumed: a new module, not views kept beside each practice's node kinds`
*Node View*, *Folder View*, *Graph View*, *Content View*

- **Purpose:** show any graph node in a component: its own view where its kind has one, else the default; by folder, by edges and facts, or in its file's content with callouts to its edges
- **Seam (terms):** Node View, Folder View, Graph View, Content View
- **Dependencies (one-way):** harness/graph, harness/mcp

# cdd_guidance/practices
*Practice*, *Practice Reading*, *Node Kind View*

- **Purpose:** each practice declares its schema and rules, and names the views its own node kinds use (story, scenario, class), with no workarounds of its own
- **Seam (terms):** Practice, Practice Reading, Node Kind View
- **Dependencies (one-way):** harness/graph, harness/graph_views, harness/guidance

# cdd_guidance/actions
*Generate*, *Validate*, *Render*

- **Purpose:** generate creates nodes through the graph tools and has the AI fill the scaffold; validate checks the graph; render draws from the graph
- **Seam (terms):** Generate, Validate, Render
- **Dependencies (one-way):** harness/graph, harness/guidance_actions

# cdd_guidance/builders
*Graph Definition*, *Completeness Check*, *Practice Builder*

- **Purpose:** define how a graph is built as a graph, check a new practice, pattern or overlay is complete, and create one from that definition
- **Seam (terms):** Graph Definition, Completeness Check, Practice Builder
- **Dependencies (one-way):** harness/graph, harness/guidance

# harness/files_app
*File Viewer*

- **Purpose:** show files through the shared folder and content views
- **Seam (terms):** File Viewer
- **Dependencies (one-way):** harness/graph_views

# harness/graph/app
*Graph Explorer*

- **Purpose:** show the graph through the shared graph view
- **Seam (terms):** Graph Explorer
- **Dependencies (one-way):** harness/graph_views

# cdd_guidance/practices/stories/app
*Story Explorer*

- **Purpose:** show stories, scenarios and classes through the views their node kinds name
- **Seam (terms):** Story Explorer
- **Dependencies (one-way):** harness/graph_views, cdd_guidance/practices
