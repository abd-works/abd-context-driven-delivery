"""The panes of a repository's guidance page: which are on, kept for the repository and not for one checkout of it."""

import shutil
from pathlib import Path

from expects import be_false, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.data_class import data_of
from harness.installation.json_file import JsonFile
from harness.mcp.cdd_home import CddHome
from harness.panes.panes import PANE_LAYOUTS_FILE, Pane, PaneLayout, PaneNotFoundError, PaneNotInAppError
from harness.windows.windows import CHILD, OPEN_WINDOWS, PARENT
from space.repo.mock_repo import MockGit
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ExampleHome

KNOWLEDGE_GRAPH = "knowledge-graph"
# The panes whose UI the master app has, which are on until somebody turns one off.
IN_APP = ["story-ui", KNOWLEDGE_GRAPH, "file-explorer", "content-viewer", "node-editor"]
# The panes on once the Knowledge Graph is turned off.
IN_APP_BUT_GRAPH = [kind for kind in IN_APP if kind != KNOWLEDGE_GRAPH]


def shown_on(project: Path) -> list[str]:
    """The kinds of the panes on, as a page opened in project is answered them."""
    return [pane["kind"] for pane in data_of(PaneLayout.load(project=project).show())["panes"] if pane["is_on"]]


def widths_of(project: Path) -> dict[str, float]:
    """Each pane's share of the row, rounded to a thousandth, as a page opened in project is answered them."""
    return {pane["kind"]: round(pane["width"], 3) for pane in data_of(PaneLayout.load(project=project).show())["panes"]}


def widths_on(project: Path) -> dict[str, float]:
    on = set(shown_on(project))
    return {kind: width for kind, width in widths_of(project).items() if kind in on}


def keep_layout(repository: Path, layout: dict) -> None:
    """Seed the layout the CDD home keeps for repository, as a resize of its panes would leave it."""
    JsonFile(CddHome().folder / PANE_LAYOUTS_FILE).write({str(repository): layout})


with description("the panes of a guidance page") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made()).resolve()
        self.git = MockGit(self.repo)
        self.git.make_clone()

    with after.each:
        self.home.close()
        shutil.rmtree(self.repo, ignore_errors=True)

    with it("should come in their order from left to right"):
        kinds = [pane.kind for pane in PaneLayout.load(project=self.repo).show().panes]
        expect(kinds).to(equal(["kanban", "story-ui", KNOWLEDGE_GRAPH, "file-explorer", "content-viewer", "node-editor", "story-explorer"]))

    with context("that nobody has turned on or off"):
        with it("should have each pane on whose UI the master app has"):
            expect(shown_on(self.repo)).to(equal(IN_APP))

        with it("should share the row equally among the panes on"):
            expect(widths_on(self.repo)).to(equal({kind: 0.2 for kind in IN_APP}))

        with it("should give each pane off no share of the row"):
            expect({kind: width for kind, width in widths_of(self.repo).items() if kind not in IN_APP}).to(equal({"kanban": 0.0, "story-explorer": 0.0}))

    with context("with the Knowledge Graph kept at 0.4 of the row and the File Explorer at 0.3, the two panes on"):
        with before.each:
            keep_layout(self.repo, {"panes_on": [KNOWLEDGE_GRAPH, "file-explorer"], "widths": {KNOWLEDGE_GRAPH: 0.4, "file-explorer": 0.3}})

        with it("should share the row between them in that proportion"):
            expect(widths_on(self.repo)).to(equal({KNOWLEDGE_GRAPH: round(4 / 7, 3), "file-explorer": round(3 / 7, 3)}))

        with it("should give a pane turned on beside them, with no width kept, an equal share before the row is shared out"):
            Pane.load("content-viewer", project=self.repo).turn_on(True)
            expect(widths_on(self.repo)).to(equal({KNOWLEDGE_GRAPH: 0.387, "file-explorer": 0.29, "content-viewer": 0.323}))

    with context("with the Knowledge Graph turned off"):
        with before.each:
            self.turned = Pane.load(KNOWLEDGE_GRAPH, project=self.repo).turn_on(False)

        with it("should answer the pane off"):
            expect(self.turned.is_on).to(be_false)

        with it("should keep it off for the next page opened"):
            expect(shown_on(self.repo)).to(equal(IN_APP_BUT_GRAPH))

        with it("should keep it off in another worktree of the repository"):
            worktree = Path(SPEC_FOLDERS.made()).resolve() / "graph-fixes"
            self.git.add_worktree("graph-fixes", worktree)
            expect(shown_on(worktree)).to(equal(IN_APP_BUT_GRAPH))
            shutil.rmtree(worktree.parent, ignore_errors=True)

        with it("should leave another repository's panes as they were"):
            other = Path(SPEC_FOLDERS.made()).resolve()
            MockGit(other).make_clone()
            expect(shown_on(other)).to(equal(IN_APP))
            shutil.rmtree(other, ignore_errors=True)

        with it("should show it again once it is turned on"):
            Pane.load(KNOWLEDGE_GRAPH, project=self.repo).turn_on(True)
            expect(shown_on(self.repo)).to(equal(IN_APP))

    with context("that nobody has made a parent of"):
        with it("should have no parent"):
            expect(PaneLayout.load(project=self.repo).parent).to(equal(""))

        with it("should choose a format pressed beside the others"):
            expect(PaneLayout.load(project=self.repo).chooses_one_format).to(be_false)

    with context("with the File Explorer the parent"):
        with it("should choose a format pressed beside the others, since it shows several formats at once"):
            Pane.load("file-explorer", project=self.repo).make_parent(True)
            expect(PaneLayout.load(project=self.repo).chooses_one_format).to(be_false)

        with it("should have every pane of the master app on still, once one is made the parent"):
            Pane.load(KNOWLEDGE_GRAPH, project=self.repo).make_parent(True)
            expect(shown_on(self.repo)).to(equal(IN_APP))

    with context("with the Knowledge Graph the parent"):
        with before.each:
            self.graph = Pane.load(KNOWLEDGE_GRAPH, project=self.repo).make_parent(True)

        with it("should answer it as the parent"):
            expect(self.graph.is_parent).to(be_true)

        with it("should choose a format pressed in place of the others"):
            expect(PaneLayout.load(project=self.repo).chooses_one_format).to(be_true)

        with it("should have the File Explorer alone as the parent once it is made it"):
            Pane.load("file-explorer", project=self.repo).make_parent(True)
            expect([pane["kind"] for pane in data_of(PaneLayout.load(project=self.repo).show())["panes"] if pane["is_parent"]]).to(equal(["file-explorer"]))

        with it("should have no parent once it is it no longer"):
            Pane.load(KNOWLEDGE_GRAPH, project=self.repo).make_parent(False)
            expect(PaneLayout.load(project=self.repo).parent).to(equal(""))

        with it("should keep it as the parent when another pane says it is none"):
            Pane.load("file-explorer", project=self.repo).make_parent(False)
            expect(PaneLayout.load(project=self.repo).parent).to(equal(KNOWLEDGE_GRAPH))

        with it("should have no parent while it is off, and have it as the parent again once it is on"):
            parents = []
            for is_on in (False, True):
                Pane.load(KNOWLEDGE_GRAPH, project=self.repo).turn_on(is_on)
                parents.append(PaneLayout.load(project=self.repo).parent)
            expect(parents).to(equal(["", KNOWLEDGE_GRAPH]))

    # The layout and the windows hub are one choice: the parent the person chose leads the hub, after a cdd server
    # restart as before it, and a pane made the parent moves the hub too (card 6ca69e300aec).
    with context("with windows of the repository's checkout open"):
        with before.each:
            self.windows = OPEN_WINDOWS.of(self.repo)
            self.windows.join("viewer-1", "content-viewer", "Content Viewer")
            self.windows.join("graph-1", KNOWLEDGE_GRAPH, "Knowledge Graph")

        with it("should make a window of the pane made the parent the parent of the windows"):
            Pane.load(KNOWLEDGE_GRAPH, project=self.repo).make_parent(True)
            expect([(window.window, window.sync) for window in self.windows.windows]).to(equal([("viewer-1", CHILD), ("graph-1", PARENT)]))

        with it("should have a window of the parent pane take the parent from one that joined first, as after a restart"):
            Pane.load(KNOWLEDGE_GRAPH, project=self.repo).make_parent(True)
            restarted = OPEN_WINDOWS.of(self.repo / "restarted")
            restarted.join("viewer-1", "content-viewer", "Content Viewer")
            restarted.join("graph-1", KNOWLEDGE_GRAPH, "Knowledge Graph")
            expect([(window.window, window.sync) for window in restarted.windows]).to(equal([("viewer-1", CHILD), ("graph-1", PARENT)]))

    with context("with a pane whose UI is not in the master app yet"):
        with before.each:
            self.kanban = Pane.load("kanban", project=self.repo)

        with it("should say its UI is not there"):
            expect(self.kanban.is_in_app).to(be_false)

        with it("should refuse to turn it on"):
            expect(lambda: self.kanban.turn_on(True)).to(raise_error(PaneNotInAppError, contain("CDD Kanban")))

        with it("should leave the panes as they were once it refused"):
            try:
                self.kanban.turn_on(True)
            except PaneNotInAppError:
                pass
            expect(Pane.load(KNOWLEDGE_GRAPH, project=self.repo).is_on).to(be_true)

    with context("asked for a pane there is none of"):
        with it("should refuse it, naming the panes there are"):
            expect(lambda: Pane.load("terminal", project=self.repo)).to(raise_error(PaneNotFoundError, contain(KNOWLEDGE_GRAPH)))
