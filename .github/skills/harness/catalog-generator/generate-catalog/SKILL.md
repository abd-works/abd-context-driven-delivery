---
name: generate-catalog
description: >-
  Render the whole catalog for the project being worked on, with Foundry chrome.
---

Render the whole catalog for the project being worked on, with Foundry chrome.
Pages go into ``out_root``: the project's ``cdd_guidance/catalog`` when
the project is a CDD checkout, else its ``catalog`` folder. A CDD
checkout's catalog shows that checkout's own guidance; any other
project's shows the guidance these tools give it. No output is ever
written outside ``out_root``.
``brand`` is a collection name under the brands folder, or a path to a
brand folder; empty uses bundled abd-works.

Use MCP tool: `catalog.generate_catalog(brand: 'str | Path' = '')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
