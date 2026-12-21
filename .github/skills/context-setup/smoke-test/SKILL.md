---
name: smoke-test
description: >-
  Test that the application at repo_path is reachable on its primary screens.
---

Test that the application at repo_path is reachable on its primary screens. repo_path and capture_repo are
folders from the project's root, or absolute.
surface: 'web' | 'desktop' | 'api'. Blank capture_repo means repo_path; blank base_url auto-detects common
local ports; blank entry_paths probes ['/'].
Appends smoke-test results to tests/stubs/stub-inventory.md under capture_repo.
Returns SmokeTestResult. passed=True when every probed path returns HTTP 2xx/3xx.

Use MCP tool: `context-setup.smoke_test(repo_path: 'str', surface: 'str' = 'web', capture_repo: 'str' = '', base_url: 'str' = '', entry_paths: 'Optional[list[str]]' = None)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
