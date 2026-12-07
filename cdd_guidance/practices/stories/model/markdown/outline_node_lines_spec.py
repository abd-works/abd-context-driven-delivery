"""The lines an epic or story of an outline story map is written on: its heading and the description under it, renamed
or described by writing only those lines, every other line of the file left as it was."""

import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays

_MAP_FILE = "board/.context/story-map.md"
_STORY_MAP = (
    "# Story Map — Board\n"
    "\n"
    "# (E) Move Work On Board <!-- id:ep-aaaaaa -->\n"
    "\n"
    "* 3 increments\n"
    "\n"
    "## (E) Display Board <!-- id:ep-bbbbbb -->\n"
    "\n"
    "### (S) Person --> [Open Board](open-board.md) <!-- id:st-cccccc -->\n"
    "\n"
    "The board opens on the person's columns.\n"
    "\n"
    "### (S) Board Pane --> Draw Columns <!-- id:st-dddddd -->\n"
    "\n"
    "### (S) Person --> Close Board <!-- id:st-eeeeee -->\n"
    "\n"
    "---\n"
    "\n"
    "## Scope\n"
)


with description("the heading and description an outline story map writes a node on"):
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        (self.root / "board" / ".context").mkdir(parents=True)
        self.path = self.root / _MAP_FILE
        self.path.write_text(_STORY_MAP, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
        self.stories = self.graph.practices.named("stories").reading.in_graph
        self.nodes = {node.name: node for node in self.stories.nodes()}
        self.lines = {name: OutlineNodeLines(node, self.graph.file_texts) for name, node in self.nodes.items()}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be its heading and the lines under it, up to the next heading"):
        expect(self.lines["Open Board"].text).to(equal(["### (S) Person --> [Open Board](open-board.md) <!-- id:st-cccccc -->", "", "The board opens on the person's columns.", ""]))

    with it("should end the last node's lines before the document's own sections"):
        expect(self.lines["Close Board"].text).to(equal(["### (S) Person --> Close Board <!-- id:st-eeeeee -->", ""]))

    with context("renamed"):
        with before.each:
            self.renamed = self.lines["Open Board"].renamed("Open Board", "Open The Board")

        with it("should change only the name in its heading, its link and identity kept"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("[Open Board](open-board.md)", "[Open The Board](open-board.md)")))

        with it("should say it wrote the name"):
            expect(self.renamed).to(equal(True))

    with context("renamed from a name its heading does not write"):
        with before.each:
            self.renamed = self.lines["Open Board"].renamed("Shut Board", "Open The Board")

        with it("should write nothing"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP))

        with it("should say it wrote no name"):
            expect(self.renamed).to(equal(False))

    with context("described anew"):
        with before.each:
            self.lines["Open Board"].described("It opens.\nIt shows the columns.")

        with it("should write only the paragraph under its heading"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("The board opens on the person's columns.\n", "It opens.\nIt shows the columns.\n")))

        with it("should move every node below it down by the line added"):
            expect(self.nodes["Draw Columns"].source.start_line).to(equal(14))

    with context("given a description where it had none"):
        with before.each:
            self.lines["Draw Columns"].described("Each column is a stage.")

        with it("should put the paragraph between blank lines under its heading"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("Draw Columns <!-- id:st-dddddd -->\n\n", "Draw Columns <!-- id:st-dddddd -->\n\nEach column is a stage.\n\n")))

    with context("whose description is taken away"):
        with before.each:
            self.lines["Open Board"].described("")

        with it("should keep its heading and one blank line before the next"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("\nThe board opens on the person's columns.\n", "")))

    with context("of an epic holding an estimate, described"):
        with before.each:
            self.lines["Move Work On Board"].described("Work moves across the board.")

        with it("should keep the estimate line and write the paragraph after it"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("* 3 increments\n\n", "* 3 increments\n\nWork moves across the board.\n\n")))

    with context("of an epic taken out with every node under it"):
        with before.each:
            self.lines["Display Board"].taken_out_with_under()

        with it("should take out its heading and every story under it, up to the document's own sections"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace(_STORY_MAP[_STORY_MAP.index("## (E) Display Board"):_STORY_MAP.index("---")], "")))

    with context("of a story taken out"):
        with before.each:
            self.lines["Open Board"].taken_out_with_under()

        with it("should take out only its heading and the paragraph under it"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("### (S) Person --> [Open Board](open-board.md) <!-- id:st-cccccc -->\n\nThe board opens on the person's columns.\n\n", "")))

        with it("should move every node below it up by the lines taken out"):
            expect(self.nodes["Draw Columns"].source.start_line).to(equal(9))
