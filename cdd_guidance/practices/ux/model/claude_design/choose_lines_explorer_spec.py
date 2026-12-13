"""Mamba spec for the story explorer drawn from a real project's scenario files: pml-web's Choose Lines sub-epic, copied
into ``test-area/pml-web`` with its story map, domain model and UX map. The expected tree beside this spec is the Choose
Lines part of pml-web's published explorer (``ux/design-canvas/version-7``), each scenario file named from the
project's root, with the terms each step links (``l``, line for line), each keyed by the class its own link names on the knowledge graph, and each step's
realization (``z``, line for line). The example rows each group names (``e``), the examples its steps
observe on the graph, are new since that version, and an outline's rows join a class only when its table's first column
links it, so the tree is compared without them and without the places of an outline's rows (``o``), which are checked
on their own. The graph holds the examples a scenarios file writes, such as an outline's rows; the sub-epic's shared examples
file (``choose_lines.examples.md``) is read into no Example node, so its rows, such as plan Atlas, show in no box."""

import json
from pathlib import Path

from expects import equal, expect
from mamba import before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices a graph reads
from cdd_guidance.practices.ux.model.claude_design.canvas_explorer import EXPLORER_FILE, CanvasExplorer
from cdd_guidance.practices.ux.model.claude_design.project_story_canvas import NoCanvasFixtures, ProjectStoryCanvas
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from harness.design_canvas.versions import CanvasVersions
from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_PROJECT = Path(__file__).resolve().parents[5] / "test-area" / "pml-web"
_EXPECTED = Path(__file__).with_name("choose_lines_explorer.expected.json")


def _named_from(node, root: str):
    """node with each file (``f``) it names written from root."""
    if isinstance(node, dict):
        return {key: value.removeprefix(root) if key == "f" else _named_from(value, root) for key, value in node.items()}
    if isinstance(node, list):
        return [_named_from(value, root) for value in node]
    return node


def _without_examples(node):
    """node with the example rows each step group names (``e``) and the places of an outline's rows among a class's
    examples (``o``) left out; a step group is the entry holding a text (``x``), since an epic's sub-epics are its ``e``
    too."""
    if isinstance(node, dict):
        return {key: _without_examples(value) for key, value in node.items() if not (key == "e" and "x" in node) and key != "o"}
    if isinstance(node, list):
        return [_without_examples(value) for value in node]
    return node


def _drawn_tree() -> tuple:
    """The explorer's tree as the story canvas draws it from the knowledge graph of the project's story map, scenario
    files, domain model and UX map, read from a copy of the project in a folder of its own, and the example rows of
    each class it holds."""
    with SPEC_FOLDERS.temporary() as folder:
        root = (Path(folder) / "pml-web").resolve()
        copy_tree(_PROJECT, root)
        graph = Graph()
        graph.load_working_copy(str(root), {key: str(root) for key in ("stories", "ddd", "ux")}, force=True)
        canvas = ProjectStoryCanvas(root, root / "ux", root / "tests", graph, NoCanvasFixtures([]))
        ux_map = canvas.ux_map()
        # pml-web's published version carried each screen's screenshot, which the explorer's step groups show.
        version = CanvasVersions.in_practice_root(root / "ux").working()
        for screen in ux_map.screens:
            if screen.image:
                (version.folder / "project" / screen.image).parent.mkdir(parents=True, exist_ok=True)
                (version.folder / "project" / screen.image).write_bytes(bytes(20000))
        files = canvas.drawn(ux_map, version).files()
        page = files[f"project/{EXPLORER_FILE}"]
        explorer = Path(folder) / "explorer"
        written = explorer / EXPLORER_FILE
        written.parent.mkdir(parents=True)
        written.write_text(page, encoding="utf-8")
        tree = CanvasExplorer(explorer).tree()
        named_from = root.as_posix() + "/"
    from cdd_guidance.practices.ux.model.claude_design.canvas_graph import facts_on_nodes

    examples = facts_on_nodes(files["project/graph.js"], "examples")
    return _named_from(tree, named_from), examples


with description("the story explorer drawn from pml-web's Choose Lines scenario files") as self:
    with before.all:
        tree, self.examples = _drawn_tree()
        self.choose_lines = next(epic for epic in tree if epic["n"] == "Choose Lines")
        self.expected = json.loads(_EXPECTED.read_text(encoding="utf-8"))

    with it("should list the stories pml-web's explorer lists, in its order"):
        expect([story["n"] for story in self.choose_lines["s"]]).to(equal([story["n"] for story in self.expected["s"]]))

    with it("should group each scenario's steps as pml-web's explorer does, with its terms and realizations"):
        expect(_without_examples(self.choose_lines)).to(equal(_without_examples(self.expected)))

    # Card 786ec81ea814: an outline's Examples table whose first column is its example column is the outline's own
    # runs, an example of no class, however many classes its steps or its other columns link.
    with it("should name no class's examples for an outline whose table's first column links no class, whatever its steps link"):
        voucher = next(story for story in self.choose_lines["s"] if story["n"] == "Apply Voucher")
        expect(("e" in voucher["c"][0]["t"][1], "o" in voucher["c"][0])).to(equal((False, False)))
