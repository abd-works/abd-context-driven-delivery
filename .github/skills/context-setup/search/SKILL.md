---
name: search
description: >-
  Embed query and search the FAISS index at index_path.
---

Embed query and search the FAISS index at index_path.
query — natural-language question or search phrase.
index_path — directory containing index.faiss and meta.json written by embed(), from the project's root or absolute.
top_k — maximum number of chunks to return (default 5).
Returns SearchResult with chunks ordered from most to least relevant.

Use MCP tool: `context-index.search(query: 'str', index_path: 'str', top_k: 'int' = 5)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
