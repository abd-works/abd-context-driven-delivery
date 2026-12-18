---
name: guidance-diagnostics
description: >-
  Probe installed guidance instruction prompts and guidance-action MCP tools; append results under ``guidance`` in ``diagnostics.json``.
---

Probe installed guidance instruction prompts and guidance-action MCP tools; append results under ``guidance`` in ``diagnostics.json``.

guidance: practice and fidelity slugs to filter (for example ``stories`` and ``clean-engineering-model``). Omit to use the default probe pair.

Run via MCP ``guidance-diagnostics.guidance_diagnostics`` or slash ``/guidance-diagnostics``. Read ``diagnostics.json`` in the IDE folder the install wrote (such as ``.claude/`` or ``.cursor/``) → ``guidance`` for pass/fail per MCP name; ``improvement.repair`` and ``improvement.verify_fix`` are reported skipped, since they would act on real work. Session logging uses ``/session-diagnostics``.

Use MCP tool: `guidance-diagnostics.guidance_diagnostics(guidance: 'list[str] | None' = None)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
