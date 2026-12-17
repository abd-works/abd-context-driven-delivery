# space/session/spec_support

What a spec works in; only specs import it.

- **Purpose:** Give every spec that runs actions a project and a cdd home of its own.
- **Seam (terms):** ThrowawayProject, ExampleHome, OPEN_PROJECTS, HeldFolders, FolderReaper, SpecFolders, SPEC_FOLDERS, FoldersMadeSince, FoldersMadeAlone, ReplacedHooks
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

## SpecFolders

A spec's own temporary folders, made as tempfile makes them, each named `cdd-s-` then the spec's prefix and held, so the process's reaper removes it once the process ends.

+ SpecFolders(held: FolderHolder)
----
+ made(prefix: str = '', dir: str | Path | None = None): str
+ temporary(prefix: str = '', dir: str | Path | None = None): TemporaryDirectory
+ since(): FoldersMadeSince
+ remove_from(start: int): None

## FoldersMadeSince

The folders *SpecFolders* made since a point, such as the start of an example, removed together; a folder made before that point stays.

+ FoldersMadeSince(folders: SpecFolders, start: int)
----
+ remove(): None

## FoldersMadeAlone

The spec files of a repository that make a temporary folder with tempfile themselves, which no reaper removes when their process ends early.

+ FoldersMadeAlone(root: Path)
----
+ files(): list[str]

## ReplacedHooks

The hooks of a repository's spec files that Mamba never runs: each hook of a describe or a context becomes a method named for its kind, so a second hook of one kind in the same group replaces the first.

+ ReplacedHooks(root: Path)
----
+ hooks(): list[str]

## SessionGraphHolding : SessionGraph

A *SessionGraph* holding a graph a spec made, which it answers as the graph it has made (``made``), so a spec counts the violations of a graph it built through the session's own count (``violations_held``) without setting the session graph's private fields (from the review of card 8712105d8c54).

+ SessionGraphHolding(session: Session, practices: SessionPractices, graph: Graph)
------
+ made: Graph | None {property}
