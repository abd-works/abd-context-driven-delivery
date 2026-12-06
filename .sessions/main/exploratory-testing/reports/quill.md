# Quill — charter 2: every view agrees with the graph after the first round's fixes

**Build under test:** main at 16e09201d (`C:\dev\abd-context-driven-delivery-hardening\build-under-test`), read and run, never changed.
**Sandbox:** `C:\dev\_et\release-2\quill\work`, `CDD_HOME=C:\dev\_et\release-2\quill\cdd_home`, own cdd server on 9021 (`python -m harness.mcp --port 9021`, run from the build checkout, since the server serves the checkout it starts in), every call through the MCP client `work\call.py`. Notes, line by line, are in `work\notes.md`.

**Setup note:** `pip install -e` of the build stalled for many minutes, so `work\.venv` takes its dependencies from the main checkout's venv through a `.pth` and its cdd code from the build checkout only (checked: `harness.__path__` names the build checkout alone).

**Test data:** `work\self`, a git repository holding a copy of this repository's `.context/story-map.md` (767 nodes), `thin-slice.md`, `story-map.drawio`, `story-map.whiteboard`, `config.json` and `story_tests/` (241 files); `work\small`, a 6-story map with identities, a linked heading, a Scope boundary section and a thin slice; `work\order1` and `work\order2`, made fresh by the scripts `repro-order.sh` and `repro-order2.sh`.

## First-round defects rechecked

| First-round defect | Result |
|---|---|
| Scout-10, show deletes two epics of the real map | Fixed. Show changes only thin-slice.md (identity marks on 10 increments); story-map.md is unchanged. The first show of the real map took about 3 minutes. |
| Prism-1, the real map's drawing drops sub-epics | Fixed. All 767 identities are drawn, both sub-epics are there, and `migrate` is empty. |
| Scout-1, a rename loses the hand layout | Fixed. A card moved by hand stays where it was put after a rename. |
| Scout-2, a rename made only in the drawing is overwritten | Fixed. The save is refused with a clear reason. |
| Prism-3, edits in the drawing are ignored when it is rendered back | Fixed on the small map. |
| Prism-2, links are rewritten on a trip | Fixed on the small map; **returns on the real map** (quill-04). |
| Quill-1, an actor is lost after a trip through the drawing | **Returns on the real map**: 15 actors shift one story along (quill-04). |
| Scout-4, a copied identity blocks edits | **Returns**: the file gets a new identity, but the server keeps the old one until it restarts (quill-02). |
| Scout-5, two stories with one name collapse into one | Fixed for a rename, which is now refused; **returns** when the name is typed by hand (quill-03). |
| Scout-7, a removed story stays in the thin slice | Fixed. The story leaves the map, the drawing and the thin slice. |
| Scout-8, a rename reorders stories | **Returns** after a rename made only in the drawing is rendered back (quill-01). |
| Scout-9, a rename drops the heading's link | Fixed. |

Not rechecked: Scout-3 (two edits at once), Scout-6 (a rename from the scenarios file), Ledger-1 to Ledger-7 (the board's fidelity files and violations), Flick-1 and Flick-2 (the Graph app at repository size), Ripple-1 to Ripple-5 (the after-edit check), Crate-01 to Crate-06 (install), and Dash's Flow A notes.

## Defects found

- **quill-01** (card 0f5ac54b5250, Tenon) – a rename made only in the drawing, then rendered back, makes the next save from markdown move that story below its sibling, though the save renamed another story. The step-3 `migrate` of the same run also pairs an actor cell with a story of another sub-epic. Wrong result.
- **quill-02** (card 3f8156b146fb, Tenon) – show writes a copied story's new identity to the file, but show's answer and every edit keep the old identity until `cdd.restart`. The refusal tells the person to show the map, which changes nothing. Blocks work.
- **quill-03** (card d1547dc75cbb, Tenon) – when two stories are given one name by hand, both are shown with the first story's identity, and the second identity disappears. Neither story can be edited, and the refusal gives the advice for a copied identity. Blocks work.
- **quill-04** (card 161ac1a26795, Tenon) – a trip of this repository's story map through draw.io and back, with no edit, rewrites 215 lines: 51 stories move to other parents, 15 actors shift, 30 links are dropped, and an epic heading moves below its first story. `migrate` is empty. Wrong result, and the worst defect found.

## Confusing

- After a render to markdown, `unlinked` says "the graph holds no node of what was rendered" even for `.context/story-map.md`, which the graph reads.
- Every node in `story-map.show` gives its source as `{"file": ".", "start_line": 1}`.
- A thin slice written with `## Increment` headings is ignored without a word (`increments: []`). Only `### Increment N:` under `## Increments` is read.
- A render of the copied `story-map.whiteboard` returns the board address of the person's real whiteboard, with batches ready to publish to it. A sandbox copy, or a clone, can lead an agent to overwrite the real board.

## Not reached

- The Files app, the story explorer and the Graph app in a browser while an edit is made. I tested every view through its tools, not on its page.
- Two edits at once.
- Renames made from a scenarios file.
- The board's fidelity files and violations, which belong to the Ledger defects.

## Where the risk still is

1. **The real story map and its hand-laid drawing.** Every small-map example passes, while the real map with its committed drawing fails badly (quill-04). A trip that reads the drawing places cards by their position, so any drawing whose layout has drifted from the markdown rewrites parents and actors without a word. Both quill-01 and quill-04 come from reading the drawing beside the markdown, which the Prism-3 fix introduced.
2. **State the server keeps between calls** (quill-02). The specs build a fresh story map for each call, so they cannot see a server that answers from an old map. The same thing could happen after any write that show or a render makes.
3. **Nodes named by file and name** (quill-03). A rename is guarded, but any other way two stories end up with one name, such as a hand edit, a merge or a paste, still collapses them into one node.
