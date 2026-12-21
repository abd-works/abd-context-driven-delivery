---
name: document
description: >-
  Record what already exists for the listed guidance without correcting it.
---

Record what already exists for the listed guidance without correcting it. Read contexts and templates, and write the observed state under the session's root so violations are flagged, not fixed.
paths: the files and folders to scan, named from the project's root or absolute. A path that is not there, or not under the session's root, is refused.

guidance: the slugs you type, such as stories, clean-engineering-model, or bdd-behavior. A list runs this action once per slug. A module:Class ref is that slug after lookup. Any other string is text this action runs once.

If you are using an active agent queuing system or agent workflow, queue these instructions using that tool (for example /queue "these instructions").

Use MCP tool: `document.document(guidance: 'GuidanceArg', paths: 'list[str]')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
