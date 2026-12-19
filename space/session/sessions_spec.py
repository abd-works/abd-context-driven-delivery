"""The sessions a page can open: their names, the one open in the checkout the page names, and opening another."""

import shutil
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.data_class import data_of
from space.repo.mock_repo import MockGit
from space.session.sessions import Sessions, UnknownSessionError
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ExampleHome

# The first practices a process makes read their guidance for every later one, so no example pays for that read.
PRACTICE_CATALOGUE.create_all()

with description("the sessions a page can open") as self:
    with before.each:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made()).resolve() / "abd-cdd"
        self.repo.mkdir()
        self.git = MockGit(self.repo)
        self.git.make_clone()
        self.home.sessions(self.repo).create("graph-fixes")
        self.worktree = self.repo.parent / "abd-c-graph-fixes"
        self.git.add_worktree("graph-fixes", self.worktree)
        self.home.begin_answer()

    with after.each:
        self.home.close()
        shutil.rmtree(self.repo.parent, ignore_errors=True)

    with it("should be main, then the open work sessions by name"):
        expect(data_of(self.home.sessions(self.repo).show())["names"]).to(equal(["main", "graph-fixes"]))

    with context("shown in a ticket's own worktree"):
        with before.each:
            self.shown = data_of(self.home.sessions(self.worktree).show())

        with it("should have that ticket's session open"):
            expect(self.shown["open_session"]["name"]).to(equal("graph-fixes"))

        with it("should name the repository by its main clone, not by the worktree's folder"):
            expect(self.shown["open_session"]["repo_name"]).to(equal("abd-cdd"))

        with it("should list the same sessions as the main clone"):
            expect(self.shown["names"]).to(equal(["main", "graph-fixes"]))

    with context("with a ticket's session opened from the main clone"):
        with before.each:
            self.opened = self.home.sessions(self.repo).open("graph-fixes")

        with it("should answer the checkout that session works in"):
            expect(Path(data_of(self.opened)["root"])).to(equal(self.worktree))

    with context("with the main session opened from a ticket's worktree"):
        with before.each:
            self.opened = self.home.sessions(self.worktree).open("main")

        with it("should answer main"):
            expect(self.opened.name).to(equal("main"))

        with it("should answer the main clone"):
            expect(Path(data_of(self.opened)["root"])).to(equal(self.repo))

        with it("should leave the ticket's session open in its worktree"):
            expect(self.home.sessions(self.worktree).open_session.name).to(equal("graph-fixes"))

    # A page names its session by the session.json's path from the checkout's top, and a page opened on a ticket's
    # worktree, such as the live lane's, names main's before anything has written it: the sessions are kept in the main
    # clone's .sessions, so the path is read there, not in the worktree's (session listed-files answered HTTP 500).
    with context("named by its session.json's path from a ticket's worktree"):
        with it("should find main before anything has written its session.json"):
            expect(self.home.sessions(self.worktree).with_file(".sessions/main/session.json").name).to(equal("main"))

        with it("should find the ticket's session, kept in the main clone"):
            expect(self.home.sessions(self.worktree).with_file(".sessions/graph-fixes/session.json").name).to(equal("graph-fixes"))

    with context("with main opened by one page, and a session of no worktree of its own by another, on the main clone"):
        with before.each:
            self.home.sessions(self.repo).create("loose")
            self.first_page = self.home.sessions(self.repo).open("main")
            self.second_page = self.home.sessions(self.repo).open("loose")

        with it("should answer the second page the session it opened, in the main clone"):
            expect([self.second_page.name, Path(data_of(self.second_page)["root"])]).to(equal(["loose", self.repo]))

        with it("should keep nothing for the checkout, so the first page's session is not swapped"):
            expect(self.home.sessions(self.repo).open_session.name).to(equal("main"))

    with context("asked to open a session there is none of"):
        with it("should refuse it, naming the sessions there are"):
            expect(lambda: self.home.sessions(self.repo).open("billing")).to(raise_error(UnknownSessionError, contain("graph-fixes")))

    # The Graph app's page sends sessions.current again whenever it gets no answer, so a line for each send would fill
    # the session's log with reads nobody asked for.
    with context("asked for the open session through its tool, twice"):
        with before.each:
            tool = ToolsetReference.of(Sessions).made().tools["current"]
            tool.invoke({}, project=self.repo)
            tool.invoke({}, project=self.repo)

        with it("should write no line of the ask to the session's log"):
            logged = [entry.text for entry in self.home.sessions(self.repo).current().log.entries]
            expect([text for text in logged if "sessions.current" in text]).to(equal([]))
