---
name: scout-app
description: >-
  Phase 0 scout: capture 10-20 representative pages from the application.
---

Phase 0 scout: capture 10-20 representative pages from the application.
surface: 'web' | 'desktop' | 'api'. Blank capture_repo means repo_path; blank base_url auto-detects; blank
entry_paths captures ['/'].
Writes per page: screenshot.png and aria.yaml under
    sandbox/extracted-context/app-extraction/pages/<slug>/.
Writes extraction-overview.md at
    sandbox/extracted-context/app-extraction/extraction-overview.md.
Returns ScoutResult with overview_path, pages_dir, page_captures, and failed_pages (each page the browser
could not load, with its reason).
The browser runs in a worker process, so the capture never holds the server every chat shares.

Use MCP tool: `context-setup.scout_app(repo_path: 'str', surface: 'str' = 'web', capture_repo: 'str' = '', base_url: 'str' = '', entry_paths: 'Optional[list[str]]' = None)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
