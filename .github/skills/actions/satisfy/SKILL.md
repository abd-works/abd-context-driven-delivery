---
name: satisfy
description: >-
  Run validate for each listed guidance against the content; apply generate_fixes_from_validate, then validate again when done.
---

Run validate for each listed guidance against the content; apply generate_fixes_from_validate, then validate again when done.

guidance: the slugs you type, such as stories, clean-engineering-model, or bdd-behavior. A list runs this action once per slug. A module:Class ref is that slug after lookup. Any other string is text this action runs once.

If you are using an active agent queuing system or agent workflow, queue these instructions using that tool (for example /queue "these instructions").

Use MCP tool: `satisfy.satisfy(guidance: 'GuidanceArg')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
