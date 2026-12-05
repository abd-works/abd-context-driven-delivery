---
format: markdown
fidelity: modules
---

# harness/graph
*Graph Change*, *Graph Changes*, *Practice Changes*, *Saved Graph*

- **Purpose:** propose, apply and save one change to the knowledge graph
- **Seam (terms):** Graph Change, Graph Changes, Practice Changes, Saved Graph
- **Dependencies (one-way):** harness/guidance

# space/session/validation
*Graph Change History*, *Violation History*

- **Purpose:** keep each applied graph change, tagged with its session, commit and action
- **Seam (terms):** Graph Change History, Violation History
- **Dependencies (one-way):** harness/graph

# cdd_guidance/practices/stories/app
*Story Explorer*, *Class Box*

- **Purpose:** show stories and the classes they reach, from graph edges
- **Seam (terms):** Story Explorer, Class Box
- **Dependencies (one-way):** harness/graph

# harness/files_app
*File Viewer*

- **Purpose:** show files and the graph nodes they hold, from graph edges
- **Seam (terms):** File Viewer
- **Dependencies (one-way):** harness/graph

# cdd_guidance/practices/ux/model/claude_design
*Design Canvas*

- **Purpose:** draw screens and linked models, from graph edges
- **Seam (terms):** Design Canvas
- **Dependencies (one-way):** harness/graph
