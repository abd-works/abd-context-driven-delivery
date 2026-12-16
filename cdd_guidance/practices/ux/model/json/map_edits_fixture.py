"""A bookshop's UX map whose every part holds each fact the map's schema names, and the edits that change each of them
through a node tool, in the order they are made on one project (*MapEdited*): the tool, its arguments, the part of the
map's document it changes and what the part then says. One map, one table and one run serve every fact, kept nested or
as the knowledge graph's slice, so a new fact is one more line of ``EDITS``."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

import cdd_guidance.practices.ux.model.json.every_node_tool_fixture as shop
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import MAP_FILE, ShopProject, graph_read_from
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.markdown.nodes import MarkdownUxMap
from cdd_guidance.practices.ux.model.whiteboard.nodes import WhiteboardUxMap
from harness.graph.graph import Graph

MODEL_FILE = ".context/domain-model.md"
BOOK_TERM = "[Book](../.context/domain-model.md#book-aggregate-root-entity)"
SHELF_TERM = "[Shelf](../.context/domain-model.md#shelf-entity)"
BOOK_TITLE = "[title](../.context/domain-model.md#book-aggregate-root-entity)"
BOOK_PRICE = "[price](../.context/domain-model.md#book-aggregate-root-entity)"
PAGE_FILE, BOARD_FILE, CONTEXT_FILE = "ux/shop.html", "ux/ux.whiteboard", "ux/.context/ux-context.md"
DOMAIN_MODEL = (
    "# Domain Model\n\n## Bookshop | custom\n\n### Book\n\n#### Book <<Aggregate Root>> <<Entity>>\n\n------\n"
    "+ title: String\n+ price: Money\n\n#### Shelf <<Entity>>\n\n------\n+ label: String\n"
)
PICKS_DUNE, OPENS_LIST = "the Customer picks Dune", "the Customer opens the list"


def _screen(name: str, **fields: Any) -> dict:
    return {"name": name, **fields}


_MAP = {
    "name": "Shop", "scope": "[Sell Books](#sell-books)", "position_settings": ["line"], "story_references": ["stories/browse.js"],
    "context": {"notes": ["Cart opens from every screen"], "invariants": ["Tabs share chrome"]},
    "screens": [
        _screen("Book List", shows=[f"[Browse Book List](#{shop.BROWSE})"], shows_scenarios=[shop.SCENARIO_LINK], inactive_tabs=["Basket"],
                domain_terms=[BOOK_TERM], state={"page": "home"},
                interactions=[{"name": OPENS_LIST, "trigger": "open", "pair": {"when": shop.OPENS, "thens": [shop.LISTED, shop.SORTED]}, "state": {"page": "list"}}],
                regions=[
                    {"name": "Books", "controls": [
                        {"name": "Open", "control_type": "button", "states": ["disabled"],
                         "interactions": [{"name": PICKS_DUNE, "trigger": "click", "effect": "the book opens", "destination": {"path": "book-details"},
                                           "pair": {"when": shop.PICKS, "thens": [shop.SHOWN]}, "state": {"page": "book"}}]},
                        {"type": "StoryDemoControl", "name": "Titles", "control_type": "bound-list", "bound_property": BOOK_TITLE, "set_input": "book"},
                        {"name": "Sort", "control_type": "button"}]},
                    {"name": "Filters"}]),
        _screen("Book Details", chrome_of={"path": "book-list"}, state={"page": "book"}),
        _screen("Basket", state={"page": "basket"}),
    ],
}
NESTED = JsonUxMap().parse(json.dumps(_MAP)).save()
FILES = {**shop.FILES, MODEL_FILE: DOMAIN_MODEL, MAP_FILE: NESTED}
LIST, DETAILS, BASKET = "shop/book-list", "shop/book-details", "shop/basket"
OPEN, TITLES, SORT = f"{LIST}/books/open", f"{LIST}/books/titles", f"{LIST}/books/sort"
PICKED = f"{OPEN}/the-customer-picks-dune"


@dataclass(frozen=True)
class MapEdit:
    """One edit of the map: the tool that makes it on the node at path, with arguments, the part of the map's document
    it changes, named from the map down, the field of it and what that field then holds."""

    tool: str
    path: str
    arguments: dict[str, Any]
    part: tuple[str, ...]
    field: str
    holds: Any

    @property
    def said(self) -> str:
        return " ".join([self.tool, self.path, *map(str, self.arguments.values())])


def _field(tool: str, path: str, field: str, value: Any, *part: str, written: str = "") -> MapEdit:
    text = value if isinstance(value, str) else json.dumps(value)
    return MapEdit(f"{tool}.edit_field", path, {"field": field, "text": text}, part, written or field, value)


def _screen_at(path: str) -> dict[str, str]:
    return {"path": path}


EDITS = (
    _field("ux-map", "shop", "scope", "[Browse Books](#sell-books/browse-books)"),
    _field("ux-map", "shop", "position_settings", ["line", "shelf"]),
    _field("ux-map", "shop", "story_references", ["stories/browse.js", "stories/sort.js"]),
    _field("ux-map", "shop", "object_references", ["domain/book.js"]),
    _field("screen", LIST, "inactive_tabs", ["Basket", "Orders"], "Book List"),
    _field("screen", LIST, "domain_concepts", ["Catalogue"], "Book List"),
    MapEdit("screen.relink", LIST, {"relation": "domain_terms", "old": BOOK_TERM, "new": SHELF_TERM}, ("Book List",), "domain_terms", [SHELF_TERM]),
    MapEdit("screen.unlink", DETAILS, {"relation": "chrome_of", "target": LIST}, ("Book Details",), "chrome_of", None),
    MapEdit("screen.link", BASKET, {"relation": "chrome_of", "target": LIST}, ("Basket",), "chrome_of", _screen_at("book-list")),
    MapEdit("screen.relink", BASKET, {"relation": "chrome_of", "old": LIST, "new": DETAILS}, ("Basket",), "chrome_of", _screen_at("book-details")),
    _field("control", OPEN, "states", ["primary"], "Book List", "Books", "Open"),
    MapEdit("control.relink", TITLES, {"relation": "bound_property", "old": BOOK_TITLE, "new": BOOK_PRICE}, ("Book List", "Books", "Titles"), "bound_property", BOOK_PRICE),
    _field("control", TITLES, "set_input", "picked", "Book List", "Books", "Titles"),
    _field("control", TITLES, "item_value", "isbn", "Book List", "Books", "Titles"),
    _field("control", TITLES, "item_label", "{title}", "Book List", "Books", "Titles"),
    _field("interaction", PICKED, "trigger", "double click", "Book List", "Books", "Open", PICKS_DUNE),
    _field("interaction", PICKED, "effect", "Dune is shown", "Book List", "Books", "Open", PICKS_DUNE),
    _field("interaction", PICKED, "state", {"page": "dune"}, "Book List", "Books", "Open", PICKS_DUNE),
    _field("interaction", PICKED, "example_states", {"row-1": {"page": "emma"}}, "Book List", "Books", "Open", PICKS_DUNE, written="examples"),
    MapEdit("interaction.relink", PICKED, {"relation": "destination", "old": DETAILS, "new": BASKET}, ("Book List", "Books", "Open", PICKS_DUNE), "destination", _screen_at("basket")),
    MapEdit("interaction.unlink", PICKED, {"relation": "destination", "target": BASKET}, ("Book List", "Books", "Open", PICKS_DUNE), "destination", None),
    MapEdit("interaction.link", PICKED, {"relation": "destination", "target": BASKET}, ("Book List", "Books", "Open", PICKS_DUNE), "destination", _screen_at("basket")),
    MapEdit("interaction.relink", PICKED, {"relation": "destination", "old": BASKET, "new": DETAILS}, ("Book List", "Books", "Open", PICKS_DUNE), "destination", _screen_at("book-details")),
    MapEdit("interaction.rename", PICKED, {"name": "pick Dune"}, ("Book List", "Books", "Open", "pick Dune"), "effect", "Dune is shown"),
    MapEdit("interaction.move_under", f"{OPEN}/pick-dune", {"parent": LIST}, ("Book List", "pick Dune"), "destination", _screen_at("book-details")),
    MapEdit("interaction.move_before", f"{LIST}/pick-dune", {"other": f"{LIST}/the-customer-opens-the-list"}, ("Book List",), "interactions", ["pick Dune", OPENS_LIST]),
    MapEdit("interaction.move_under", f"{LIST}/pick-dune", {"parent": SORT}, ("Book List", "Books", "Sort"), "interactions", ["pick Dune"]),
    MapEdit("interaction.remove", f"{LIST}/the-customer-opens-the-list", {}, ("Book List",), "interactions", []),
)

"""Each edit of a fact, a link or a place the map's parts hold, in the order they are made."""

REFUSED = (
    MapEdit("control.edit_field", SORT, {"field": "set_input", "text": "book"}, (), "", "FieldNotEditable"),
    MapEdit("screen.link", BASKET, {"relation": "chrome_of", "target": f"{LIST}/books"}, (), "", "LinkNotWritable"),
    MapEdit("interaction.link", PICKED, {"relation": "destination", "target": "shop/no-such-screen"}, (), "", "LinkNotWritable"),
    MapEdit("interaction.move_under", PICKED, {"parent": f"{LIST}/filters"}, (), "", "NodeNotMovable"),
)
"""Each edit a part of the map refuses, and the failure it is refused with."""


def sliced_map() -> str:
    """The map kept as the knowledge graph's slice, as a write of it from the graph writes it."""
    return UxGraphSlice(graph_read_from(FILES, folders={"ddd": "."})).text_of(MAP_FILE)


_PAGE_IS_CURRENT = '{"formats": {"ux.mockup": {"current": "html"}}}\n'


class MapEdited:
    """The map on a project of its own, its board and its UX context beside it, with every edit of EDITS made on
    it in turn from a chat: for each, what it raised, what the part it changes then says, and the formats it left
    failed or waiting; and after the last, the document each format holds and what the graph holds beside a fresh
    read of the files."""

    def __init__(self, ux_map: str = "", edits: tuple[MapEdit, ...] = EDITS) -> None:
        """ux_map is the map's ux.json, nested or the graph's slice; with none, the map is kept in its mockup's page,
        which the project makes the mockup's current format."""
        read = JsonUxMap().parse(NESTED)
        self.file = MAP_FILE if ux_map else PAGE_FILE
        kept = {} if ux_map else {MAP_FILE: None, PAGE_FILE: HtmlUxMap().copy_of(read).save(), ".context/config.json": _PAGE_IS_CURRENT}
        beside = {BOARD_FILE: WhiteboardUxMap().render(read), CONTEXT_FILE: MarkdownUxMap().render(read)}
        self.project = ShopProject(ux_map=ux_map, beside=beside, files={MODEL_FILE: DOMAIN_MODEL, **kept})
        self.refused, self.unlike, self.unwritten = {}, {}, {}
        for edit in edits:
            self._made(edit)

    def _made(self, edit: MapEdit) -> None:
        given = {name: self._at(value) if name == "other" else value for name, value in edit.arguments.items()}
        raised = self.project.call_from_chat(edit.tool, {**self._at(edit.path), **given})
        if raised:
            self.refused[edit.said] = raised
        held = self._held_at(edit, self.document)
        if held != edit.holds:
            self.unlike[edit.said] = held
        behind = {**self.project.failures(), **self.project.behind()}
        if behind:
            self.unwritten[edit.said] = {str(format): str(why) for format, why in behind.items()}

    def refused_as(self) -> list[str]:
        """The name of the failure each refused edit raised, in order."""
        return [why.split(":", 1)[0] for why in self.refused.values()]

    def _at(self, path: str) -> dict[str, str]:
        """How a tool call names the map's node at path."""
        return {**shop.at(path), "file": self.file}

    def said_unlike(self) -> dict[str, tuple]:
        """Each node the graph holds on other lines, or with other links, than a fresh read of the files gives it."""
        held, read = said_of(self.project.graph, self.file), said_of(self.read_again, self.file)
        return {key: (held.get(key), read.get(key)) for key in {*held, *read} if held.get(key) != read.get(key)}

    @staticmethod
    def _held_at(edit: MapEdit, document: dict) -> Any:
        """What the field edit changes holds in document, the names of the parts of a field that holds parts."""
        record = document
        for name in edit.part:
            held = [each for key in ("screens", "regions", "controls", "interactions", "transitions", "content_types", "nav_components") for each in record.get(key, [])]
            record = next((each for each in held if each["name"] == name), {})
        value = record.get(edit.field, [] if edit.field == "interactions" else None)
        return [each["name"] for each in value] if isinstance(value, list) and value and isinstance(value[0], dict) and "name" in value[0] else value

    @property
    def document(self) -> dict:
        """The map as the JSON document its graph's nodes make."""
        return UxGraphSlice(self.project.graph).ux_map_of(self.file).document()

    @property
    def written(self) -> dict:
        """The map as the JSON document a fresh read of its file makes."""
        return UxGraphSlice(self.read_again).ux_map_of(self.file).document()

    @property
    def read_again(self) -> Graph:
        graph = Graph()
        root = self.project.root
        graph.load_files(str(root), ["stories", "ux", "ddd"], ["."])
        return graph

    def text_of(self, file: str) -> str:
        return (self.project.root / file).read_text(encoding="utf-8")


def said_of(graph: Graph, file: str) -> dict[str, Any]:
    """Every node of the map graph holds, by its kind and path, with its line and the nodes each of its edges leads to,
    and, for a step paired with an interaction, the interactions it records."""
    in_graph = graph.practices.named("ux").reading.in_graph
    said = {}
    for node in in_graph.nodes():
        if node.source is None or node.source.file != file:
            continue
        edges: dict[str, list[str]] = {}
        for edge in in_graph.edge_index.leaving(node):
            edges.setdefault(edge.kind, []).append(_named(edge.child))
        said[_named(node)] = {"line": node.source.start_line, "edges": {kind: children if kind in _IN_ORDER else sorted(children) for kind, children in edges.items()}}
    for practice in ("stories", "ddd"):
        for edge in graph.practices.named(practice).reading.in_graph.edge_index.of():
            if edge.kind in ("shownOn", "pairedOn", "domain_terms") and edge.child.practice is not edge.parent.practice:
                said.setdefault(_named(edge.parent), set()).add((edge.kind, _named(edge.child)))
    return said


def _named(node: Any) -> str:
    return f"{node.type} {node.path}"


_IN_ORDER = ("screens", "regions", "controls", "interactions", "transitions", "content_types", "nav_components", "destinations")
