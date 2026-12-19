"""A persistent node's edit drawn in the drawing beside its file, the node's place in a format besides the file its
tools named it by (card b3e79d76700a), and the fidelities that write it in a format (card aac13bd4087f)."""

import os
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.change_log import NodeChange
from harness.graph.drawn_again import DrawnAgain
from harness.graph.drawn_mark import DrawnMark
from harness.graph.file_texts import FileChangedOutside, FileTexts
from harness.graph.location import Location
from harness.graph.removal_places import RemovalPlaces
from harness.graph.render_stamps import RenderStamps
from harness.graph.spec_support import DrawingFormats, DrawnModel, GraphOfModel
from harness.installation.repository_toolsets import RepositoryToolsets
from harness.markdown.format import Format

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices
from cdd_guidance.practices.clean_engineering.model.ooad_node import OoadNode  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402


class _GraphNode:
    """The node of the knowledge graph a persistent node stands on: its path, where it is written by format, and its
    practice, whose reading places each of its files, by its path from the practice's root, at a fidelity."""

    def __init__(self, path: str, places: dict[str, Location], fidelity_of: dict[str, str] | None = None) -> None:
        self.path = path
        self.places = places
        at = dict(fidelity_of or {})
        self.practice = type("Practice", (), {
            "reading": type("Reading", (), {"fidelity_written_at": lambda reading, file: at.get(file, "")})(),
        })()


class _Fidelity:
    """A fidelity of the node's practice: its name, and the formats the session switched on for it."""

    def __init__(self, name: str, chosen: tuple[str, ...] = ("markdown", "python")) -> None:
        self.name = name
        self.session_output = type("SessionOutput", (), {"chosen_formats": list(chosen)})()


class _Graph(GraphOfModel):
    """The graph a node persists on: the model it holds of the node's file, the text it keeps of each file its nodes are
    written in, each file it was told was written through that text, and the stamp of each drawing it drew."""

    def __init__(self, model: DrawnModel) -> None:
        super().__init__(model)
        self.texts_written: list[Path] = []
        self.file_texts = FileTexts(written=self.texts_written.append)
        self.render_stamps = RenderStamps()


def _node(graph: _Graph, formats: DrawingFormats, drawn: tuple[Path, Path] | None, standing: _GraphNode, fidelities: "list[_Fidelity] | None" = None) -> OoadNode:
    """A class node of the file cart.md that persists on graph, drawn by formats in the drawing drawn beside it, standing
    on standing, written by fidelities, BDD's by default."""
    kind = type("DrawnNode", (OoadNode,), {
        "persisted_on": property(lambda self: graph),
        "_practice": property(lambda self: type("Practice", (), {"formats": formats, "key": "bdd", "fidelities": ()})()),
        "change_file": property(lambda self: "cart.md"),
        "_source_root": property(lambda self: drawn[1].parent if drawn else Path()),
        "_drawn_in": lambda self, format: drawn,
        "fidelities_writing": property(lambda self: fidelities or FIDELITIES),
    })
    node = kind("Cart", 1)
    node.__dict__["_stands_on"] = standing
    return node


# The fidelities of the node's practice, as BDD's: a spec's describe tree at behavior, its bodies at development.
FIDELITIES = [_Fidelity("behavior"), _Fidelity("realization"), _Fidelity("development")]
# The same, with the drawing's format switched on for the behavior fidelity.
DRAWN_FIDELITIES = [_Fidelity("behavior", ("markdown", "python", "drawio")), _Fidelity("realization"), _Fidelity("development")]


def _renamed(kept: dict | None) -> NodeChange:
    """A rename of the node at m/order, keeping what the drawing drew before it, when kept is given."""
    return NodeChange("Cart", "m/order", "cart.md", "rename", written_at=RemovalPlaces(drawings={"drawio": kept} if kept else {}))


with description("a persistent node drawn in the drawing beside its file") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        self.file, self.drawing = self.root / "cart.md", self.root / "cart.drawio"
        self.file.write_text("# Cart\n", encoding="utf-8")
        self.formats = DrawingFormats()
        self.graph = _Graph(DrawnModel(("m/order", "Order"), ("m/line", "Line")))
        DrawnAgain(self.graph.render_stamps, self.drawing, Format("drawio")).drawn_from_graph(self.formats, self.graph, [self.file])
        self.kept = DrawnAgain(self.graph.render_stamps, self.drawing, Format("drawio")).before(self.formats, self.graph, self.file, self.root, "m/order").said()
        self.graph.model = DrawnModel(("m/purchase", "Purchase"), ("m/line", "Line"))

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that is renamed, its change keeping what the drawing drew before"):
        with before.each:
            node = _node(self.graph, self.formats, (self.drawing, self.file), _GraphNode("m/purchase", {}))
            self.written = node._drawn_renamed("drawio", _renamed(self.kept))

        with it("should say it drew the rename"):
            expect(self.written).to(equal(True))

        with it("should give the renamed node's cell its new id"):
            expect(self.drawing.read_text(encoding="utf-8")).to(contain('id="n--purchase"'))

        # CDR 0006: the graph keeps no text of a drawing, only the stamp of what it wrote there.
        with it("should write the drawing through its stamp, keeping no text of it"):
            expect(self.graph.texts_written).to(equal([]))

    with context("that is renamed once a person changed the drawing by hand"):
        with before.each:
            self.edited = self.drawing.read_text(encoding="utf-8").replace('value="Line"', 'value="Row"')
            self.drawing.write_text(self.edited, encoding="utf-8")
            self.node = _node(self.graph, self.formats, (self.drawing, self.file), _GraphNode("m/purchase", {}))

        with it("should refuse to draw over the hand edit"):
            expect(lambda: self.node._drawn_renamed("drawio", _renamed(self.kept))).to(raise_error(FileChangedOutside))

    with context("that is renamed, its change keeping nothing of the drawing"):
        with it("should not draw it, since it cannot tell the node's cells apart"):
            node = _node(self.graph, self.formats, (self.drawing, self.file), _GraphNode("m/purchase", {}))
            expect(node._drawn_renamed("drawio", _renamed(None))).to(equal(False))

    # Card e2a3eca59432: a drawing a tool drew before tools marked their draws, brought back by git, was read as a
    # person's edit, and the merge kept its old cards over the model's (apps-model.drawio, 16:11).
    with context("edited while its drawing is a tool's draw from before tools marked their draws"):
        with before.each:
            self.graph.model = DrawnModel(("m/order", "Order"), ("m/line", "Line"))
            stamp = self.drawing.stat().st_mtime_ns + 1_000_000_000
            self.drawing.write_bytes(DrawnMark(self.drawing.read_text(encoding="utf-8")).unmarked.encode("utf-8"))
            os.utime(self.drawing, ns=(stamp, stamp))
            node = _node(self.graph, self.formats, (self.drawing, self.file), _GraphNode("m/order", {}), DRAWN_FIDELITIES)
            node._with_places_kept(NodeChange("Cart", "m/order", "cart.md", "edit_description", {"description": "Holds lines."}))

        with it("should take the drawing for the tool's draw before the edit"):
            expect(self.graph.render_stamps.changed_by_hand(self.drawing)).to(equal(False))

    # Card c03d9fe96bb4: a story's rename drew the story map's drawings for 8 s to take them, under the lock, with
    # drawio switched off for the session.
    with context("edited while its drawing is a tool's draw from before tools marked their draws, with drawio switched off for every fidelity of its practice"):
        with before.each:
            self.graph.model = DrawnModel(("m/order", "Order"), ("m/line", "Line"))
            stamp = self.drawing.stat().st_mtime_ns + 1_000_000_000
            self.drawing.write_bytes(DrawnMark(self.drawing.read_text(encoding="utf-8")).unmarked.encode("utf-8"))
            os.utime(self.drawing, ns=(stamp, stamp))
            node = _node(self.graph, self.formats, (self.drawing, self.file), _GraphNode("m/order", {}))
            node._with_places_kept(NodeChange("Cart", "m/order", "cart.md", "edit_description", {"description": "Holds lines."}))

        with it("should leave the drawing as it is, drawing nothing to take it"):
            expect(self.graph.render_stamps.changed_by_hand(self.drawing)).to(equal(True))

    with context("edited while a person's edit of its drawing carries no mark"):
        with it("should keep the drawing the person's"):
            self.graph.model = DrawnModel(("m/order", "Order"), ("m/line", "Line"))
            stamp = self.drawing.stat().st_mtime_ns + 1_000_000_000
            self.drawing.write_bytes(DrawnMark(self.drawing.read_text(encoding="utf-8")).unmarked.replace('value="Line"', 'value="Row"').encode("utf-8"))
            os.utime(self.drawing, ns=(stamp, stamp))
            node = _node(self.graph, self.formats, (self.drawing, self.file), _GraphNode("m/order", {}), DRAWN_FIDELITIES)
            node._with_places_kept(NodeChange("Cart", "m/order", "cart.md", "edit_description", {"description": "Holds lines."}))
            expect(self.graph.render_stamps.changed_by_hand(self.drawing)).to(equal(True))

    with context("with no drawing beside its file"):
        with it("should pass, having nothing to draw"):
            node = _node(self.graph, self.formats, None, _GraphNode("m/purchase", {}))
            expect(node._drawn_renamed("drawio", _renamed(self.kept))).to(equal(True))


with description("a persistent node's place in a format besides the file its tools named it by") as self:
    with before.each:
        self.graph = _Graph(DrawnModel())

    with context("written in another file of the format"):
        with it("should be its place in that file"):
            card = Location("cart-model.md", 4, 9)
            node = _node(self.graph, DrawingFormats(), None, _GraphNode("cart", {"python": Location("cart.py", 1, 20), "markdown": card}))
            expect(node._other_place_in("markdown")).to(equal(card))

    with context("written in the format only in the file its tools named it by"):
        with it("should be none"):
            node = _node(self.graph, DrawingFormats(), None, _GraphNode("cart", {"markdown": Location("cart.md", 1, 3)}))
            expect(node._other_place_in("markdown")).to(equal(None))

    with context("written in no file of the format"):
        with it("should be none"):
            node = _node(self.graph, DrawingFormats(), None, _GraphNode("cart", {"markdown": Location("cart.md", 1, 3)}))
            expect(node._other_place_in("drawio")).to(equal(None))


with description("the fidelities that write a persistent node in a format") as self:
    with before.each:
        self.graph = _Graph(DrawnModel())
        places = {"markdown": Location(".context/cart-realization.md", 3, 9), "python": Location("cart_spec.py", 4, 12)}
        at = {".context/cart-realization.md": "realization", "cart_spec.py": "development"}
        self.node = _node(self.graph, DrawingFormats(), None, _GraphNode("cart/that-is-empty", places, at))
        self.named = lambda format: [fidelity.name for fidelity in self.node.fidelities_writing_in(format)]

    with context("placed in a file of the format its practice places at a fidelity"):
        with it("should be that fidelity alone"):
            expect(self.named("python")).to(equal(["development"]))

    with context("placed in no file of the format, as a drawing beside its file is"):
        with it("should be every fidelity of its practice"):
            expect(self.named("drawio")).to(equal(["behavior", "realization", "development"]))

    with context("placed in a file of the format its practice places at no fidelity"):
        with it("should be every fidelity of its practice"):
            node = _node(self.graph, DrawingFormats(), None, _GraphNode("cart", {"python": Location("cart_spec.py", 4, 12)}))
            expect([fidelity.name for fidelity in node.fidelities_writing_in("python")]).to(equal(["behavior", "realization", "development"]))

    # Card 10757da7e607: DDD's code of classes with no bodies is at the model fidelity, which the session gave markdown
    # alone, and python only to tactics, so a stereotype set on a class was never written in its code.
    with context("placed in a file at a fidelity the session switched the format off for"):
        with it("should be every fidelity of its practice, so one with the format switched on writes it"):
            model, tactics = _Fidelity("model", ("markdown",)), _Fidelity("tactics", ("python",))
            node = _node(self.graph, DrawingFormats(), None, _GraphNode("order", {"python": Location("order.py", 1, 20)}, {"order.py": "model"}), [model, tactics])
            expect([fidelity.name for fidelity in node.fidelities_writing_in("python")]).to(equal(["model", "tactics"]))


def _class_written_in(root: Path, files: list[str]) -> OoadNode:
    """A class node whose tools name it by the model document other-model.md in m/.context, written also in each of
    files, from root; the module m's model drawing, m/.context/m-model.drawio, drawn from m/.context/m-model.md, is
    the drawing beside its code m/cart.py, as a module's code is drawn in its model's drawing."""
    module_drawing = root / "m" / ".context" / "m-model.drawio"
    kind = type("ModuleClass", (OoadNode,), {
        "written_file": property(lambda self: root / "m" / ".context" / "other-model.md"),
        "_other_files_written": lambda self: [root / file for file in files],
        "_drawing_beside": lambda self, file, format: module_drawing if file.suffix == ".py" else None,
    })
    return kind("Cart", 1)


# GitHub #193: a class's stereotypes set on its card in harness/graph/.context/change-log-persistence-model.md drew the
# module's graph-model.drawio again from graph-model.md, a document that holds no card of the class, rewriting the whole
# drawing and holding a server thread for over a minute.
with description("the drawing a persistent node's edit draws again, in the module its code sits in") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        context_folder = self.root / "m" / ".context"
        context_folder.mkdir(parents=True)
        for name in ("m-model.drawio", "m-model.md", "other-model.md"):
            (context_folder / name).write_text("", encoding="utf-8")
        (self.root / "m" / "cart.py").write_text("class Cart:\n    pass\n", encoding="utf-8")

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("whose module's model document holds no card of it"):
        with it("should be none, since that drawing draws nothing of it"):
            expect(_class_written_in(self.root, ["m/cart.py"])._drawn_in("drawio")).to(equal(None))

    with context("whose module's model document holds its card"):
        with it("should be the module's drawing, drawn from that document"):
            drawn = _class_written_in(self.root, ["m/cart.py", "m/.context/m-model.md"])._drawn_in("drawio")
            expect(drawn).to(equal((self.root / "m" / ".context" / "m-model.drawio", self.root / "m" / ".context" / "m-model.md")))
