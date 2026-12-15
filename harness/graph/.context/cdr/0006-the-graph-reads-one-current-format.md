# The graph reads one current format of each fidelity; every other format is only rendered

**Status: accepted by the person on 2026-12-14 ("Yes", to build it as described; card fc90b51a4923), its open questions
answered on 2026-12-13 (card adabfcda6346).** Built so far: *FormatSettings*, *CurrentFormat*, *FormatNotRead* and
*CurrentFormatNotSet* (`harness/graph/format_settings.py`), each fidelity's `current` group, and the project's
`formats` section; the readings read only each fidelity's current format (`PracticeFormats.graph_reads_drawings`,
*DrawingsRead* and the Stories reading of a drawn story map are gone, UX reads ux.json alone). The `claude_artifact` rename (decision 4) is built (card 28183cbcaed7): `Format.GROUPS` names the diagram group
`drawio`, `miro`, `claude_artifact` and the `canvas` group is gone; `Format("claude_artifact").extension` is
`.whiteboard`; every fidelity's `outputs` and every practice's `format_adapters` name `claude_artifact`, with no old name
kept; UX names its adapter per fidelity (`PracticeFormats.at`, asked through `FidelityGuidance.formats`, or by a file
through `PracticeFormats.writing`), the whiteboard at the information architecture and the design canvas at the mockup,
whose whiteboard output went, since its Claude artifact is the canvas. A session.json that chose `whiteboard`,
`claude_design` or the `canvas` chip is migrated once as it is read (`SessionRecord`'s upgrade), never rewritten in place. The model is in `graph-populate-model.md`, section *Formats: one current format read, every other format rendered*, with the seam
classes in `graph-model.md`.

The person, 2026-12-13: every practice has one **current** format, the one the knowledge graph is populated from, read
and written; every other format switched on is a **render** format, written from the graph with the Render action, or
with the Generate action when moving content takes judgement, opened only while it is written and let go of at once. A
format is a kind (code, diagram, markdown), not a language or a tool: the language of code and the tool of a diagram come
from the action that runs and the project's configuration, with defaults for every practice, for a practice at a stage,
and the project's overrides. Clean Engineering's code is the one case with several current formats at once, because
python, typescript and javascript are different files that give different nodes.

The person's answers, 2026-12-13: code is any code language, the ones the repository already holds or the ones set in
the project's CDD config; UX mockup's current format is the UX map, `ux.json`; a diagram is drawn in one of three
tools, drawio, Miro or a Claude artifact, and the Claude Whiteboard board and the Claude Design canvas are both Claude
artifacts, the diagram tool to render chosen in the CDD config just as the languages of code are; the word stays
*group*.

## Decision

1. **A fidelity has one current format group.** The *format group* is the kind of format `Format.GROUPS` already names
   (markdown, diagram, code; a format in no group, such as `json`, is a group of its own), and keeps that word. The
   graph reads a fidelity's nodes only from its current group's files and writes node edits there. *CurrentFormat* names the group and the
   formats of it the project uses; only code names several, one for each language.
2. **Every other switched-on format is a render format.** *RenderFormat* writes its file from the model the graph holds,
   reading the file from disk only while it writes it, so a person's layout and the cells only a drawing holds are kept
   (`KeptDocument`), then lets the text and the model go. The graph keeps only a *RenderStamp* of each (size,
   modification time, a hash of what it wrote, and the practice and fidelity whose render wrote it, about a hundred
   bytes), so a person's edit of a render file is still refused rather than written over (`FileChangedOutside`), and a
   fidelity lists a file in a render format only when a stamp says that fidelity's render wrote it, never by reading
   it: a story map's drawing that UX mockup's `{epic}/.context/{screen}.drawio` names is no UX fidelity's (the lead,
   card e7b9a3baf139), and so is an HTML page in an epic's folder, which mockup's `{epic}/{screen}.html` names, that
   no UX render wrote (the lead, card e01cb67f39a6). A person's change made in a render format reaches the graph
   only by being brought into the current format: by the Render action when every change joins a node by its identity,
   else by the Generate action.
3. **Settings come in layers** (*FormatSettings*), each later one overriding the earlier for what it names: CDD's own
   (diagram in drawio, code in the languages the repository's files are already written in); the fidelity's `current`
   group in its practice markdown; the project's `.context/config.json` `formats` section under `"*"`, `"<practice>"`, `"<practice>.<fidelity>"` (a practice has one
   fidelity at each stage, so this is the practice-and-stage layer); then the session's switched-on formats. The
   `formats` section replaces `default_formats`. This project sets diagram = drawio, code = python, typescript and
   javascript, and UX mockup's diagram = claude_artifact (the design canvas). A code language or diagram tool the config
   names that CDD has no adapter for is refused by name (*FormatNotRead*).
4. **Code is any code language; a diagram is one of three tools.** The code group's formats are every language CDD reads
   code in, and a project writes the ones its config names, or, when it names none, the ones its files are already
   written in. The diagram group's formats are `drawio`, `miro` and `claude_artifact`; `claude_artifact` is a board in
   Claude, a Claude Whiteboard board or a Claude Design canvas, and each fidelity's own adapter says which it draws (a
   whiteboard for the story map and the models, the design canvas for UX mockup). The `whiteboard` and `claude_design`
   formats and the `canvas` group go into `claude_artifact`; the files keep their paths.
5. **UX reads the UX map.** UX's current format, at ia and at mockup, is the UX map, `ux.json`; the mockup's HTML pages
   and the design canvas are rendered from it.
6. **Identity still joins the formats** (`graph-identity.md`). Each format stays its own editable file at the paths its
   fidelity's `outputs` declare, and a render or an alignment matches nodes by identity. This decision changes only which
   file the graph reads and what it keeps in memory.

## What it removes

Measured or found in `.sessions/main/memory-breakdown.md` (section 4) and the code read for this card:

| Second form kept or read today | Where | After this decision |
|---|---|---|
| UX reads its map from every UX map file, `.drawio`, `.whiteboard`, `.md` and `.html` beside `ux.json` (`_UxMapFiles`, each adapter's `document_suffixes`) | UX reading | reads `ux.json` only; in this repository UX is read from JSON alone today (458 nodes), so the memory saved here is about nothing, but a project with drawn UX maps holds each screen once instead of once per file |
| A parsed model of every drawing beside a model document (`DrawingsRead._held`, Clean Engineering and DDD) | server, per graph, kept until the drawing changes | gone: a render of a drawing reads it while it runs |
| A story map drawn in draw.io read as a map of its own (`StoriesFormats.graph_reads_drawings`) | Stories reading | gone |
| The last render of each drawing (`RendersKept`) | server, per graph; at most the drawings' own text, 6 MB on disk for all 188 drawings | gone; the drawing is read from disk when an edit draws it again |
| The ids a drawing drew before an edit (`DrawnBefore`, on the edit's change) | kept with the Change Log | kept only until that edit's drawings are drawn again |
| The text of drawings a node edit wrote (`FileTexts`) | server, per graph | only current-format files keep their text; a drawing keeps its *RenderStamp* |

What it does not remove: the current formats themselves, which are nearly all of the graph's memory (Clean Engineering
python 295 MB of nodes and edges, BDD 76 MB, Stories markdown 59 MB, of 533 MB). Their cost is the Graph robot's cards
(the worker's kept last answer, parsed nodes let go after a refresh, the decoding peak). The model documents (15 MB) and
the story tests in code (25 MB) are not second forms: each is a different fidelity's current format (model beside code,
scenarios beside acceptance tests), joined to the other by edges. So this decision saves memory in single megabytes on
this repository; what it buys is one rule nothing can drift from: no node is read from two forms, and no render format
is held after it is written.

## Consequences

- Each fidelity's `default_format` in its practice markdown becomes `current`, naming a group (no legacy name kept). Two
  disagree with what the graph reads today and change meaning: Stories scenarios and Clean Engineering model say
  `python` and are read from markdown.
- `PracticeFormats.graph_reads_drawings` goes, with every reading it allowed. `PracticeFormats.keeps_target_by_graph`
  (UX) keeps a target by the graph's model only when the target is the current format; a render file is read from disk.
- `Format.GROUPS` names the diagram group `drawio`, `miro`, `claude_artifact`, and the `canvas` group goes. Each
  fidelity's `outputs` name `claude_artifact` where they named `whiteboard` or `claude_design`, at the same paths, and
  `format_adapters` name the whiteboard and design canvas adapters for `claude_artifact`.
- A node edit writes its current-format file and then draws each render format, as a drawing is drawn after the answer
  today (*DrawnAgain*); a render format that cannot be drawn alone is drawn whole.

## Considered options

- **Keep reading drawings into the graph so a person can edit any format and the graph follows.** Rejected by the
  person: two sources for one node means two parses, two models in memory and a race over which one is right. A drawing
  edit is brought in by Render or Generate instead, once, on purpose.
- **Keep the last render of each drawing to save rendering it again before a rename** (card 2f5349326f11, a third of a
  rename). Rejected: the person wants render formats out of memory at once. The rename reads the drawing from disk and
  pairs its cells by identity, as it does after an idle time today.
- **Keep the text of each drawing to refuse a hand edit.** Replaced by the stamp, which tells the same thing in a hundred
  bytes.

## Questions the person answered (2026-12-13)

1. "Code = python, typescript, script": *script* meant any code language, the ones the repository already holds or the
   ones set in the project's CDD config (decision 4).
2. UX mockup's current format is the UX map, `ux.json` (decision 5).
3. The design canvas is a diagram, as the whiteboard is, and both are Claude artifacts: the diagram group holds drawio,
   Miro and Claude artifact, chosen in the CDD config as languages are for code (decision 4).
4. The word stays *group* (decision 1).
