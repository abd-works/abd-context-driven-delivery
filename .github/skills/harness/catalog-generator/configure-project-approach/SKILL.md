---
name: configure-project-approach
description: >-
  Build a project-specific ``cdd-approach.html`` slide from example artifacts.
---

Build a project-specific ``cdd-approach.html`` slide from example artifacts.

example_paths={example_paths or 'discover from project tree'}

Each example lands under one practice and one stage on the approach page. Use the same layout as
``catalog/cdd-approach.html``.

**Where each example goes**

| Practice | Discovery | Specification | Implementation |
| --- | --- | --- | --- |
| stories | story map | scenarios | acceptance tests |
| ddd | bounded context map | domain model | tactics code |
| ux | information architecture | mockup | front-end code |
| clean_engineering | modules | model | code |
| bdd | behavior specs | realization | development tests |

**Step 1 — Collect examples**

Read every path in ``example_paths``. When the list is empty, ``generate_project_approach`` walks the
project tree itself.

**Step 2 — Classify each file**

A file belongs to the fidelity whose declared outputs name it: the same file names and patterns the session
uses to find a fidelity's files, such as ``.context/story-map.drawio`` for the story map or
``{{bounded_context}}/{{aggregate}}/{{aggregate}}.ts`` for the domain model. ``generate_project_approach``
classifies discovered files this way, so classify the listed files the same way. A file no fidelity declares
has no place until the user names one; ask rather than guess from its name.

**Step 3 — Confirm the mapping**

Show a short table: practice, stage, relative path. Edit it until every practice and stage the user cares
about has a file.

**Step 4 — Generate**

Build ``examples_json`` from the confirmed mapping:

```json
{{"examples": {{"stories": {{"discovery": "stories/story-map.drawio", ...}}}}}}
```

Call ``generate_project_approach`` with ``examples_json``, and with ``project_title`` when the user names the
page.

Use MCP tool: `catalog.configure_project_approach(example_paths: 'list[str] | None' = None)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
