---
description: 'Open the repository called name in a chat of its own, on main.'
---

Open the repository called name in a chat of its own, on main. folder is where it is kept, by default the
repos folder (/repos-folder). A repository not there yet is created: git init on main with a first commit.
publish creates it on GitHub with the gh CLI when it has no origin; visibility is private (the default), public,
or internal. With install, CDD is installed into its .claude; its .gitignore gets what CDD writes into a project (CDD_WRITTEN_PATTERNS) and nothing else.
start_chat opens a new top-level Claude chat on the folder; the person sends its first prompt, which opens the
repository's main session. Ask the person for visibility before publishing, offering private as the default.

Use MCP tool: `repos.open(name: 'str', folder: 'str' = '', visibility: 'str' = 'private', publish: 'bool' = True, install: 'bool' = True, start_chat: 'bool' = True)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
