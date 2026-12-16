"""The lines an epic or story of an outline story map is written on: its heading and the description under it, renamed,
described or given an actor by rendering the one node through the markdown adapter over those lines, only the lines
the edit changed written, every other line of the file left as it was."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from cdd_guidance.practices.stories.model.markdown.outline_node_lines import OutlineNodeLines
from cdd_guidance.practices.stories.model.story_map import Epic, Story
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP_FILE = "board/.context/story-map.md"
_STORY_MAP = (
    "# Story Map — Board\n"
    "\n"
    "# (E) Move Work On Board\n"
    "\n"
    "* approx 3 increments\n"
    "\n"
    "## (E) Display Board\n"
    "\n"
    "### (S) Person --> [Open Board](open-board.md)\n"
    "\n"
    "The board opens on the person's columns.\n"
    "\n"
    "### (S) Board Pane --> Draw Columns\n"
    "\n"
    "### (S) Person --> Close Board\n"
    "\n"
    "---\n"
    "\n"
    "## Scope\n"
)


with description("the heading and description an outline story map writes a node on"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "board" / ".context").mkdir(parents=True)
        # The scenarios file the Open Board story links to, which an edit of its heading keeps it linked to.
        (self.root / "board" / ".context" / "open-board.md").write_text("## Story: Open Board\n", encoding="utf-8")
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
        expect(self.lines["Open Board"].text).to(equal(["### (S) Person --> [Open Board](open-board.md)", "", "The board opens on the person's columns.", ""]))

    with it("should end the last node's lines before the document's own sections"):
        expect(self.lines["Close Board"].text).to(equal(["### (S) Person --> Close Board", ""]))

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

    with context("rendered with a new name"):
        with before.each:
            self.rendered = Story("Open Board").rendered_on(self.nodes["Open Board"], None, "rename", {"name": "Open The Board"})

        with it("should change only the name in its heading, its link and its actor kept"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("[Open Board](open-board.md)", "[Open The Board](open-board.md)")))

        with it("should say it wrote the edit"):
            expect(self.rendered).to(equal(True))

    with context("of an epic, rendered with a new name"):
        with before.each:
            Epic("Display Board").rendered_on(self.nodes["Display Board"], None, "rename", {"name": "Show Board"})

        with it("should change only its heading"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("## (E) Display Board", "## (E) Show Board")))

    with context("rendered pointing from another actor"):
        with before.each:
            Story("Draw Columns").rendered_on(self.nodes["Draw Columns"], None, "change_actor", {"actor": "Person"})

        with it("should change only the actor in its heading"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("Board Pane --> Draw Columns", "Person --> Draw Columns")))

    with context("linked to its scenarios file, rendered pointing from another actor"):
        with before.each:
            Story("Open Board").rendered_on(self.nodes["Open Board"], None, "change_actor", {"actor": "Board Pane"})

        with it("should change only the actor in its heading, its link kept"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("### (S) Person --> [Open Board]", "### (S) Board Pane --> [Open Board]")))

    with context("linked to its scenarios file, rendered as another kind of story"):
        with before.each:
            Story("Open Board").rendered_on(self.nodes["Open Board"], None, "change_kind", {"kind": "system"})

        with it("should change only the mark in its heading, its link kept"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("### (S) Person --> [Open Board]", "### (S:system) Person --> [Open Board]")))

    with context("linked to its scenarios file, rendered pointing from no one"):
        with before.each:
            Story("Open Board").rendered_on(self.nodes["Open Board"], None, "change_actor", {"actor": ""})

        with it("should write its heading with no actor before the arrow, its link kept"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("### (S) Person --> [Open Board]", "### (S) --> [Open Board]")))

    with context("rendered pointing from no one"):
        with before.each:
            Story("Close Board").rendered_on(self.nodes["Close Board"], None, "change_actor", {"actor": ""})

        with it("should write its heading with no actor before the arrow"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("### (S) Person --> Close Board", "### (S) --> Close Board")))

    with context("described anew"):
        with before.each:
            Story("Open Board").rendered_on(self.nodes["Open Board"], None, "edit_description", {"description": "It opens.\nIt shows the columns."})

        with it("should write only the paragraph under its heading"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("The board opens on the person's columns.\n", "It opens.\nIt shows the columns.\n")))

        with it("should move every node below it down by the line added"):
            expect(self.nodes["Draw Columns"].source.start_line).to(equal(14))

    with context("given a description where it had none"):
        with before.each:
            Story("Draw Columns").rendered_on(self.nodes["Draw Columns"], None, "edit_description", {"description": "Each column is a stage."})

        with it("should put the paragraph between blank lines under its heading"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("Draw Columns\n\n", "Draw Columns\n\nEach column is a stage.\n\n")))

    with context("whose description is taken away"):
        with before.each:
            Story("Open Board").rendered_on(self.nodes["Open Board"], None, "edit_description", {"description": ""})

        with it("should keep its heading and one blank line before the next"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("\nThe board opens on the person's columns.\n", "")))

    with context("of an epic holding an estimate, described"):
        with before.each:
            Epic("Move Work On Board").rendered_on(self.nodes["Move Work On Board"], None, "edit_description", {"description": "Work moves across the board."})

        with it("should keep the estimate line and write the paragraph after it"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("* approx 3 increments\n\n", "* approx 3 increments\n\nWork moves across the board.\n\n")))

    with context("of an epic taken out with every node under it"):
        with before.each:
            self.lines["Display Board"].taken_out_with_under()

        with it("should take out its heading and every story under it, up to the document's own sections"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace(_STORY_MAP[_STORY_MAP.index("## (E) Display Board"):_STORY_MAP.index("---")], "")))

    with context("followed by a section a person wrote beside it (card 9b99bbcde8f2)"):
        with before.each:
            self.beside = "### Open questions\n\nWho closes it?\n\n"
            self.written = _STORY_MAP.replace("### (S) Person --> Close", f"{self.beside}### (S) Person --> Close").replace("---\n", f"{self.beside}---\n")
            self.path.write_text(self.written, encoding="utf-8")
            self.graph = Graph()
            self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
            self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}

        with it("should leave that section when the story is taken out, between two stories and after the last"):
            for name in ("Close Board", "Draw Columns"):
                OutlineNodeLines(self.nodes[name], self.graph.file_texts).taken_out_with_under()
            expect(self.path.read_text(encoding="utf-8")).to(equal(self.written.replace("### (S) Person --> Close Board\n\n", "").replace("### (S) Board Pane --> Draw Columns\n\n", "")))

        with it("should leave it where it stands when the story moves"):
            OutlineNodeLines(self.nodes["Close Board"], self.graph.file_texts).moved_before(self.nodes["Open Board"])
            expect(self.path.read_text(encoding="utf-8")).to(equal(self.written.replace("### (S) Person --> Close Board\n\n", "").replace("### (S) Person --> [Open", "### (S) Person --> Close Board\n\n### (S) Person --> [Open")))

        with it("should not take that section as the story's description"):
            expect(self.nodes["Draw Columns"].description_text).to(equal(""))

    with context("of a story taken out"):
        with before.each:
            self.lines["Open Board"].taken_out_with_under()

        with it("should take out only its heading and the paragraph under it"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_STORY_MAP.replace("### (S) Person --> [Open Board](open-board.md)\n\nThe board opens on the person's columns.\n\n", "")))

        with it("should move every node below it up by the lines taken out"):
            expect(self.nodes["Draw Columns"].source.start_line).to(equal(9))


_LISTED_STORIES = (
    "# (E) Browse Books\n"
    "\n"
    "## (S) Customer --> Search Books\n"
    "## (S) Customer --> View Book\n"
    "## (S) Shop Clerk --> Add Book\n"
    "\n"
    "# (E) Fill Cart\n"
    "\n"
    "## (S) Customer --> Add Book To Cart\n"
)


with description("a story an outline story map lists on the line after another's heading"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "board" / ".context").mkdir(parents=True)
        # The scenarios file the Open Board story links to, which an edit of its heading keeps it linked to.
        (self.root / "board" / ".context" / "open-board.md").write_text("## Story: Open Board\n", encoding="utf-8")
        self.path = self.root / _MAP_FILE
        self.path.write_text(_LISTED_STORIES, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
        self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("moved before the story above it, the last of its epic"):
        with before.each:
            OutlineNodeLines(self.nodes["Add Book"], self.graph.file_texts).moved_before(self.nodes["View Book"])

        with it("should move only its heading, leaving the blank line before the next epic where it was"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_LISTED_STORIES.replace(
                "## (S) Customer --> View Book\n## (S) Shop Clerk --> Add Book\n", "## (S) Shop Clerk --> Add Book\n## (S) Customer --> View Book\n")))

    with context("listed on the line before the next epic's heading, moved before the story above it"):
        with before.each:
            self.path.write_text(_LISTED_STORIES.replace("## (S) Shop Clerk --> Add Book\n\n", "\n## (S) Shop Clerk --> Add Book\n"), encoding="utf-8")
            self.graph = Graph()
            self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
            self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}
            self.moved = OutlineNodeLines(self.nodes["Add Book"], self.graph.file_texts).moved_before(self.nodes["View Book"])

        with it("should move only its heading, leaving the blank line above it where it was"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_LISTED_STORIES.replace(
                "## (S) Customer --> View Book\n## (S) Shop Clerk --> Add Book\n\n", "## (S) Shop Clerk --> Add Book\n## (S) Customer --> View Book\n\n")))

    with context("given a story added after it, the last of its epic"):
        with before.each:
            from cdd_guidance.practices.stories.model.story_map import Story
            added = Story("Compare Books")
            added.actors = ["Customer"]
            lines = OutlineNodeLines(self.nodes["Add Book"], self.graph.file_texts)
            lines.heading_put_after(added, lines.level, True)

        with it("should list the new story's heading on the line after its own, the blank line before the next epic kept below them"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_LISTED_STORIES.replace(
                "## (S) Shop Clerk --> Add Book\n", "## (S) Shop Clerk --> Add Book\n## (S) Customer --> Compare Books\n")))

    with context("with a story between blank lines after the list, moved into the list"):
        with before.each:
            self.path.write_text(_LISTED_STORIES.replace("## (S) Shop Clerk --> Add Book\n\n", "## (S) Shop Clerk --> Add Book\n\n## (S) Customer --> Rate Book\n\n"), encoding="utf-8")
            self.graph = Graph()
            self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
            self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}
            OutlineNodeLines(self.nodes["Rate Book"], self.graph.file_texts).moved_before(self.nodes["View Book"])

        with it("should list its heading on the line before the story it was moved before, one blank line left before the next epic"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_LISTED_STORIES.replace(
                "## (S) Customer --> View Book\n", "## (S) Customer --> Rate Book\n## (S) Customer --> View Book\n")))


_LISTED_EPICS = (
    "# (E) Sell Books\n"
    "## (E) Pay\n"
    "### (S) Shopper --> Pay By Card\n"
    "## (E) Fill Cart\n"
    "### (S) Shopper --> Add Book\n"
    "## (E) Gift Wrap\n"
    "### (S) Shopper --> Wrap Book\n"
)


with description("a story on the last line of an outline story map that lists every heading on the line after another's"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "board" / ".context").mkdir(parents=True)
        # The scenarios file the Open Board story links to, which an edit of its heading keeps it linked to.
        (self.root / "board" / ".context" / "open-board.md").write_text("## Story: Open Board\n", encoding="utf-8")
        self.path = self.root / _MAP_FILE
        self.path.write_text(_LISTED_EPICS, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
        self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("moved before a story of another epic (card 0d9abe774e6d)"):
        with before.each:
            OutlineNodeLines(self.nodes["Wrap Book"], self.graph.file_texts).moved_before(self.nodes["Add Book"])

        with it("should move only its heading, to the line before that story, keeping its epic's heading on the last line"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(
                "# (E) Sell Books\n## (E) Pay\n### (S) Shopper --> Pay By Card\n## (E) Fill Cart\n### (S) Shopper --> Wrap Book\n### (S) Shopper --> Add Book\n## (E) Gift Wrap\n"))


_EPIC_ADDED_LAST = (
    "# (E) Use Panel\n"
    "## (E) Comment On Any Window\n"
    "### (S) Person --> Comment On Node\n"
    "\n"
    "A person comments.\n"
    "\n"
    "### (S) Person --> Answer Comment\n"
    "## (E) Review Violations\n"
    "### (S) Person --> Review Violation\n"
    "\n"
    "## (E) Manage Comments\n"
)


with description("an epic just added on the last line of an outline story map, after the blank line that parts it"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "board" / ".context").mkdir(parents=True)
        # The scenarios file the Open Board story links to, which an edit of its heading keeps it linked to.
        (self.root / "board" / ".context" / "open-board.md").write_text("## Story: Open Board\n", encoding="utf-8")
        self.path = self.root / _MAP_FILE
        self.path.write_text(_EPIC_ADDED_LAST, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
        self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("moved before an epic listed on the line after a story of the epic above it (card 87fa1ecc2ab3)"):
        with before.each:
            OutlineNodeLines(self.nodes["Manage Comments"], self.graph.file_texts).moved_before(self.nodes["Review Violations"])

        with it("should put its heading on the line before that epic's, the story above staying in its own epic"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(
                "# (E) Use Panel\n## (E) Comment On Any Window\n### (S) Person --> Comment On Node\n\nA person comments.\n\n"
                "### (S) Person --> Answer Comment\n\n## (E) Manage Comments\n## (E) Review Violations\n### (S) Person --> Review Violation\n"))

        with it("should give its heading's new line as where it is read from"):
            expect(self.nodes["Manage Comments"].source.start_line).to(equal(9))


with description("an epic added with a story of its own, ending an outline story map that lists every other heading on the line after another's"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "board" / ".context").mkdir(parents=True)
        # The scenarios file the Open Board story links to, which an edit of its heading keeps it linked to.
        (self.root / "board" / ".context" / "open-board.md").write_text("## Story: Open Board\n", encoding="utf-8")
        self.path = self.root / _MAP_FILE
        self.path.write_text("# (E) Sell Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book\n## (E) Pay\n### (S) Shopper --> Pay By Card\n\n## (E) Gift Wrap\n\n### (S) Clerk --> Wrap Book\n", encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP_FILE])
        self.nodes = {node.name: node for node in self.graph.practices.named("stories").reading.in_graph.nodes()}

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("moved before an epic listed on the line after a story of the epic above it (card 9b99bbcde8f2)"):
        with before.each:
            OutlineNodeLines(self.nodes["Gift Wrap"], self.graph.file_texts).moved_before(self.nodes["Pay"])

        with it("should put it and its story before that epic, every other line as it was"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(
                "# (E) Sell Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book\n\n## (E) Gift Wrap\n\n### (S) Clerk --> Wrap Book\n## (E) Pay\n### (S) Shopper --> Pay By Card\n"))
