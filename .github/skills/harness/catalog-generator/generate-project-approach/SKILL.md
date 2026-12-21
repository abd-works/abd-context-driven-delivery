---
name: generate-project-approach
description: >-
  Render ``cdd-approach.html`` for the project the call names, into its catalog folder, using its example artifacts.
---

Render ``cdd-approach.html`` for the project the call names, into its catalog folder, using its example
artifacts. ``examples_json`` is optional JSON mapping practice → stage → path relative to the project; when
blank, use ``.context/project-approach-examples.json`` and auto-discovery. ``project_title`` names the page;
blank uses the saved title, else the project folder's name.

Use MCP tool: `catalog.generate_project_approach(examples_json: 'str' = '', project_title: 'str' = '')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
