"""A class model drawing beside a model document is a render format (CDR 0006): the knowledge graph reads the model
document, the fidelity's current format, and holds nothing of the drawing, so a render of the drawing back to markdown
or code reads the drawing from disk while it runs, and keeps nothing of it after."""

from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.drawio.drawio_class_model import DrawIOCleanEngineeringModel
from cdd_guidance.practices.clean_engineering.model.markdown.markdown_class_model import MarkdownCleanEngineeringModel
from harness.graph.rule_fixture import RuleFixture
from harness.guidance.practice_formats import RenderRequest
from harness.markdown.format import Format

_DOCUMENT = ".context/shop-model.md"
_DRAWING = ".context/shop-model.drawio"
_SHOP_MODEL = (
    "# sales\n"
    "\n"
    "## Order\n"
    "\n"
    "------\n"
    "+ number: str\n"
    "----\n"
    "+ add_line(product: str): None\n"
    "\n"
    "## OrderLine\n"
    "\n"
    "------\n"
    "+ quantity: int\n"
)


def _drawing_of(document: str) -> str:
    """The class diagram drawn from document, with Order renamed Purchase on the drawing alone."""
    return DrawIOCleanEngineeringModel().render(MarkdownCleanEngineeringModel().parse(document.replace("## Order\n", "## Purchase\n")))


class HeldReads:
    """Fake: a session graph's reads, noting whether the caller holds them now (``GraphReads.taken``)."""

    def __init__(self) -> None:
        self.is_taken = False

    @contextmanager
    def taken(self):
        self.is_taken = True
        try:
            yield
        finally:
            self.is_taken = False

    def holds_none_of(self, _files: list[Path]) -> bool:
        return False


with description("a class model drawing beside a model document") as self:
    with before.all:
        self.formats = CleanEngineering(fidelity="model").formats

    with context("read into the knowledge graph"):
        with before.all:
            self.fixture = RuleFixture(CleanEngineering, {_DOCUMENT: _SHOP_MODEL, _DRAWING: _drawing_of(_SHOP_MODEL)})
            self.drawing = self.fixture.root / _DRAWING

        with it("should be read by the render itself, never drawn from the graph"):
            expect(self.formats.draws_from_graph(Format("markdown"), [self.drawing])).to(equal(False))

        with it("should give the graph no model of it to draw"):
            expect(self.formats.drawn_in(self.fixture.practice.reading.graph, [self.drawing])).to(equal(None))

        with it("should still draw the model document from the graph"):
            expect(self.formats.draws_from_graph(Format("drawio"), [self.fixture.root / _DOCUMENT])).to(equal(True))

    with context("drawn beside no document the graph reads"):
        with it("should be read by the render itself"):
            expect(self.formats.draws_from_graph(Format("markdown"), [Path(".context/notes.drawio")])).to(equal(False))


    # Card 5133940082ce: a drawing of guidance-panel-model.md drew cards with no link, a set that changed from render to
    # render; the render drew the model after letting the graph's reads go, while a read of other files on another thread
    # (the read of every file, or the links owed after an edit) could hold a class read again and not yet joined to its card.
    with context("drawn for a render of its model document"):
        with it("should be drawn while the graph's reads are held, so a read under way on another thread never shows a class it has not joined to its card yet"):
            fixture = RuleFixture(CleanEngineering, {_DOCUMENT: _SHOP_MODEL})
            formats = CleanEngineering(fidelity="model").formats
            reads = HeldReads()
            formats._practice.session = SimpleNamespace(graph=SimpleNamespace(reads=reads, refresh=lambda files, call=None: None), paths=SimpleNamespace(path_named=Path))
            held_when_drawn: list[bool] = []
            with patch.object(type(formats), "drawn_for", lambda _formats, _format, _graph, _files: held_when_drawn.append(reads.is_taken)):
                formats.graph_drawn(str(fixture.root / _DOCUMENT), RenderRequest(Format("drawio"), source=Format("markdown")))
            expect(held_when_drawn).to(equal([True]))
