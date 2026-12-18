---
name: read-graph
description: >-
  Return matching graph nodes as JSON, with ancestors, children, and relationships.
---

Return matching graph nodes as JSON, with ancestors, children, and relationships.

filter keys: practice(s), type(s), name, rules, relationships;
violations: true returns only failing nodes with only their failing rule rows, then the root of each practice
with files no check has run its rules on, whose ``unchecked`` names them, as a broken rule there is not shown;
paths: source path prefixes (relative to the folder, e.g. src/orders) a node must sit under. The first files under
them that the graph has not read yet are read, and where others are left that may hold a node asked for, the root of
their practice comes last, whose ``not_read`` names them.

Use MCP tool: `graph.return_nodes(filter: 'FilterRequest | None' = None)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
