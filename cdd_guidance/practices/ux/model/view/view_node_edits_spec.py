"""A screen of a UX map renamed, written in the front-end view it is made of: the view rendered through the TypeScript
adapter before and after its component is called by the screen's new name, only the lines that changed written."""

import inspect
from pathlib import Path

from expects import be_true, equal, expect
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Screen
from cdd_guidance.practices.ux.ux import Ux
from harness.graph.change_log import NodeChange
from harness.graph.rule_fixture import RuleFixture

_MAP_FILE = "ux/ux.json"
_VIEW_FILE = "ordering/catalog/catalog.tsx"
_MAP = JsonUxMap().parse((Path(__file__).resolve().parents[1] / "_examples" / "trip" / "ordering-ux-map.json").read_text(encoding="utf-8")).save()
_VIEW = """import { CatalogClient } from './catalog-client'

/** Screen: Catalog. */
export function CatalogView({ client }: { client: CatalogClient }) {
  return <ul data-screen="Catalog">{client.name}</ul>
}

export default CatalogView
"""


class _ViewOverlay:
    """A pattern overlay that makes the Catalog screen of its view, as LERN keeps it beside its aggregate."""

    def code_files_of(self, node) -> list[str]:
        return [_VIEW_FILE] if node.type == "Screen" and node.name in ("Catalog", "Story Map") else []


class _PatternsApplied:
    """The patterns the graph applies, as they are, but for the overlays they give it: overlays, faked at the pattern
    overlay a screen asks for the files it is made of."""

    def __init__(self, applied: object, overlays: list) -> None:
        self._applied = applied
        self.graph_overlays = overlays

    def __getattr__(self, name: str):
        return getattr(self._applied, name)


class _RenamedScreen:
    """The ordering map and the Catalog screen's view in a project of their own, the Catalog screen renamed Story Map
    in the map and written in the view, with overlays applied."""

    def __init__(self, overlays: list) -> None:
        self.fixture = RuleFixture(Ux, {_MAP_FILE: _MAP, _VIEW_FILE: _VIEW})
        graph = self.fixture.practice.reading.graph
        screen = next(node for node in self.fixture.practice.reading.in_graph.nodes() if node.type == "Screen" and node.name == "Catalog")
        inspect.unwrap(Screen.rename)(screen, "Story Map")
        change = NodeChange("ux", screen.path, _MAP_FILE, "rename", {"name": "Story Map"}, node_name="Catalog")
        applied = graph.applied_patterns
        graph.applied_patterns = _PatternsApplied(applied, overlays)
        try:
            self.written = screen.lines_written_in("typescript", change)
        finally:
            graph.applied_patterns = applied

    def lines_changed(self) -> list[tuple[str, str]]:
        now = (self.fixture.root / _VIEW_FILE).read_text(encoding="utf-8").splitlines()
        return [(was, line) for was, line in zip(_VIEW.splitlines(), now) if was != line]


with description("a screen of a UX map renamed, written in the front-end view it is made of"):
    with context("whose view a pattern overlay names"):
        with before.all:
            self.renamed = _RenamedScreen([_ViewOverlay()])

        with it("should be written"):
            expect(self.renamed.written).to(be_true)

        with it("should call the view's component by the screen's new name, where it is declared and exported"):
            expect(self.renamed.lines_changed()).to(equal([
                ("export function CatalogView({ client }: { client: CatalogClient }) {", "export function StoryMapView({ client }: { client: CatalogClient }) {"),
                ("export default CatalogView", "export default StoryMapView"),
            ]))

    with context("made of no view, with no pattern overlay applied"):
        with before.all:
            self.renamed = _RenamedScreen([])

        with it("should pass, with nothing to write"):
            expect(self.renamed.written).to(be_true)

        with it("should leave the view as it was"):
            expect(self.renamed.lines_changed()).to(equal([]))
