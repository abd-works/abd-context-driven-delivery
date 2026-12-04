"""The CDD architecture's own nodes, edges, and rules, proven through the graph a validate run loads: each practice of a
working copy and the files that make it up, and the code that reads a model without asking the knowledge graph."""

import tempfile
from pathlib import Path

from expects import contain, equal, expect, have_key
from mamba import before, context, description, it

from harness.graph.graph import Graph

_PRACTICE_CLASS = "from harness.guidance.guidance import PracticeGuidance\n\n\nclass Widget(PracticeGuidance):\n    pass\n"
_WHOLE_DOCUMENT = "## Overview\n\nWidgets.\n\n## Guidance\n\nMake them.\n\n## Shared rules\n\n- **`one`** — One.\n\n## Fidelities\n\n### sketch\n"
_VIEW_THAT_PARSES = (
    "from cdd_guidance.practices.stories.model.story_map import StoryMap\n"
    "\n"
    "def board(folder):\n"
    "    return StoryMap().read_folder(folder)\n"
)
_VIEW_THAT_ASKS_THE_GRAPH = "def board(session):\n    return session.graph.practices.named('stories').reading.maps_as_read\n"


def _write(root, files):
    for relative, text in files.items():
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")


def _graph(files):
    """A graph loaded the way validate loads one, over a working copy holding files."""
    root = Path(tempfile.mkdtemp(prefix="architecture-rules-"))
    _write(root, files)
    graph = Graph()
    roots = {name: str(root) for name in ("clean_engineering", "stories", "ddd", "bdd", "ux")}
    graph.load_working_copy(str(root), roots, database=str(root), overlays=["cdd_architecture"], force=True)
    return graph


def _architecture(graph):
    return graph.practices.named("clean_engineering").reading.in_graph


def _violations(graph):
    """slug -> messages of every rule broken on the clean engineering nodes."""
    found = {}
    for node in _architecture(graph).nodes():
        for violation in node.rules.violations:
            found.setdefault(violation.rule, []).append(violation.message)
    return found


def _children(graph, kind, parent):
    return [edge.child.source.file.replace("\\", "/") for edge in graph.edges.from_parent(kind, parent)]


with description("the cdd_architecture pattern's architecture"):
    with context("with a practice made of every part"):
        with before.all:
            self.graph = _graph({
                "cdd_guidance/practices/widget/widget.py": _PRACTICE_CLASS,
                "cdd_guidance/practices/widget/widget.md": _WHOLE_DOCUMENT,
                "cdd_guidance/practices/widget/widget_formats.py": "class WidgetFormats:\n    def read(self, path):\n        return WidgetModel().read_folder(path)\n",
                "cdd_guidance/practices/widget/model/graph_reading.py": "class WidgetReading:\n    def read(self, text):\n        return WidgetModel().parse(text)\n",
                "cdd_guidance/practices/widget/model/schema.yaml": "widget:\n  - is: class\n",
                "space/board/board_view.py": _VIEW_THAT_ASKS_THE_GRAPH,
            })
            self.practice = _architecture(self.graph).nodes("ArchPractice")[0]

        with it("should add the practice as a node"):
            expect(self.practice.source.file.replace("\\", "/")).to(equal("cdd_guidance/practices/widget/widget.py"))

        with it("should link the practice to the document that describes it"):
            expect(_children(self.graph, "describedBy", self.practice)).to(equal(["cdd_guidance/practices/widget/widget.md"]))

        with it("should link the practice to its formats"):
            expect(_children(self.graph, "formats", self.practice)).to(equal(["cdd_guidance/practices/widget/widget_formats.py"]))

        with it("should link the practice to its graph reading"):
            expect(_children(self.graph, "reading", self.practice)).to(equal(["cdd_guidance/practices/widget/model/graph_reading.py"]))

        with it("should link the practice to the node schema it declares"):
            expect(_children(self.graph, "declares", self.practice)).to(equal(["cdd_guidance/practices/widget/model/schema.yaml"]))

        with it("should find no architecture rule broken"):
            expect({"practice-has-its-document", "model-comes-from-the-reading"} & set(_violations(self.graph))).to(equal(set()))

    with context("with a practice whose document leaves sections out"):
        with before.all:
            self.found = _violations(_graph({
                "cdd_guidance/practices/widget/widget.py": _PRACTICE_CLASS,
                "cdd_guidance/practices/widget/widget.md": "## Overview\n\nWidgets.\n",
            }))

        with it("should name each section the document is missing"):
            expect(self.found["practice-has-its-document"][0]).to(contain("Guidance, Shared rules, Fidelities"))

    with context("with a practice that has no document"):
        with before.all:
            self.found = _violations(_graph({"cdd_guidance/practices/widget/widget.py": _PRACTICE_CLASS}))

        with it("should say the document is missing"):
            expect(self.found["practice-has-its-document"][0]).to(contain("widget.md"))

    with context("with a view that parses a model of its own"):
        with before.all:
            self.found = _violations(_graph({"space/board/board_view.py": _VIEW_THAT_PARSES}))

        with it("should flag the call that reads the model"):
            expect(self.found["model-comes-from-the-reading"][0]).to(contain("StoryMap().read_folder(folder)"))

    with context("with a model read inside its practice's own model folder"):
        with before.all:
            self.found = _violations(_graph({"cdd_guidance/practices/widget/model/widget_model.py": "def read(path):\n    return WidgetModel().read_folder(path)\n"}))

        with it("should not flag it"):
            expect(self.found).not_to(have_key("model-comes-from-the-reading"))
