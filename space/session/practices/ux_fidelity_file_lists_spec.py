"""The files UX's ia and mockup fidelities list in a session, by the fidelity each file's UX map shows: a map with only
screens, regions and transitions is information architecture, and one whose screens hold controls is a mockup, whatever
the file is called, once the session's knowledge graph has read it. A drawing or board that draws no UX screen, such as
another practice's drawing in an epic's .context, is no UX fidelity's, though UX's patterns name it. The graph reads a map
only from UX's current format (CDR 0006), so the first project makes the diagram group, drawn in draw.io and as a board,
UX's current format, and the mockup's HTML page mockup's. In the second, UX is read from its UX map, ux.json, so a
drawing, a board and a page are only rendered: a fidelity lists one only when the graph's render stamps say that
fidelity's render drew it, never by reading it, so an HTML page no UX render wrote is no UX fidelity's, though mockup's
{epic}/{screen}.html names every page in an epic's folder."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from cdd_guidance.practices.ux.model.drawio.nodes import DrawioUxMap
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.nodes import Control, Region, Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.model.whiteboard.nodes import WhiteboardUxMap
from harness.graph.render_stamps import RenderedBy
from space.session import Sessions
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FIDELITIES = ("ia", "mockup")
# The project's format settings: UX's maps are read from its drawings and boards, and the mockup's from its HTML pages
# too, not from ux.json.
_CONFIG = '{"formats": {"ux": {"current": "diagram", "diagram": ["drawio", "claude_artifact"]}, "ux.mockup": {"current": "html"}}}\n'


def _bookshop(with_controls: bool) -> UxMap:
    """Book Details, whose region Add To Cart holds Quantity when with_controls."""
    ux_map = UxMap.create("Bookshop")
    details = Screen("Book Details", 0)
    region = Region("Add To Cart", 0)
    if with_controls:
        region.append_control(Control("Quantity", 0))
    details.append_region(region)
    ux_map.append_screen(details)
    return ux_map


def _files() -> dict[str, str]:
    """Each file of the session's folder, by its path from the folder."""
    ia, mockup = _bookshop(False), _bookshop(True)
    return {
        # The information architecture saved under a mockup's name, and a mockup saved under the information
        # architecture's: each belongs where its map says, not where its name says.
        "shop/.context/browse-books.drawio": DrawioUxMap.create().render(ia),
        "shop/.context/browse-books.whiteboard": WhiteboardUxMap.create().render(ia),
        "shop/.context/information-architecture.drawio": DrawioUxMap.create().render(mockup),
        "shop/buy-a-book.html": HtmlUxMap.create().render(mockup),
        # A drawing and a board that draw no UX screen: another practice's, as every practice draws in these formats.
        "shop/.context/story-map.drawio": '<mxfile><diagram name="Story Map"><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>\n',
        "shop/.context/story-map.whiteboard": '{"elements": []}\n',
    }


def _listed(session, fidelity: str) -> list[str]:
    """The files the UX fidelity lists in session that are there, by their path from the project."""
    written = session.practice("ux").fidelities[fidelity].session_output.written
    return sorted(entry.path.replace("\\", "/") for entries in written.files().values() for entry in entries if entry.exists)


def _held(session, work: Path, name: str) -> list[str]:
    """The UX fidelities that hold the file name, as a page that sorts files by fidelity asks."""
    return [fidelity for fidelity in _FIDELITIES if session.practice("ux").fidelities[fidelity].session_output.written.holds(work / name)]


with description("the files UX's fidelities list in a session working in a folder of its own") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="ux-fidelity-file-lists-")).resolve()
        (self.repo / ".git").mkdir()
        (self.repo / ".context").mkdir()
        (self.repo / ".context" / "config.json").write_text(_CONFIG, encoding="utf-8")
        self.work = self.repo / "work"
        for name, text in _files().items():
            (self.work / name).parent.mkdir(parents=True, exist_ok=True)
            (self.work / name).write_text(text, encoding="utf-8")
        Sessions(self.repo).switch("alpha", self.work, create=True)
        self.session = Sessions(self.repo).current()
        self.session.graph.load_working_copy(str(self.work), {"ux": str(self.work)}, force=True)
        self.after_read = {fidelity: _listed(self.session, fidelity) for fidelity in _FIDELITIES}
        self.held_after_read = {name: _held(self.session, self.work, name) for name in _files()}

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with context("that its graph has read"):
        with it("should list the drawing and board whose map holds no control at ia"):
            expect(self.after_read["ia"]).to(equal(["work/shop/.context/browse-books.drawio", "work/shop/.context/browse-books.whiteboard"]))

        with it("should list the drawing and page whose map holds a control at mockup, and no drawing or board that draws no UX screen"):
            expect(self.after_read["mockup"]).to(equal(["work/shop/.context/information-architecture.drawio", "work/shop/buy-a-book.html"]))

        with it("should hold each file at the fidelity its map shows, and a drawing or board that draws no UX screen at none"):
            expect(self.held_after_read).to(equal(_HELD))


def _drawings_read_from_the_map() -> dict[str, str]:
    """Each file of a session's folder whose UX is read from its UX map, ux.json, so every drawing is only rendered."""
    return {
        # Drawn by UX's renders: the information architecture's drawing at ia, and Book Details' drawing at mockup.
        "shop/.context/information-architecture.drawio": DrawioUxMap.create().render(_bookshop(False)),
        "shop/.context/book-details.drawio": DrawioUxMap.create().render(_bookshop(True)),
        # Another practice's drawing, which mockup's {epic}/.context/{screen}.drawio names too.
        "shop/.context/story-map.drawio": '<mxfile><diagram name="Story Map"><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>\n',
        # A drawing of UX's no render of this graph drew, such as one a person saved there.
        "shop/.context/checkout.drawio": DrawioUxMap.create().render(_bookshop(True)),
        # Book Details' page, drawn by mockup's render, and a page no UX render wrote, such as one a person saved there.
        "shop/book-details.html": HtmlUxMap.create().render(_bookshop(True)),
        "shop/checkout.html": HtmlUxMap.create().render(_bookshop(True)),
    }


# The drawings and pages a UX render drew, each with the fidelity whose render it was.
_STAMPED = {
    "shop/.context/information-architecture.drawio": "ia",
    "shop/.context/book-details.drawio": "mockup",
    "shop/book-details.html": "mockup",
}


with description("the files UX's fidelities list in a session whose UX is read from its UX map, ux.json") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="ux-render-stamped-lists-")).resolve()
        (self.repo / ".git").mkdir()
        self.work = self.repo / "work"
        for name, text in _drawings_read_from_the_map().items():
            (self.work / name).parent.mkdir(parents=True, exist_ok=True)
            (self.work / name).write_text(text, encoding="utf-8")
        Sessions(self.repo).switch("alpha", self.work, create=True)
        self.session = Sessions(self.repo).current()
        self.session.graph.load_working_copy(str(self.work), {"ux": str(self.work)}, force=True)
        stamps = self.session.graph.render_stamps
        for name, fidelity in _STAMPED.items():
            stamps.stamp(self.work / name, (self.work / name).read_text(encoding="utf-8"), RenderedBy("ux", fidelity))
        self.listed = {fidelity: _listed(self.session, fidelity) for fidelity in _FIDELITIES}
        self.held = {name: _held(self.session, self.work, name) for name in _drawings_read_from_the_map()}

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with context("that a UX render stamped some of its drawings"):
        with it("should list at ia only the drawing ia's render stamped"):
            expect([file for file in self.listed["ia"] if file.endswith(".drawio")]).to(equal(["work/shop/.context/information-architecture.drawio"]))

        with it("should list at mockup only the drawing mockup's render stamped, and no other practice's drawing"):
            expect([file for file in self.listed["mockup"] if file.endswith(".drawio")]).to(equal(["work/shop/.context/book-details.drawio"]))

        with it("should list at mockup only the page mockup's render stamped"):
            expect([file for file in self.listed["mockup"] if file.endswith(".html")]).to(equal(["work/shop/book-details.html"]))

        with it("should list no page at ia"):
            expect([file for file in self.listed["ia"] if file.endswith(".html")]).to(equal([]))

        with it("should hold each drawing and page at the fidelity whose render stamped it, and one no UX render stamped at none"):
            expect(self.held).to(equal({
                "shop/.context/information-architecture.drawio": ["ia"],
                "shop/.context/book-details.drawio": ["mockup"],
                "shop/.context/story-map.drawio": [],
                "shop/.context/checkout.drawio": [],
                "shop/book-details.html": ["mockup"],
                "shop/checkout.html": [],
            }))


_HELD = {
    "shop/.context/browse-books.drawio": ["ia"],
    "shop/.context/browse-books.whiteboard": ["ia"],
    "shop/.context/information-architecture.drawio": ["mockup"],
    "shop/buy-a-book.html": ["mockup"],
    "shop/.context/story-map.drawio": [],
    "shop/.context/story-map.whiteboard": [],
}
