# harness/guidance_panel
The *Guidance Panel* is the one page every CDD UI opens in: the panel across the top, with the session, its repository, the common filter, the panes turned on and the failures, and the panes below it. It composes the views of the modules it shows and owns none of their work: each view is handed its own object's generated client, and the panel tells every view to read its object again when the session moves.

- **Purpose:** show every CDD UI as panes of one page under one panel, so a choice made in the panel reaches every pane.
- **Seam (terms):** GuidancePanelApp, GuidancePageView, GuidancePanelView
- **Dependencies (one-way):** harness/guidance, harness/panes, harness/graph, harness/files_app, harness/content_viewer

Sources / context: the Increment 3 sketch, `.context/main-sketch.md` (guidance_panel), and the epic Interact With Generated Content Using Guidance Panel in `.context/story-map.md`. Moves from `space/guidance_panel`, since the panel spans the guidance, the graph, the panes, the tools and the practices' apps.

## Constraint

Harness imports nothing from space, tools or cdd_guidance, so the session, repository, practice, comment and failure views and the practices' panes register with the panel, as `space/session` registers with `SESSION_OPENING.open_with`. Keep no view model: *GuidancePanel*, the page's model of the panel, goes.
