"""BDD spec for MarkdownUxMap - the scope, notes, and invariants channel."""

import json
import sys
from pathlib import Path
from unittest.mock import patch

from expects import contain, equal, expect, raise_error
from mamba import before, context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cdd_guidance.practices.ux.model.markdown.nodes import MarkdownUxMap
from cdd_guidance.practices.ux.model.nodes import ContextLinesNotWritten, ContextNameNotWritten, ContextShapeNotKept
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.rule_fixture import RuleFixture
from harness.graph.write_failures import EditNotSaved

_CONTEXT_FILE = "ux/.context/ux-context.md"
# A context file a person wrote: bullets, a plain line under Notes, which is text, and a bullet under a heading of their own, a note.
_HAND_WRITTEN = ("# UX context\n\nScope: Place New Order\n\n## Invariants\n- Tabs share chrome\n\n## Notes\n- Cart opens from every screen\n\n"
                 "Ask the shop about returns\n\n## Later\n- Gift cards\n")
# A context file a person shaped: an introduction of three lines, a bullet that goes on to a second line with another nested
# under it, a plain line between bullets, bullets nested two deep, a sub heading, numbers, a star and a block of code.
_SHAPED = """# UX context

Scope: Place New Order

The shop sells to walk-in customers only,
so every screen starts at the [Catalog](#catalog)
and none asks for an address.

## Invariants
- Tabs share chrome
  on every screen of the shop
  - The Cart tab shows a count
- Prices show in one currency

## Notes
- Cart opens from every screen
Ask the shop about returns
- Search is on every page
  - It finds a Book by title
    - Accents are ignored

### Printing
The receipt is one page.

```
- not a note
## not a heading
```

## Open questions
1. Do gift cards expire?
2. Who refunds a postal order?
* Is there a wish list?
"""
_SHAPED_INVARIANTS = ["Tabs share chrome on every screen of the shop", "The Cart tab shows a count", "Prices show in one currency"]
_SHAPED_NOTES = ["Cart opens from every screen", "Search is on every page", "It finds a Book by title", "Accents are ignored",
                 "Do gift cards expire?", "Who refunds a postal order?", "Is there a wish list?"]
# A context file a person wrote as plain lines alone, each a note.
_PLAIN = "Cart opens from every screen\n\nTabs share chrome\n"
# The graph reads a UX map only from the current format of a fidelity (CDR 0006), so this project makes markdown the
# information architecture's.
_CONFIG = json.dumps({"formats": {"ux.ia": {"current": "markdown"}}})


class _ContextAlone:
    """A project whose one UX map is the context file text, read into the knowledge graph by the UX practice."""

    def __init__(self, text: str = _HAND_WRITTEN) -> None:
        self.fixture = RuleFixture(Ux, {_CONTEXT_FILE: text, ".context/config.json": _CONFIG})
        self.nodes = self.fixture.practice.reading.in_graph

    @property
    def context(self):
        return next(iter(self.nodes.nodes("UxContext")))

    @property
    def text(self) -> str:
        return (self.fixture.root / _CONTEXT_FILE).read_text(encoding="utf-8")

    @property
    def logged(self) -> list:
        return [change.operation for change in self.nodes.graph.changes.after(0)]

    @property
    def held(self) -> list:
        """Each node of the map on the graph, by its path and the last line it is on, with its notes and invariants."""
        return sorted((node.path, node.source.end_line, node.get_fact("notes"), node.get_fact("invariants")) for kind in ("UxMap", "UxContext") for node in self.nodes.nodes(kind))

    @property
    def read_again(self) -> list:
        return _ContextAlone(self.text).held

    @property
    def as_kept(self) -> tuple:
        """What an edit that is refused leaves as it was: the file, the nodes on the graph and the change log."""
        return self.text, self.held, self.logged


def _rewritten(text: str, notes: list, invariants: list = []) -> str:
    """text, that of a context file, once it is written to read as notes and invariants."""
    return "\n".join(MarkdownUxMap.create().context_rewritten(text.splitlines(), invariants, notes)) + "\n"


def _under(text: str, heading: str) -> list:
    """The lines of text under heading, up to the next heading."""
    lines = text.splitlines()
    at = lines.index(f"## {heading}") + 1
    return lines[at:next((index for index in range(at, len(lines)) if lines[index].startswith("## ")), len(lines))]


with description("a UX map's context written as markdown"):
    with before.each:
        self.source = UxMap.create(name="notes")
        self.source.scope = "Place New Order"
        self.source.context.notes = ["Keep chrome shared across tabs", "Cart opens from every screen"]
        self.source.context.invariants = ["Tab states are separate screens"]
        self.rendered = MarkdownUxMap.create().render(self.source)

    with it("should write the scope, the invariants, and the notes"):
        expect(self.rendered).to(contain(
            "Scope: Place New Order", "- Tab states are separate screens", "- Keep chrome shared across tabs"
        ))

    with context("that is read back"):
        with before.each:
            self.parsed = MarkdownUxMap.create().parse(self.rendered)

        with it("should read back the scope"):
            expect(self.parsed.scope).to(equal("Place New Order"))

        with it("should read back the notes"):
            expect(self.parsed.context.notes).to(equal(self.source.context.notes))

        with it("should read back the invariants"):
            expect(self.parsed.context.invariants).to(equal(self.source.context.invariants))

    with context("that a person wrote as plain lines"):
        with before.each:
            self.parsed = MarkdownUxMap.create().parse(_PLAIN)

        with it("should read each line as a note"):
            expect(self.parsed.context.notes).to(equal(["Cart opens from every screen", "Tabs share chrome"]))

        with it("should write a note reworded, and one added, as the plain lines they are"):
            expect(_rewritten(_PLAIN, ["Cart opens from every page", "Tabs share chrome", "Search is on every page"])).to(
                equal("Cart opens from every page\n\nTabs share chrome\n\nSearch is on every page\n"))

        with it("should refuse an invariant, whose heading would leave the plain lines no longer notes"):
            expect(lambda: _rewritten(_PLAIN, self.parsed.context.notes, ["Prices show in one currency"])).to(raise_error(ContextLinesNotWritten, "lines 1 to 3"))

    with context("that a context file is written with the context's invariants and notes"):
        with before.each:
            held = "# UX context\n\nScope: Place New Order\n\n## Invariants\n- Tabs share chrome\n\n## Notes\n- Cart opens from every screen\n\nAsk the shop about returns\n"
            self.written = MarkdownUxMap.create().context_written(held, ["Prices show in one currency"], ["Search is on every page", "Cart opens from every screen"])

        with it("should write the invariants and notes in place of those the file held"):
            parsed = MarkdownUxMap.create().parse(self.written).context
            expect((parsed.invariants, parsed.notes[:2])).to(equal((["Prices show in one currency"], ["Search is on every page", "Cart opens from every screen"])))

        with it("should keep every other line of the file"):
            expect(self.written.splitlines()).to(contain("# UX context", "Scope: Place New Order", "Ask the shop about returns"))

    with context("that a context file with a plain line between its bullets is written with no invariants"):
        with before.each:
            held = "# UX context\n\n## Invariants\n- Tabs share chrome\nAsk the shop about tabs\n- Prices show in one currency\n\n## Notes\n- Cart opens from every screen\n"
            self.written = MarkdownUxMap.create().context_written(held, [], ["Search is on every page"])

        with it("should keep the plain line under the Invariants heading, with no bullet beside it"):
            expect(_under(self.written, "Invariants")).to(equal(["Ask the shop about tabs", ""]))

        with it("should write the notes in place of those the file held"):
            expect(_under(self.written, "Notes")).to(equal(["- Search is on every page"]))

    with context("that is the one file the map is kept in, its context renamed"):
        with before.all:
            self.alone = _ContextAlone()
            self.before = self.alone.held

        with it("should refuse the rename, naming the file that writes no name"):
            expect(lambda: self.alone.context.rename("Order Notes")).to(raise_error(ContextNameNotWritten, contain(_CONTEXT_FILE, "context")))

        with it("should leave the file, the graph and the change log as they were"):
            expect((self.alone.text, self.alone.held, self.alone.logged)).to(equal((_HAND_WRITTEN, self.before, [])))

    with context("that is the one file the map is kept in, its notes edited"):
        with before.all:
            self.alone = _ContextAlone()
            self.alone.context.edit_field("notes", '["Gift cards", "Search is on every page"]')

        with it("should hold on the graph what a read of the file again gives"):
            expect(self.alone.held).to(equal(self.alone.read_again))

        with it("should keep every line the edit did not change"):
            expect(self.alone.text.splitlines()).to(contain("- Tabs share chrome", "Ask the shop about returns", "- Gift cards", "- Search is on every page"))

    with context("that is the one file the map is kept in, its notes put in another order"):
        with before.all:
            self.alone = _ContextAlone()
            self.alone.context.edit_field("notes", '["Gift cards", "Cart opens from every screen"]')

        with it("should hold on the graph what a read of the file again gives"):
            expect(self.alone.held).to(equal(self.alone.read_again))

    with context("that is the one file the map is kept in, its context removed"):
        with before.all:
            self.alone = _ContextAlone()
            self.alone.context.remove()

        with it("should hold no note or invariant on the graph, as a read of the file again does"):
            context = self.alone.context
            expect((context.get_fact("notes"), context.get_fact("invariants"), self.alone.held)).to(equal(([], [], self.alone.read_again)))

        with it("should keep the file's title, scope and headings"):
            expect([line for line in self.alone.text.splitlines() if line]).to(equal(["# UX context", "Scope: Place New Order", "## Invariants", "## Notes", "Ask the shop about returns", "## Later"]))

        with it("should keep one change in the log"):
            expect(len(self.alone.logged)).to(equal(1))

    with context("that a person shaped with paragraphs, nested bullets, numbers and code"):
        with it("should read each list item as a note or an invariant, with the lines it goes on to"):
            read = MarkdownUxMap.create().parse(_SHAPED).context
            expect((read.invariants, read.notes)).to(equal((_SHAPED_INVARIANTS, _SHAPED_NOTES)))

        with it("should change nothing when its own notes are written back"):
            expect(_rewritten(_SHAPED, _SHAPED_NOTES, _SHAPED_INVARIANTS)).to(equal(_SHAPED))

    with context("that a person shaped, one of its notes reworded"):
        with it("should change that note's line alone, in its own form, whichever form it has"):
            for note, line in [("Cart opens from every screen", "- Cart opens from the header"), ("Accents are ignored", "    - Accents and case are ignored"),
                               ("Who refunds a postal order?", "2. Who refunds a cheque?"), ("Is there a wish list?", "* Is there a gift list?")]:
                was = next(each for each in _SHAPED.splitlines() if each.endswith(note))
                reworded = [line.lstrip(" -*2.") if each == note else each for each in _SHAPED_NOTES]
                expect(_rewritten(_SHAPED, reworded, _SHAPED_INVARIANTS)).to(equal(_SHAPED.replace(was, line)))

        with it("should change only the line whose words changed of an invariant that goes on to a second line"):
            alone = _ContextAlone(_SHAPED)
            alone.context.edit_field("invariants", json.dumps(["Tabs share chrome on every page of the shop", *_SHAPED_INVARIANTS[1:]]))
            expect((alone.text, alone.held)).to(equal((_SHAPED.replace("  on every screen of the shop", "  on every page of the shop"), alone.read_again)))

    with context("that a person shaped, one of its notes moved before another"):
        with before.all:
            self.alone = _ContextAlone(_SHAPED)
            cart, search, title, accents, *questions = _SHAPED_NOTES
            self.alone.context.edit_field("notes", json.dumps([search, title, accents, cart, *questions]))

        with it("should move that note's lines alone, with those nested under it"):
            cart, plain, search = "- Cart opens from every screen\n", "Ask the shop about returns\n", "- Search is on every page\n  - It finds a Book by title\n    - Accents are ignored\n"
            expect(self.alone.text).to(equal(_SHAPED.replace(cart + plain + search, plain + search + cart)))

        with it("should hold on the graph what a read of the file again gives"):
            expect(self.alone.held).to(equal(self.alone.read_again))

    with context("that a person shaped, a note moved away from the note it is nested under"):
        with before.all:
            self.alone = _ContextAlone(_SHAPED)
            self.before = self.alone.as_kept
            cart, search, title, accents, *questions = _SHAPED_NOTES
            self.moved = json.dumps([accents, cart, search, title, *questions])

        with it("should refuse the move, naming the file and the note's lines"):
            line = _SHAPED.splitlines().index("    - Accents are ignored") + 1
            expect(lambda: self.alone.context.edit_field("notes", self.moved)).to(raise_error(ContextShapeNotKept, contain(_CONTEXT_FILE, f"line {line}")))

        with it("should leave the file, the graph and the change log as they were"):
            expect(self.alone.as_kept).to(equal(self.before))

    with context("that a person shaped, its context removed"):
        with before.all:
            self.alone = _ContextAlone(_SHAPED)
            self.alone.context.remove()

        with it("should take out its list items alone, every other line kept"):
            outside, code = _SHAPED.split("```")[0::2], _SHAPED.split("```")[1]
            items = [line for part in outside for line in part.splitlines() if line.strip()[:2] in ("- ", "* ", "1.", "2.")] + ["  on every screen of the shop"]
            expect([line for line in self.alone.text.splitlines() if line]).to(equal([line for line in _SHAPED.splitlines() if line and line not in items]))
            expect(self.alone.text).to(contain(code))

        with it("should hold no note or invariant on the graph, as a read of the file again does"):
            context = self.alone.context
            expect((context.get_fact("notes"), context.get_fact("invariants"), self.alone.held)).to(equal(([], [], self.alone.read_again)))

        with it("should keep a paragraph as text, no note, in a file with no heading over its bullets"):
            written = _rewritten("The shop sells to walk-in customers only.\n\n- Gift cards\n", [])
            expect((written, MarkdownUxMap.create().parse(written).context.notes)).to(equal(("The shop sells to walk-in customers only.\n\n\n## Notes\n", [])))

    with context("that a person shaped, its context removed on a disk that refuses the write"):
        with before.all:
            self.alone = _ContextAlone(_SHAPED)
            self.before = self.alone.as_kept
            with patch.object(self.alone.nodes.graph.file_texts, "write", side_effect=PermissionError(13, "Permission denied", _CONTEXT_FILE)):
                expect(lambda: self.alone.context.remove()).to(raise_error(EditNotSaved, contain(_CONTEXT_FILE)))

        with it("should leave the file, the graph and the change log as they were"):
            expect(self.alone.as_kept).to(equal(self.before))
