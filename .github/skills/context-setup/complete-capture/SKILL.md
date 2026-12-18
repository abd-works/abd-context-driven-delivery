---
name: complete-capture
description: >-
  Phase N: capture specific missing or failed pages and update extraction-overview.md.
---

Phase N: capture specific missing or failed pages and update extraction-overview.md.
missing_pages: list of URL paths to (re-)capture. Blank capture_repo means repo_path; blank base_url
auto-detects.
Writes screenshot.png and aria.yaml for each page under
    sandbox/extracted-context/app-extraction/pages/<slug>/.
Updates extraction-overview.md with the new page sections.
Returns CaptureResult with added_captures, failed_pages, and the updated overview path.
The browser runs in a worker process, so the capture never holds the server every chat shares.

Use MCP tool: `context-setup.complete_capture(repo_path: 'str', missing_pages: 'list[str]', surface: 'str' = 'web', capture_repo: 'str' = '', base_url: 'str' = '')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
