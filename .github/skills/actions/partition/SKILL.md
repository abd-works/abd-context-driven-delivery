---
name: partition
description: >-
  Split the given context into an index plus verbatim segments for each listed guidance, converting documents to markdown first and embedding the segments into a searchable index after.
---

Split the given context into an index plus verbatim segments for each listed guidance, converting documents to markdown first and embedding the segments into a searchable index after. Fail if any new chunk misses a named entry the index required.
paths: a file, a list of files, or a folder. Pass paths. This action reads them locally. Do not pass the corpus in context.
context: in-process text. Leave this empty on an MCP call.
mode: one_go, or the named partition mode.
out_root: folder for the index and segments. Omit it to use the session's root, the folder it works in.

guidance: the slugs you type, such as stories, clean-engineering-model, or bdd-behavior. A list runs this action once per slug. A module:Class ref is that slug after lookup. Any other string is text this action runs once.

If you are using an active agent queuing system or agent workflow, queue these instructions using that tool (for example /queue "these instructions").

Use MCP tool: `partition.partition(guidance: 'GuidanceArg', context: 'str' = '', mode: 'str' = 'one_go', out_root: 'str | None' = None, paths: 'list[str] | str | None' = None)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
