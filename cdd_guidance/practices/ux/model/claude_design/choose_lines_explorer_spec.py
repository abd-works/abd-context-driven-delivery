"""Mamba spec for the story explorer drawn from a real project's scenario files: pml-web's Choose Lines sub-epic, copied
into ``test-area/pml-web`` with its story map, domain model and UX map. The expected tree beside this spec is the Choose
Lines part of pml-web's published explorer (``ux/design-canvas/version-7``), each scenario file named from the
project's root, with the domain terms (``m``) and the Given and When realizations (``z``) each step group carries. The
example rows each group names (``e``), read from the tables of the scenario files and the examples file they link, are
new since that version, so the tree is compared without them and they are checked on their own."""

import json
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.practices.ux.model.claude_design.canvas_explorer import EXPLORER_FILE, CanvasExplorer
from cdd_guidance.practices.ux.model.claude_design.project_story_canvas import NoCanvasFixtures, ProjectStoryCanvas
from cdd_guidance.practices.ux.model.claude_design.story_canvas import ClaudeDesignStoryMap, StoryCanvasSetup
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap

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
    """node with the example rows each step group names (``e``) left out; a step group is the entry holding a text
    (``x``), since an epic's sub-epics are its ``e`` too."""
    if isinstance(node, dict):
        return {key: _without_examples(value) for key, value in node.items() if not (key == "e" and "x" in node)}
    if isinstance(node, list):
        return [_without_examples(value) for value in node]
    return node


def _drawn_tree() -> tuple:
    """The explorer's tree as the story canvas draws it from the project's story map, scenario files and UX map, and
    the example rows of each class it holds."""
    canvas = ProjectStoryCanvas(_PROJECT, _PROJECT / "ux", _PROJECT / "tests", NoCanvasFixtures([]))
    story_map = canvas.story_map()
    ux_map = JsonUxMap().parse(json.loads((_PROJECT / "ux" / "ux.json").read_text(encoding="utf-8")))
    setup = StoryCanvasSetup(ux_map=ux_map, sources=canvas.sources(story_map), files_root=_PROJECT)
    page = json.loads(ClaudeDesignStoryMap(setup=setup).render(story_map))[f"project/{EXPLORER_FILE}"]
    with tempfile.TemporaryDirectory() as folder:
        written = Path(folder) / EXPLORER_FILE
        written.parent.mkdir(parents=True)
        written.write_text(page, encoding="utf-8")
        tree = CanvasExplorer(Path(folder)).tree()
    examples = json.loads(page.split("classExamples() {\nreturn ", 1)[1].split(";\n}", 1)[0])
    return _named_from(tree, _PROJECT.as_posix() + "/"), examples


with description("the story explorer drawn from pml-web's Choose Lines scenario files") as self:
    with before.all:
        tree, self.examples = _drawn_tree()
        self.choose_lines = next(epic for epic in tree if epic["n"] == "Choose Lines")
        self.expected = json.loads(_EXPECTED.read_text(encoding="utf-8"))

    with it("should list the stories pml-web's explorer lists, in its order"):
        expect([story["n"] for story in self.choose_lines["s"]]).to(equal([story["n"] for story in self.expected["s"]]))

    with it("should group each scenario's steps as pml-web's explorer does, with its terms and realizations"):
        expect(_without_examples(self.choose_lines)).to(equal(self.expected))

    with it("should name the example rows of each class a step group's words say, from the tables that link the class"):
        add_line = next(story for story in self.choose_lines["s"] if story["n"] == "Add Line To Cart")
        named = add_line["c"][0]["t"][0]["e"]
        expect({key.rsplit("#", 1)[1]: [self.examples[key][place]["n"] for place in places] for key, places in named.items()}).to(equal(
            {"plan-aggregate-root-entity": ["Atlas"], "cart-aggregate-root-entity": ["empty cart"]}))
