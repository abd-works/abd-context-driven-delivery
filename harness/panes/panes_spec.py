"""The panes of a repository's guidance page: which are on, kept for the repository and not for one checkout of it."""

import shutil
from pathlib import Path

from expects import be_false, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.data_class import data_of
from harness.panes.panes import Pane, PaneLayout, PaneNotFoundError, PaneNotInAppError
from space.repo.mock_repo import MockGit
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ExampleHome

KNOWLEDGE_GRAPH = "knowledge-graph"
# The panes whose UI the master app has, which are on until somebody turns one off.
IN_APP = [KNOWLEDGE_GRAPH, "file-explorer", "content-viewer"]


def shown_on(project: Path) -> list[str]:
    """The kinds of the panes on, as a page opened in project is answered them."""
    return [pane["kind"] for pane in data_of(PaneLayout.load(project=project).show())["panes"] if pane["is_on"]]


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
        expect(kinds).to(equal(["kanban", "story-ui", KNOWLEDGE_GRAPH, "file-explorer", "content-viewer", "story-explorer"]))

    with context("that nobody has turned on or off"):
        with it("should have each pane on whose UI the master app has"):
            expect(shown_on(self.repo)).to(equal(IN_APP))

    with context("with the Knowledge Graph turned off"):
        with before.each:
            self.turned = Pane.load(KNOWLEDGE_GRAPH, project=self.repo).turn_on(False)

        with it("should answer the pane off"):
            expect(self.turned.is_on).to(be_false)

        with it("should keep it off for the next page opened"):
            expect(shown_on(self.repo)).to(equal(IN_APP[1:]))

        with it("should keep it off in another worktree of the repository"):
            worktree = Path(SPEC_FOLDERS.made()).resolve() / "graph-fixes"
            self.git.add_worktree("graph-fixes", worktree)
            expect(shown_on(worktree)).to(equal(IN_APP[1:]))
            shutil.rmtree(worktree.parent, ignore_errors=True)

        with it("should leave another repository's panes as they were"):
            other = Path(SPEC_FOLDERS.made()).resolve()
            MockGit(other).make_clone()
            expect(shown_on(other)).to(equal(IN_APP))
            shutil.rmtree(other, ignore_errors=True)

        with it("should show it again once it is turned on"):
            Pane.load(KNOWLEDGE_GRAPH, project=self.repo).turn_on(True)
            expect(shown_on(self.repo)).to(equal(IN_APP))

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
