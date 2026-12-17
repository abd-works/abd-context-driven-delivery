"""A node of a UX map edited in its JSON document: the screen, region or control's one record read and rendered by the
JSON adapter before and after the edit, only the lines the edit changed written, and the knowledge graph holding what a
fresh read of the file holds."""

import json
from pathlib import Path

from expects import be_below, be_none, be_true, contain, equal, expect, raise_error
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap, RecordSpan
from cdd_guidance.practices.ux.model.nodes import SCREEN_REFERENCE_KINDS, Control, Screen
from harness.graph.field_text import FieldNotEditable, FieldTextUnreadable
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.change_log import NodeChange
from harness.graph.edge import NAMED_ON_FACT
from harness.graph.node_add import NodeAddRefused
from harness.graph.persistent_node import OwnLinesNotWritten
from harness.graph.rule_fixture import RuleFixture

_MAP_FILE = "ux/ux.json"
# The ordering map as the JSON adapter writes it, every field of every record on a line of its own.
_MAP = JsonUxMap().parse((Path(__file__).resolve().parents[1] / "_examples" / "trip" / "ordering-ux-map.json").read_text(encoding="utf-8")).save()
_LINES = _MAP.splitlines()
# The ordering map as a person wrote it, whose controls write no bound property, a line the adapter's render writes.
_WRITTEN_BY_HAND = (Path(__file__).resolve().parents[1] / "_examples" / "trip" / "ordering-ux-map.json").read_text(encoding="utf-8")


class _EditedMap:
    """The ordering map in a project of its own, read into the knowledge graph by the UX practice."""

    def __init__(self, text: str = _MAP) -> None:
        self.fixture = RuleFixture(Ux, {_MAP_FILE: text})
        self.nodes = self.fixture.practice.reading.in_graph
        self.written = text.splitlines()

    def node(self, node_type: str, name: str):
        return next(node for node in self.nodes.nodes() if node.type == node_type and node.name == name)

    def ux_map(self):
        return next(node for node in self.nodes.nodes() if node.type == "UxMap")

    @property
    def lines(self) -> list[str]:
        return (self.fixture.root / _MAP_FILE).read_text(encoding="utf-8").splitlines()

    def lines_changed(self) -> list[tuple[str, str]]:
        """Each line that differs from the map as written, as it was and as it is, for an edit that keeps the count."""
        return [(was, now) for was, now in zip(_LINES, self.lines) if was != now]

    def lines_taken_out(self) -> list[str]:
        """The lines of the map as written that the file no longer holds, for an edit that only takes lines out."""
        now = self.lines
        return [line for at, line in enumerate(_LINES) if at >= len(now) or now[at] != line][: len(_LINES) - len(now)]

    def as_fresh_read(self) -> bool:
        """Whether the graph holds each node, and each reference to a screen, where a fresh read of the file as it is
        holds it."""
        fresh = RuleFixture(Ux, {_MAP_FILE: "\n".join(self.lines) + "\n"}).practice.reading.in_graph
        held = lambda nodes: sorted((node.type, node.path, node.source.start_line, node.source.end_line) for node in nodes.nodes())
        referred = lambda nodes: sorted(
            (edge.kind, edge.parent.path, edge.child.path, tuple(edge.facts.get(NAMED_ON_FACT, [])))
            for kind in SCREEN_REFERENCE_KINDS for edge in nodes.edge_index.of(kind)
        )
        return (held(self.nodes), referred(self.nodes)) == (held(fresh), referred(fresh))

    def names_in_order(self, node_type: str) -> list[str]:
        """The name of each node of node_type in the file, in the order the file writes them."""
        return [node.name for node in sorted(
            (node for node in self.nodes.nodes() if node.type == node_type), key=lambda node: node.source.start_line,
        )]


def _renamed(node, name: str) -> None:
    """node renamed by its tool, which leads each record referring to it to its new path by that record's relink."""
    Screen.rename(node, name)


with description("a record of a UX map's JSON document"):
    with it("should span the object its name line is in, from the line that opens it to the line that closes it"):
        name_line = _LINES.index('      "name": "Cart",') + 1
        expect(RecordSpan(_LINES).around(name_line)).to(equal((name_line - 2, _LINES.index('      "regions": []', name_line) + 2)))

    with it("should be read alone and rendered back as the document writes it"):
        start, end = RecordSpan(_LINES).around(_LINES.index('              "name": "Browse",') + 1)
        record = _LINES[start - 1:end]
        read = JsonUxMap().record_read(record)
        expect(read.records_read.record_rendered(read)).to(equal(record))

    with it("should be none for lines that write no record"):
        expect(JsonUxMap().record_read(['      "name": "Cart",'])).to(be_none)


with description("a node of a UX map edited in its JSON document"):
    with context("a screen renamed"):
        with before.all:
            self.map = _EditedMap()
            _renamed(self.map.node("Screen", "Cart"), "Basket")

        with it("should write the new name on the screen's own record and the new path on each record that refers to it"):
            expect(self.map.lines_changed()).to(equal([
                ('                    "path": "cart"', '                    "path": "basket"'),
                ('      "name": "Cart",', '      "name": "Basket",'),
                ('        "path": "cart"', '        "path": "basket"'),
                ('        "path": "cart"', '        "path": "basket"'),
                ('          "path": "cart"', '          "path": "basket"'),
            ]))

        with it("should keep every other line"):
            expect(len(self.map.lines)).to(equal(len(_LINES)))

        with it("should leave the graph as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a control's field edited"):
        with before.all:
            self.map = _EditedMap()
            self.map.node("Control", "Browse").field_edited("label", "See all")

        with it("should write only the field's line in the control's record"):
            expect(self.map.lines_changed()).to(equal([('              "label": "Browse <all>",', '              "label": "See all",')]))

        with it("should give the graph's control the field"):
            expect(self.map.node("Control", "Browse").label).to(equal("See all"))

        with it("should leave the graph as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a field its kind does not edit"):
        with before.all:
            self.map = _EditedMap()

        with it("should be refused before any line is written"):
            expect(lambda: self.map.node("Control", "Browse").field_edited("regions", "x")).to(raise_error(FieldNotEditable))

        with it("should leave the file as it was"):
            expect(self.map.lines).to(equal(_LINES))

    # Card e2fc71b7fec8: no node tool set the story canvas's settings, which the map keeps as mappings.
    with context("the map's production views edited"):
        with before.all:
            self.map = _EditedMap()
            self.map.ux_map().edit_field("production_views", '{"CartView": "src/cart/CartView.tsx"}')

        with it("should give the graph's map the mapping"):
            expect(self.map.ux_map().get_fact("production_views")).to(equal({"CartView": "src/cart/CartView.tsx"}))

        with it("should leave the graph as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    # Card a4bbd6153448: the story canvas draws only the epics or increment the map's scope links, and no node tool set it.
    with context("the map's scope edited"):
        with before.all:
            self.map = _EditedMap()
            self.map.ux_map().edit_field("scope", "[Shop](#shop)")

        with it("should give the graph's map the scope"):
            expect(self.map.ux_map().get_fact("scope")).to(equal("[Shop](#shop)"))

        with it("should write the scope in the map's file"):
            expect(json.loads("\n".join(self.map.lines))["scope"]).to(equal("[Shop](#shop)"))

        with it("should leave the graph as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("the map's production views edited with text that is no JSON object"):
        with before.all:
            self.map = _EditedMap()

        with it("should be refused before any line is written"):
            expect(lambda: self.map.ux_map().edit_field("production_views", "CartView")).to(raise_error(FieldTextUnreadable))

        with it("should leave the file as it was"):
            expect(self.map.lines).to(equal(_LINES))

    with context("a screen's description edited"):
        with before.all:
            self.map = _EditedMap()
            self.map.node("Screen", "Catalog").rendered("edit_description", description="Every product")

        with it("should write only the description's line in the screen's record"):
            expect(self.map.lines_changed()).to(equal([('      "description": "Browse products",', '      "description": "Every product",')]))

        with it("should leave the graph as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a region removed"):
        with before.all:
            self.map = _EditedMap()
            self.map.node("Region", "product list").removed()

        with it("should take the region's record out of its screen's"):
            expect(self.map.lines).to(equal(JsonUxMap().parse(_without_region()).save().splitlines()))

        with it("should take the region and its controls off the graph"):
            expect([node.name for node in self.map.nodes.nodes() if node.type in ("Region", "Control", "StoryDemoControl")]).to(equal([]))

        with it("should leave the graph as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("on the map as a person wrote it, whose controls write no bound property"):
        with context("a control removed through its tool"):
            with before.all:
                self.map = _EditedMap(_WRITTEN_BY_HAND)
                self.map.node("Control", "Browse").remove()

            with it("should take the control's lines out of its region's record, every other line as the person wrote it"):
                expect(self.map.lines).to(equal(_lines_without(self.map.written, '              "name": "Browse",')))

            with it("should leave the graph as a fresh read of the file holds it"):
                expect(self.map.as_fresh_read()).to(be_true)

        with context("a region removed through its tool, the only region of its screen"):
            with before.all:
                self.map = _EditedMap(_WRITTEN_BY_HAND)
                self.map.node("Region", "product list").remove()

            with it("should leave its screen's regions empty, every other line as the person wrote it"):
                expect(self.map.lines).to(equal(_regions_emptied(self.map.written, '          "name": "product list",')))

            with it("should leave the graph as a fresh read of the file holds it"):
                expect(self.map.as_fresh_read()).to(be_true)

    with context("a screen no record refers to removed"):
        with before.all:
            self.map = _EditedMap()
            self.map.node("Screen", "Cart - Saved").removed()

        with it("should take the screen's record out of the map"):
            expect(self.map.names_in_order("Screen")).to(equal(["Catalog", "Cart"]))

        with it("should leave the graph, and each reference to a screen after it, as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a screen moved before another"):
        with before.all:
            self.map = _EditedMap()
            self.map.node("Screen", "Cart - Saved").moved_before(self.map.node("Screen", "Catalog"))

        with it("should write the screen's record before the other's"):
            expect(self.map.names_in_order("Screen")).to(equal(["Cart - Saved", "Catalog", "Cart"]))

        with it("should keep every line"):
            expect(sorted(self.map.lines)).to(equal(sorted(_LINES)))

        with it("should leave the graph as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a control moved before another of its region"):
        with before.all:
            self.map = _EditedMap()
            self.map.node("StoryDemoControl", "Products").moved_before(self.map.node("Control", "Browse"))

        with it("should write the control's record before the other's"):
            expect(self.map.lines.index('              "name": "Products",')).to(be_below(self.map.lines.index('              "name": "Browse",')))

        with it("should leave the graph, and the interaction's reference to the screen it opens, as a fresh read holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a screen moved before a region"):
        with before.all:
            self.map = _EditedMap()

        with it("should be refused, since the two are not held by one record"):
            expect(lambda: self.map.node("Screen", "Cart").moved_before(self.map.node("Region", "product list"))).to(raise_error(OwnLinesNotWritten))

        with it("should leave the file as it was"):
            expect(self.map.lines).to(equal(_LINES))

    with context("a control added to a region"):
        with before.all:
            self.map = _EditedMap()
            self.map.node("Region", "product list").added("Control", "Checkout Now", fields={"control_type": "button"})

        with it("should write the control's record last among the region's"):
            expect(self.map.names_in_order("Control")).to(equal(["Browse", "Checkout Now"]))

        with it("should give the graph the control under the region"):
            expect(self.map.node("Control", "Checkout Now").path).to(equal("ordering/catalog/product-list/checkout-now"))

        with it("should leave the graph, and each reference to a screen after it, as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a region added to a screen that holds none"):
        with before.all:
            self.map = _EditedMap()
            self.map.node("Screen", "Cart").added("Region", "Summary", fields={"area": "side"})

        with it("should write the region's record in the screen's"):
            expect(self.map.node("Region", "Summary").area).to(equal("side"))

        with it("should leave the graph as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a region added to a screen whose empty regions list has its interactions after it, under a name a later screen's region has"):
        with before.all:
            self.map = _EditedMap(_regions_before_interactions())
            self.map.node("Screen", "Catalog").added("Region", "Summary", fields={"area": "side"})

        with it("should take the region onto the graph at the line that names it on its own screen"):
            region = next(node for node in self.map.nodes.nodes() if node.type == "Region" and node.path.endswith("catalog/summary"))
            expect(self.map.lines[region.source.start_line - 1].strip()).to(equal('"name": "Summary",'))

        with it("should leave the graph as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a screen added to the map through its tool"):
        with before.all:
            self.map = _EditedMap()
            self.map.node("UxMap", "ordering").new_screen("Checkout", "form")

        with it("should write the screen's record last among the map's screens"):
            expect(self.map.names_in_order("Screen")).to(equal(["Catalog", "Cart", "Cart - Saved", "Checkout"]))

        with it("should give the graph the screen, laid out as asked"):
            expect(self.map.node("Screen", "Checkout").layout).to(equal("form"))

        with it("should leave the graph, and each reference to a screen after it, as a fresh read of the file holds it"):
            expect(self.map.as_fresh_read()).to(be_true)

    with context("a control added under a name the region's controls already have"):
        with before.all:
            self.map = _EditedMap()

        with it("should be refused, since the two would have one path"):
            expect(lambda: self.map.node("Region", "product list").added("Control", "Browse")).to(raise_error(NodeAddRefused))

        with it("should leave the file as it was"):
            expect(self.map.lines).to(equal(_LINES))

    with context("a screen another record refers to removed"):
        with before.all:
            self.map = _EditedMap()

        with it("should be refused, since the record would refer to no screen"):
            expect(lambda: self.map.node("Screen", "Cart").removed()).to(raise_error(OwnLinesNotWritten))

        with it("should leave the file as it was"):
            expect(self.map.lines).to(equal(_LINES))

    with context("written in a format that holds no screens"):
        with before.all:
            self.map = _EditedMap()
            self.control = self.map.node("Control", "Browse")

        with it("should have nothing to write there"):
            change = NodeChange(f"{Control.__module__}.Control", self.control.path, _MAP_FILE, "edit_field", {"field": "label", "text": "x"})
            expect(self.control.lines_written_in("markdown", change)).to(be_true)


def _lines_without(lines: list[str], named: str) -> list[str]:
    """lines without the object whose name line is named, from the line that opens it to the line that closes it, and
    the comma that separated it from the object before it when it was the last of its list."""
    at = lines.index(named)
    opened = max(number for number in range(at) if lines[number].strip() == "{")
    indent = lines[opened][: len(lines[opened]) - len(lines[opened].lstrip())]
    closed = next(number for number in range(at, len(lines)) if lines[number] in (f"{indent}}}", f"{indent}}},"))
    kept = lines[:opened] + lines[closed + 1:]
    if not lines[closed].endswith(",") and kept[opened - 1].endswith(","):
        kept[opened - 1] = kept[opened - 1][:-1]
    return kept


def _regions_emptied(lines: list[str], named: str) -> list[str]:
    """lines with the list that holds only the object whose name line is named written empty on its opening line."""
    at = lines.index(named)
    opened = max(number for number in range(at) if lines[number].endswith('"regions": ['))
    indent = lines[opened][: len(lines[opened]) - len(lines[opened].lstrip())]
    closed = next(number for number in range(at, len(lines)) if lines[number] in (f"{indent}]", f"{indent}],"))
    return lines[:opened] + [lines[opened] + lines[closed].strip()] + lines[closed + 1:]


def _without_region() -> str:
    """The ordering map with its first screen's region taken out."""
    document = json.loads(_MAP)
    document["screens"][0]["regions"] = []
    return json.dumps(document)


def _regions_before_interactions() -> str:
    """The ordering map whose Catalog screen, named apart from its slug, holds no region and an interaction after its
    empty regions list, and whose Cart screen, written after it, holds a region called Summary."""
    document = json.loads(_MAP)
    catalog, cart = document["screens"][0], document["screens"][1]
    catalog["slug"] = "browse-the-menu"
    catalog["regions"] = []
    cart["regions"] = [{"type": "Region", "name": "Summary", "area": "", "controls": []}]
    return JsonUxMap().parse(json.dumps(document)).save()


# Card 4f2106e4bc60: a UX map hangs under the practice's root beside every other map, so a rename to another map's name
# would put two maps at one path.
_SHIPPING_FILE = "shipping/ux.json"
_SHIPPING = _MAP.replace('"name": "ordering"', '"name": "shipping"', 1)

with description("a UX map renamed to the name of another UX map"):
    with before.all:
        self.fixture = RuleFixture(Ux, {_MAP_FILE: _MAP, _SHIPPING_FILE: _SHIPPING})
        ordering = next(node for node in self.fixture.practice.reading.in_graph.nodes() if node.type == "UxMap" and node.name == "ordering")
        try:
            ordering.rename("Shipping")
            self.refused = ""
        except Exception as refused:  # noqa: BLE001 - the example reads what the refusal says
            self.refused = str(refused)

    with it("should be refused, naming the map already there"):
        expect(self.refused).to(contain("already holds shipping"))

    with it("should leave both maps as they were"):
        texts = [(self.fixture.root / file).read_text(encoding="utf-8") for file in (_MAP_FILE, _SHIPPING_FILE)]
        expect(texts).to(equal([_MAP, _SHIPPING]))
