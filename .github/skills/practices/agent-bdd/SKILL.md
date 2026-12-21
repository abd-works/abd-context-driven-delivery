---
name: agent-bdd
description: >-
  Write **agent BDD specs** — mamba tests that drive a real agent through the `agent(...)` harness and assert on the parsed `RunResponse` plus AI-judged prose.
---

behavior — Define agent BDD signatures — the describe, context and it names for each step an agent is instructed to take and each outcome asserted on its response or judged, with no test bodies.

Use MCP tool: `agent-bdd-behavior()`

realization — Expand each agreed agent `it should` into the harness calls that run it — the `agent(...)` session, each `instruct` or `instruct_use_tool` step, and the assertion or `ai_judge` that follows it; signatures and calls only.

Use MCP tool: `agent-bdd-realization()`

development — Implement agent BDD specs that drive a real agent through the `agent(...)` harness, asserting on its parsed response, the artifacts it writes on disk, and AI-judged prose.

Use MCP tool: `agent-bdd-development()`

hardening — Run every agent BDD spec of the release against a real agent, triage each red example as a prompt miss or a code miss, and fix it where it belongs.

Use MCP tool: `agent-bdd-hardening()`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
