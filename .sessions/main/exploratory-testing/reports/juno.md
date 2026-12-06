# Juno - charter 3: concept groups survive every format

**Build:** `main` at `16e09201d` (`C:\dev\abd-context-driven-delivery-hardening\build-under-test`), read and run only. **Sandbox:** `C:\dev\_et\release-2\juno\work`, `CDD_HOME=C:\dev\_et\release-2\juno\cdd_home`. Notes of every try: `C:\dev\_et\release-2\juno\work\notes.md`.

## What I tested

The render action and the format readers were run in-process (`CleanEngineering(fidelity="model").render(...)`, each format's `parse`), and the rule `gather-members-by-concept` through the same graph fixture the rule's spec uses. No cdd server was needed.

- **Test data** (`work/model/`):
  - `shop-model.md`, with seven markdown classes:
    - Voucher has one concept.
    - Cart has five.
    - Shelf has Stock and stock.
    - Payment has no concepts.
    - Shipment has an identity operation before its first concept.
    - Parcel has an identity property and an identity operation before its first concept.
    - Route has members after a `----` between two groups.
  - `invoice.py`, a legacy Python class with no concepts.
  - `legacy-notes-model.md`, a no-concept card with notes at column 0.
  - `m1`-`m7` cards (`mdedges.py`).
  - Code-first cases C1-C7 (`codeedges.py`).
- **Round trips:** markdown to draw.io, whiteboard, JSON, Python, TypeScript and sketch, then back to markdown, twice for each format (`probe.py`).
- **A person's edits on a drawing and on a board card** (`edits.py`, `wbedits.py`): a member moved to the end, a concept comment deleted, members added after the last group, an empty concept comment, one concept added to a class with none, a concept renamed by case only, and one concept comment written twice.
- **Validate** on markdown, on legacy code, and on code rendered from the model (`validate.py`).

## Where each member ends up

"Identity" means the member serves no concept and is written first. The member order inside a concept always becomes properties first, then operations.

| Class / case | Markdown read and markdown back | draw.io, whiteboard back | JSON back | Python, TypeScript back | Sketch | Validate |
|---|---|---|---|---|---|---|
| Voucher: one concept, Redeeming | Redeeming groups all three members | **crash** (juno-01) | trip 1: concept dropped, all members become identity; trip 2: **crash** | concept dropped (no comment); class **lost** on trip 2 (juno-02) | concept dropped | reported: one concept |
| Cart: five concepts | kept | kept | kept | kept; class lost on trip 2 when it is first | kept, but the constructor is dropped | pass |
| Shelf: Stock and stock | two concepts | two | two | two | two | pass, both (juno-07) |
| Payment: no concepts | no concepts, `----` kept | kept | kept | kept | constructor dropped | pass |
| Payment with column-0 `//` notes | **concepts "in cents" and "an amount of zero is refused"** (juno-03) | text kept (carried) | regrouped, `----` lost | regrouped, `----` lost, `# concept: in cents` in the code | - | candidates only |
| Shipment: `describe()` before the first concept | identity | identity | identity | identity | identity | pass |
| Parcel: `id` and `name()` before the first concept | identity | identity | identity | identity | identity | pass |
| Route: `driver` and `reassign()` after `----` between groups | serve Stops; `----` kept | `----` kept | serve Stops, `----` gone | serve Stops, `----` gone | serve Stops | pass (juno-06) |
| Route: `driver` under an empty `//` (M2) | concept named `""` | **crash** | identity, moved first | serves **Stops** | - | candidate only (juno-04) |
| Concept line with nothing under it (M3) | kept | kept | dropped | dropped | - | reported: groups no member |
| Concept line set in with a tab (M4) | read as notes, no concept | kept | kept | kept | - | pass |
| `// concept: Stops` written in markdown (M6) | concept named "concept: Stops" | kept | kept | kept | - | pass |
| Drawing or board: a concept comment deleted (E2, W2) | - | **crash** on back to markdown | - | - | - | - |
| Drawing or board: a member moved after the last group (E1, E5, W1, W3, W4) | joins the last concept | joins the last concept | - | - | - | - |
| Board: an empty `// concept:` comment above a member (W5) | identity, moved first | - | - | - | - | - |
| Drawing or board: one concept added to Payment (E4, W6) | the markdown writes no concept (only one) | - | - | - | - | - |
| Legacy Python or TypeScript, no concepts (C1, C6) | no concepts | - | - | single-class file comes back with **no class** (juno-02) | - | pass |
| Python: method after the last concept (C2) | joins Tracking | - | - | joins Tracking | - | pass (juno-06) |
| Python: blank line under `# concept: Weighing` (C4) | Weighing lost; one concept left, so markdown writes none | - | - | - | - | silent (juno-05) |
| Python: ordinary comment between the concept comment and the method (C5) | kept | - | - | kept | - | pass |
| TypeScript: members before and after concepts (C7) | identity first; concepts kept | - | - | kept | - | pass |

## Defects (all in `.sessions/main/exploratory-testing/defects/`, assigned to Forge)

| File | Card | Severity |
|---|---|---|
| juno-01-concept-release-crash.md | 951c75c0ed8e | blocks work |
| juno-02-code-trip-drops-first-class.md | 8d7fd77aca30 | wrong result: a class is lost |
| juno-03-unindented-note-becomes-concept.md | 4f2c4377262d | wrong result: affects models written before concepts |
| juno-04-empty-concept-line-member-lands-differently.md | 57c30e077c75 | wrong result |
| juno-05-concept-comment-apart-from-member-dropped.md | 42991e0b2f16 | question |
| juno-06-no-place-for-a-member-outside-every-group.md | 4bb006b3786b | question |
| juno-07-concepts-differing-only-in-case-kept-apart.md | 7c92fe4cad22 | question |

### The defects in brief

- **juno-01:** `_gather_as` calls `Concept.release`, which does not exist; only `_release` does. Any member whose concept the source format dropped crashes the markdown render. That covers:
  - a single-concept class, through draw.io, whiteboard, and JSON on its second trip;
  - a concept comment a person deleted on a drawing or a board;
  - an empty `//` line.
- **juno-02:** markdown written from code has an empty `# ` title and its classes at `##`. Writing code from that markdown turns the first class into a heading comment, so:
  - a second code trip loses the model's first class;
  - a single-class file comes back with no class at all.
- **juno-03:** any `//` at column 0 starts a concept. A card written before grouping existed, with unindented notes, now reads as having concepts named after its notes, and code and JSON renders regroup the class around them.

## Confusing places

- Draw.io and whiteboard round trips look perfect only because both formats carry the source markdown inside the file. A person's edit on the card goes through a different path, the one that crashes (juno-01).
- "A class with one concept writes no concept" makes a concept disappear in every non-markdown format, with no message. If the person rendered from code or a drawing, the rule never gets to report the single concept.
- There is no documented way to put a member outside every group except before the first concept. An empty comment does it in some formats and not in others (juno-04, juno-06).

## Not reached

- The render action through MCP, and `render` with `paths`, where existing files are kept and members the model no longer holds are marked `migrate`. I used `previous=` content only.
- The story explorer's display of concept groups, and the graph explorer tree.
- JavaScript and Java readers.
- The judged pass of validate (`judge_all`).

## Risk still open

- Any graph refresh that reconciles a format's own model with a canonical model that lost a concept can hit juno-01. That includes a person editing a drawing or a board and then validating it.
- Existing model files in other projects that write `//` notes at column 0 (juno-03). The templates indent notes, but a person's hand-written models may not.
- Code-first projects: the markdown written from code drops the module title and the group headings (juno-02), so every later code render from that markdown is at risk.
