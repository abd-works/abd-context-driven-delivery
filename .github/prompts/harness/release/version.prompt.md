---
description: "Set the next CDD version in the repository's pyproject.toml, then commit that file alone and push the branch to origin, so the version is the latest there at once: the version given, such as 0.2 or…"
---

Set the next CDD version in the repository's pyproject.toml, then commit that file alone and push the branch
to origin, so the version is the latest there at once: the version given, such as 0.2 or 1.0.1, or with none
given the next minor version. Nothing raises the version by itself; run this when a change is a release. Then
tell the person the version it wrote and pushed. A version that is not after the latest release tag, or that
pyproject.toml already holds, is refused before anything is written, committed or pushed.

Use MCP tool: `cdd-version.set_next(version: 'str' = '')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
