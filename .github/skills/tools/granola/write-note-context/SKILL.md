---
name: write-note-context
description: >-
  Write one Granola note as an independent context file in {folder}/.context/granola/{date}-{slug}.md.
---

Write one Granola note as an independent context file in {folder}/.context/granola/{date}-{slug}.md.
note: {"note_id", "title", "date": YYYY-MM-DD of the meeting, "url"}. content: the note's summary and notes as
markdown, verbatim from Granola.
Front matter marks the file as Granola source with note_id, title, date and url.
Overwrites the file for the same note so re-running refreshes it. Returns the written path.

Use MCP tool: `granola.write_note_context(folder: 'str', note: 'GranolaNote', content: 'str')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
