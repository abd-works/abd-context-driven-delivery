# space/session/spec_support

What a spec works in; only specs import it.

- **Purpose:** Give every spec that runs actions a project and a cdd home of its own.
- **Seam (terms):** ThrowawayProject, ExampleHome, OPEN_PROJECTS
- **Dependencies (one-way):** harness/mcp

## ThrowawayProject

An empty project named by `CDD_PROJECT` while a spec runs, so the actions a spec runs write to their own session log instead of the log of whoever is working in the repository.

+ ThrowawayProject(name: str = '')
------
+ root: Path
+ folder: Path
----
+ close_all(): None
+ close(): None

## HeldFolders

The folders a spec process made, each told to a reaper that removes it once the process ends, however it ends.

+ hold(folder: Path): None

## FolderReaper

A process of its own that outlives a spec process: reads the folders it made until its pipe closes, then removes each one still there.

+ FolderReaper(folders_told: IO[str])
+ run(): None
