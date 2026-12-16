"""Spec support for the graph: counting the graphs code makes, so a spec can say an operation reads no graph back
and builds none of its own; and the state a build leaves each practice in, so a spec can say two graphs hold the same
nodes, edges, and violations, and name each one that differs; and a practice's formats that draw a small model in
draw.io, so a spec can draw a drawing again (*DrawnAgain*) without a practice; and a graph opened again from its save
the one way a graph is opened (*reopened_from_save*); and a big saved graph, of copies of a shop, that ``load_json``
holds as saved (*shop_saved_with_copies*); and a folder's graph opened by names and saved where a spec keeps it
(*saved_by_names_in*)."""

from __future__ import annotations

import json
import threading
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from harness.drawio import DrawioFile
from harness.graph.change_log import ChangeLog
from harness.graph.drawn_ids import DrawnPaths
from harness.graph.graph import Graph, Node, PracticeNodes
from harness.graph.graph_reads import GraphReads
from harness.graph.saved_graph import SavedGraph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.guidance.practice_formats import DrawnPart, Rendered
from harness.markdown.format import Format
from harness.whiteboard import Box

# What a practice's state lists, each sorted, so two states compare entry by entry.
_LISTED = ("nodes", "edges", "violations")


def saved_by_names(folder: Path | str, rules: bool = True, practices: list[str] | None = None) -> Graph:
    """The graph of folder, of the practices called practices or every practice when none are named, opened the one
    way, by names (``load_json``), with every file under folder that a practice reads opened, as views opening its
    nodes read them, and, unless rules is false, every rule run on them, so the facts the rules work out are worked out,
    then saved, as a server holds it before it restarts."""
    folder = Path(folder)
    saved = Graph() if practices is None else Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in practices])
    opened_whole(saved, folder, rules)
    saved.save_json()
    return saved


def saved_by_names_in(folder: Path | str, kept: Path | str) -> Path:
    """The graph of folder opened the one way, by names (``load_json``), with no file opened and no rule run, saved in
    kept, the folder a graph keeps its save in, as a server opened on folder saves it before it restarts: a save in the
    shape the code reads now, for a spec that opens this repository again from its save. The saved file."""
    saving = Graph()
    saving.kept_in = Path(kept)
    saving.load_json(Path(folder))
    return Path(saving.save_json().path)


def opened_whole(graph: Graph, folder: Path | str, rules: bool = False) -> Graph:
    """graph opened on folder the one way, by names (``load_json``), then every file under folder that a practice reads
    opened, as views opening each of its nodes read them, and, when rules is true, every rule run on them; nothing
    saved."""
    folder = Path(folder)
    graph.load_json(folder)
    graph.reads.open_files(sorted(path for path in folder.rglob("*") if path.is_file() and ".git" not in path.parts))
    while rules and graph.reads.run_rules_batch_not_yet_run():
        pass
    return graph


_SHOP_CART = "export class Cart {\n  total() { return 1; }\n  place(a, b, c, d, e, f) { return a; }\n}\n"
_SHOP_TILL = "import { Cart } from './cart';\n\nexport class Till {\n  charge(cart: Cart): number { return cart.total(); }\n}\n"


def shop_saved_with_copies(folder: Path | str, copies: int) -> Path:
    """A shop of two classes written in folder's ``shop/src``, its graph opened by names with every file opened and
    saved, as a server saves it (``save_json``, with the manifest of the files it read), then made to hold copies of the
    shop's Clean Engineering nodes and edges, each copy in a folder of its own: a big saved graph that ``load_json``
    holds as saved, by the one way a restarted server restores it, for a spec that measures that restore or a save after
    it. The saved file."""
    folder = Path(folder)
    shop = folder / "shop" / "src"
    shop.mkdir(parents=True)
    (shop / "cart.ts").write_text(_SHOP_CART, encoding="utf-8")
    (shop / "till.ts").write_text(_SHOP_TILL, encoding="utf-8")
    saved = Path(opened_whole(Graph(), folder).save_json().path)
    document = SavedGraph.from_file(saved).document
    practice = document["practices"]["clean_engineering"]
    nodes, edges = json.dumps(practice["nodes"]), json.dumps(practice["edges"])
    practice["nodes"] = [node for index in range(copies) for node in json.loads(nodes.replace("src/", f"src/copy{index}/"))]
    practice["edges"] = [edge for index in range(copies) for edge in json.loads(edges.replace("src/", f"src/copy{index}/"))]
    return SavedGraph.from_document(document).written_at(saved)


def reopened_from_save(folder: Path | str) -> Graph:
    """The graph of folder as a restarted server opens it: a new graph opened again from the save of the graph
    ``saved_by_names`` makes, holding each node as the save keeps it."""
    saved_by_names(folder)
    reopened = Graph()
    reopened.load_json(Path(folder))
    return reopened


class GraphsMade:
    """Counts the graphs made while it is open."""

    def __init__(self) -> None:
        self.made = 0
        self._init = Graph.__init__

    def __enter__(self) -> GraphsMade:
        counter = self

        def counted(graph, *arguments, **keywords):
            counter.made += 1
            counter._init(graph, *arguments, **keywords)

        Graph.__init__ = counted
        return self

    def __exit__(self, *_exc) -> None:
        Graph.__init__ = self._init


def practice_state(part: PracticeNodes) -> dict:
    """One practice's nodes where they sit with their facts, its edges, and its violations, as a build leaves them."""
    found = part.nodes()
    return {
        "nodes": sorted((node.node_id, node.type, node.source.file, node.source.start_line, node.source.end_line, _facts(node)) for node in found),
        "root": _facts(part.root),
        "edges": sorted((edge.kind, edge.parent.node_id, edge.child.node_id) for edge in part.edge_index.of()),
        "violations": sorted((violation.rule, violation.node_id, violation.message) for node in found for violation in node.rules.violations),
    }


def graph_state(graph: Graph) -> dict[str, dict]:
    """The state of every practice open in graph, by the practice's key."""
    return {key: practice_state(practice.reading.in_graph) for key, practice in graph.practices.opened.items()}


def state_differences(held: dict[str, dict], built: dict[str, dict]) -> dict[str, dict]:
    """Where the graph state held differs from the state built, practice by practice: each node, edge, and violation
    only one of them lists, and the root's facts when they differ; empty when the two are the same."""
    found: dict[str, dict] = {}
    for key in sorted(set(held) | set(built)):
        ours, theirs = held.get(key), built.get(key)
        if ours is None or theirs is None:
            found[key] = {"practice open in only one graph": "held" if theirs is None else "built"}
            continue
        differs = {
            listed: {"only held": sorted(set(ours[listed]) - set(theirs[listed])), "only built": sorted(set(theirs[listed]) - set(ours[listed]))}
            for listed in _LISTED
            if ours[listed] != theirs[listed]
        }
        if ours["root"] != theirs["root"]:
            differs["root"] = {"held": ours["root"], "built": theirs["root"]}
        if differs:
            found[key] = differs
    return found


def _facts(node: Node) -> str:
    """The node's facts as the saved graph writes them."""
    return json.dumps(node.facts, sort_keys=True)


def node_sent(entry: dict) -> dict:
    """The node an answer's entry sends under ``node``, as every view is sent a node."""
    return entry["node"]


class DrawnModel:
    """A model a drawing draws: its nodes, each its path and its label, and the turn of each in the whole model it is
    a part of, which places its cell; a node's own turn in this model when it is the whole."""

    def __init__(self, *nodes: tuple[str, str], turns: tuple[int, ...] = ()) -> None:
        self.nodes = list(nodes)
        self.turns = turns or tuple(range(len(nodes)))


class GraphOfModel:
    """A graph that holds one model of a drawing's file, none when it holds none, counting each model it is given as a
    change (``build.revision``), as a graph counts each change to what it holds; it keeps no Change Log, so it gives no
    last change of one (``changes.last_position`` none), and a rename is drawn from the edit's own path alone."""

    def __init__(self, model: DrawnModel | None) -> None:
        self.build = SimpleNamespace(revision=0)
        self.changes = SimpleNamespace(last_position=None)
        self.model = model

    @property
    def model(self) -> DrawnModel | None:
        return self._model

    @model.setter
    def model(self, model: DrawnModel | None) -> None:
        self._model = model
        self.build.revision += 1


class EditedGraphOfModel(GraphOfModel):
    """A *GraphOfModel* edited as the graph is: with a Change Log whose turn each edit takes, and the reads a refresh
    holds (*GraphReads* ``changing``), which a drawing drawn after an edit's answer lets go of while it renders
    (*WritesAfterAnswer* ``graph_let_go``)."""

    def __init__(self, model: DrawnModel | None) -> None:
        super().__init__(model)
        self.changes = ChangeLog(None)
        self.reads = GraphReads(self)


class DrawingFormats:
    """A practice's formats that draw a *DrawnModel* in draw.io: each node a cell whose id is its path's last part,
    said to draw the node (*DrawnPaths*), at the place its turn gives; counting the renders it makes. A drawing of it
    is drawn again over the drawing as it is, as a class diagram's is (``draws_over_drawing``)."""

    draws_over_drawing = True

    def __init__(self) -> None:
        self.renders = 0
        # How many nodes its renders drew, one for each cell.
        self.nodes_drawn = 0
        # The drawing each render was drawn onto, empty for one drawn onto no drawing.
        self.drawn_onto: list[str] = []
        # Whether each render was made only to say the ids it gives its cells (*DrawnPaths* ``saying_ids_only``).
        self.ids_only: list[bool] = []

    def writing(self, file: str) -> DrawingFormats:
        """These formats, which draw every file the same way: no format of them is chosen by fidelity."""
        return self

    def drawn_for(self, format: Format, graph: GraphOfModel, files: list[Path]) -> DrawnModel | None:
        return graph.model

    def drawn_parts(self, drawn: DrawnModel) -> tuple[DrawnPart, ...] | None:
        """None: a rename is drawn by rendering the whole model."""
        return None

    def part_drawn_alone(self, drawn: DrawnModel, path: str) -> None:
        """None: an edit inside one part is drawn by rendering the whole model."""
        return None

    def render(self, request: Any) -> Rendered:
        self.renders += 1
        self.nodes_drawn += len(request.drawn.nodes)
        self.drawn_onto.append(str(request.previous))
        self.ids_only.append(DrawnPaths.is_saying_ids_only())
        drawing = DrawioFile()
        page = drawing.add_page("Model", "model")
        for turn, (path, label) in zip(request.drawn.turns, request.drawn.nodes):
            cell = f"n--{path.rsplit('/', 1)[-1]}"
            DrawnPaths.drawn(cell, path)
            page.add(cell, label, "rounded=1;", Box(40 + 200 * turn, 40, 160, 60))
        return Rendered(request.format, drawing.save())


class KeepingFormats(DrawingFormats):
    """*DrawingFormats* of a practice whose render onto a drawing keeps each cell the drawing holds that the model does
    not draw, read by its words as something a person drew, as the UX map's does (``UxMap.keep_what_only``): a cell
    drawn under its old name is drawn again beside the cell of the new one, so its drawings are drawn again onto no
    drawing (``draws_over_drawing``)."""

    draws_over_drawing = False

    def render(self, request: Any) -> Rendered:
        drawn = request.drawn
        if not str(request.previous).strip():
            return super().render(request)
        labels = {label for _path, label in drawn.nodes}
        kept = [(f"kept/{cell.label.lower()}", cell.label) for cell in DrawioFile.from_text(request.previous).whole.cells
                if cell.is_vertex and cell.id.startswith("n--") and cell.label not in labels]
        return super().render(replace(request, drawn=DrawnModel(*drawn.nodes, *kept)))


class HeldApartFormats(DrawingFormats):
    """*DrawingFormats* that render a model apart from the graph (``drawn_apart``), as a drawing drawn after an edit's
    answer renders it with the graph let go, each such render held, once ``hold`` is called, until ``let_render`` is."""

    def __init__(self) -> None:
        super().__init__()
        self.rendering = threading.Event()
        self._released = threading.Event()
        self._released.set()

    def hold(self) -> None:
        """Hold each render made apart from the graph until ``let_render``."""
        self._released.clear()

    def let_render(self) -> None:
        self._released.set()

    def drawn_apart(self, drawn: DrawnModel) -> _RenderedApart:
        return _RenderedApart(self)


class _RenderedApart:
    """The render of *HeldApartFormats* made apart from the graph: it says it is rendering, then waits until let."""

    # How long a held render waits before it goes on, so a spec that never lets it fails rather than hangs.
    _WAIT_SECONDS = 5.0

    def __init__(self, formats: HeldApartFormats) -> None:
        self._formats = formats

    def render(self, request: Any) -> Rendered:
        self._formats.rendering.set()
        self._formats._released.wait(self._WAIT_SECONDS)
        return self._formats.render(request)


class PartDrawingFormats(DrawingFormats):
    """*DrawingFormats* that say the parts a drawing shows, each a node by its path and its label, and the part of the
    model at a path, which a removal's cells are found by rendering alone."""

    def drawn_parts(self, drawn: DrawnModel) -> tuple[DrawnPart, ...]:
        return tuple(DrawnPart(path, label) for path, label in drawn.nodes)

    def part_drawn(self, drawn: DrawnModel, path: str) -> DrawnModel:
        return DrawnModel(*[node for node in drawn.nodes if node[0] == path or node[0].startswith(path + "/")])


