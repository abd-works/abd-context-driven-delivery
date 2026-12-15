"""A field of a persistent node written by the one operation the base node gives every kind: its text read as the type
its kind says the field holds, written on the node's own lines by its format's adapter, and taken by the knowledge
graph as a read of those lines gives it. A class card of Clean Engineering stands for every kind whose format renders
its own span (card 64f2e3cf61c3)."""

import shutil
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownOoadClass
from harness.graph.edit_write import EditWrite
from harness.graph.field_text import FieldNotEditable, FieldTextUnreadable
from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MODEL = "shop/.context/shop-model.md"
_CARD = """# shop

## Cart <<Entity>>

What a customer fills.

+ books: list[Book]
----
+ add(book: Book): None
"""


class _FieldsEdited(MarkdownOoadClass):
    """A class card whose kind declares fields for the base node's field edit."""

    editable_fields = {"description": str, "stereotypes": list, "settings": dict}
    fact_tools = {"bases": "set_bases"}
    facts_not_edited = {"usedBy": "derived: read from the classes that name it"}


class _CardOnGraph:
    """A class card read into a knowledge graph of its own, its class standing as a kind whose fields are edited."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made())
        self._file = self.root / _MODEL
        self._file.parent.mkdir(parents=True)
        self._file.write_text(_CARD, encoding="utf-8", newline="\n")
        self.node = self._read()
        self.card = _FieldsEdited("Cart", 1).standing_on(self.node)

    def _read(self):
        graph = Graph()
        graph.load_files(str(self.root), ["clean_engineering"], [_MODEL])
        return next(node for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass") if node.name == "Cart")

    @property
    def text(self) -> str:
        return self._file.read_text(encoding="utf-8")

    def fact(self, name: str) -> object:
        return self.node.get_fact(name)

    def fact_read_afresh(self, name: str) -> object:
        return self._read().get_fact(name)

    def removed(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def _refusal(edit) -> str:
    """What the refusal edit raises says."""
    try:
        edit()
    except (FieldNotEditable, FieldTextUnreadable) as refused:
        return str(refused)
    return ""


with description("a persistent node whose kind declares the fields its tools edit"):
    with before.each:
        self.on = _CardOnGraph()

    with after.each:
        self.on.removed()

    with context("that has a text field edited"):
        with before.each:
            self.on.card.field_edited("description", "What a customer buys.")

        with it("should write the text on its own lines, every other line as it was"):
            expect(self.on.text).to(equal(_CARD.replace("What a customer fills.", "What a customer buys.")))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.fact("description")).to(equal(self.on.fact_read_afresh("description")))

    with context("that has a list field edited"):
        with before.each:
            self.on.card.field_edited("stereotypes", '["Aggregate Root"]')

        with it("should write each value of the list on its own lines"):
            expect(self.on.text).to(contain("## Cart <<Aggregate Root>>"))

        with it("should hold on the graph what a fresh read of the file gives"):
            expect(self.on.fact("stereotypes")).to(equal(self.on.fact_read_afresh("stereotypes")))

    with context("that has a list field edited with text that is no JSON list"):
        with it("should refuse it, naming the type the field holds"):
            expect(lambda: self.on.card.field_edited("stereotypes", "Aggregate Root")).to(raise_error(FieldTextUnreadable, contain("a JSON list")))

        with it("should leave the file as it was"):
            _refusal(lambda: self.on.card.field_edited("stereotypes", "Aggregate Root"))
            expect(self.on.text).to(equal(_CARD))

    with context("that has a mapping field edited with a JSON list"):
        with it("should refuse it, naming the type the field holds"):
            expect(lambda: self.on.card.field_edited("settings", "[]")).to(raise_error(FieldTextUnreadable, contain("a JSON object")))

    with context("that is asked for a field its kind does not declare"):
        with it("should name the fields it edits"):
            expect(_refusal(lambda: self.on.card.field_edited("colour", "red"))).to(contain("description, stereotypes, settings"))

    with context("that is asked for a field another of its tools edits"):
        with it("should name that tool"):
            expect(_refusal(lambda: self.on.card.field_edited("bases", "[]"))).to(contain("set_bases"))

    with context("that is asked for a field the graph works out from the source"):
        with it("should say where the field comes from"):
            expect(_refusal(lambda: self.on.card.field_edited("usedBy", "[]"))).to(contain("derived: read from the classes that name it"))

    with it("should have a field edit drawn again in each drawing"):
        expect(self.on.card.writes_edit_in("drawio", "edit_field")).to(equal(EditWrite.DRAWN_AGAIN))

    with it("should have a field edit rendered in its own file"):
        expect(self.on.card.writes_edit_in("markdown", "edit_field")).to(equal(EditWrite.RENDERED))


with description("a persistent node whose kind declares no field"):
    with before.each:
        self.on = _CardOnGraph()

    with after.each:
        self.on.removed()

    with it("should refuse a field edit, saying it has none to edit"):
        card = MarkdownOoadClass("Cart", 1).standing_on(self.on.node)
        expect(_refusal(lambda: card.field_edited("description", "x"))).to(contain("no field"))
