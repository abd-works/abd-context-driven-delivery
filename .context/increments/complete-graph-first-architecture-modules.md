---
format: markdown
fidelity: modules
---

# Increment modules: Complete Graph-First Architecture

**Sources / context:** the person's scoping answers of 2026-12-05 (confirmed in chat), [complete-graph-first-architecture.md](complete-graph-first-architecture.md), [module-context.md](../module-context.md)

Names, seams and one-way dependencies only. Two mechanisms sit side by side in each practice and stay distinct: the **node kind**, the practice's object model in Python, subtyped or decorated from the graph's node; and the **view component**, the TypeScript component that renders that node kind. Formats come in three kinds: code, documents (diagrams, whiteboard, markdown, canvas) and TypeScript components.

# harness/guidance
*Practice Structure*, *Fidelity*, *Practice Catalogue*

- **Purpose:** read a practice's structure from its YAML, its object model and its markdown, as one definition
- **Seam (terms):** Practice Structure, Fidelity, Practice Catalogue
- **Constraint:** callers read a practice through its Practice Structure, never by parsing its YAML or markdown themselves
- **Dependencies (one-way):** harness/markdown

# harness/installation
*Installer*, *File Installation*, *Language Adapters*, *UI Component*

- **Purpose:** install a guideline: publish its skill, command and rules files, write its language adapters and generate its UI components; for a practice, one skill, rules file and MCP tool for each fidelity
- **Seam (terms):** Installer, File Installation, Language Adapters, UI Component
- **Constraint:** everything a guideline installs is generated from the guideline; nobody edits an install by hand
- **Dependencies (one-way):** harness/guidance, harness/mcp

# harness/mcp
*MCP Installation*, *MCP Tool*

- **Purpose:** record a guideline's operations and publish them as MCP tools, one for each fidelity of a practice
- **Seam (terms):** MCP Installation, MCP Tool
- **Constraint:** an operation reaches agents only through the MCP manifest the install publishes
- **Dependencies (one-way):** harness/guidance

# harness/graph
*Knowledge Graph*, *Node*, *Edge*, *Default Component*, *Graph Tools*, *Graph Change*, *Saved Graph*

- **Purpose:** join the node kinds the practice structures define into one graph; render any node with the default component; create, edit, record and save each change through the graph tools
- **Seam (terms):** Knowledge Graph, Node, Edge, Default Component, Graph Tools, Graph Change, Saved Graph
- **Constraint:** every change to a node goes through the Graph Tools, so each one is recorded and saved
- **Dependencies (one-way):** harness/guidance

# cdd_guidance/practices
*Practice*, *Node Kind*, *View Component*

- **Purpose:** each practice declares its structure, subtypes or decorates its node kinds, and keeps each node kind's view component beside it
- **Seam (terms):** Practice, Node Kind, View Component
- **Constraint:** a node kind's view component sits beside the node kind it renders; apps never define a practice's components
- **Dependencies (one-way):** harness/graph, harness/guidance

# cdd_guidance/builders
*Practice Builder*, *Completeness Check*

- **Purpose:** create a practice, pattern or overlay from its structure, and check it is complete
- **Seam (terms):** Practice Builder, Completeness Check
- **Constraint:** a practice, pattern or overlay is created only from a structure that passes the Completeness Check
- **Dependencies (one-way):** harness/graph, harness/guidance

# cdd_guidance/actions
*Generate*, *Validate*, *Render*

- **Purpose:** generate creates the scaffold through the graph tools and has the AI fill it; render writes code, documents and TypeScript components from the nodes; validate checks the graph
- **Seam (terms):** Generate, Validate, Render
- **Constraint:** generate never writes a scaffold directly; it creates nodes through the Graph Tools
- **Dependencies (one-way):** harness/graph, harness/guidance_actions

# harness/files_app
*File Viewer*

- **Purpose:** show files, folders and their nodes through the practices' components
- **Seam (terms):** File Viewer
- **Constraint:** renders nodes only through the practices' components and the default component
- **Dependencies (one-way):** harness/graph, cdd_guidance/practices

# harness/graph/app
*Graph Explorer*

- **Purpose:** show the graph's hierarchy, edges and facts through the practices' components
- **Seam (terms):** Graph Explorer
- **Constraint:** renders nodes only through the practices' components and the default component
- **Dependencies (one-way):** harness/graph, cdd_guidance/practices

# cdd_guidance/practices/stories/app
*Story Explorer*

- **Purpose:** show stories, scenarios and classes through their node kinds' components
- **Seam (terms):** Story Explorer
- **Constraint:** renders nodes only through the practices' components and the default component
- **Dependencies (one-way):** harness/graph, cdd_guidance/practices

# space/kanban
*Session Board*

- **Purpose:** show a session's work and its practices' outputs through the practices' components
- **Seam (terms):** Session Board
- **Constraint:** renders nodes only through the practices' components and the default component
- **Dependencies (one-way):** harness/graph, cdd_guidance/practices
