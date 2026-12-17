"""Specs for the session's graph operations as the cdd server answers them for a chat's page, where the graph is built
in a worker process: what session.graph_trees answers the Files app's graph view for a session whose practices are all
turned off, and how soon it answers the trees of every file a large project lists once its graph is held. The same
operations in process are in session_graph_spec.py."""
import shutil
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.git.git import Git
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session import Sessions
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS

PRACTICE_CATALOGUE.create_all()

# Seed: one code file the session's root holds, as the Files app lists it from the project.
TICKET_FILE = "work/kanban/ticket.py"
TICKET_TEXT = "class Ticket:\n    def activate(self) -> None:\n        return None\n"
# A call the cdd server answers for a chat, which builds the graph in a worker process.
FROM_A_CHAT = ToolCall(request=ToolRequest(answers_a_chat=True))


def _session_with_every_practice_off():
    """A session working in work/, whose kanban folder holds the ticket code, with every practice turned off."""
    repo = Path(SPEC_FOLDERS.made())
    (repo / ".git").mkdir()
    (repo / "work" / "kanban").mkdir(parents=True)
    (repo / TICKET_FILE).write_text(TICKET_TEXT, encoding="utf-8")
    Sessions(repo).switch("checkout-flow", repo / "work", create=True)
    session = Sessions(repo).current()
    for practice in session.own_practices.values():
        practice.enable(False)
    return session


def _session_with_ticket_code():
    """A session working in work/, whose kanban folder holds the ticket code, every practice on."""
    repo = Path(SPEC_FOLDERS.made())
    (repo / ".git").mkdir()
    (repo / "work" / "kanban").mkdir(parents=True)
    (repo / TICKET_FILE).write_text(TICKET_TEXT, encoding="utf-8")
    Sessions(repo).switch("checkout-flow", repo / "work", create=True)
    return repo


with description("a session's graph, read for a chat's page"):
    with before.each:
        self.home = ExampleHome()

    with after.each:
        self.home.close()

    with context("with every practice of the session turned off"):
        with before.each:
            self.session = _session_with_every_practice_off()

        with it("should answer no tree for the files listed, since no practice reads them"):
            expect(self.session.graph_trees([TICKET_FILE], call=FROM_A_CHAT).trees).to(equal([]))

    # A session's graph opens by names (card baf9af6cecfc): another process, opening the session first, builds every
    # practice again from the files and reads a class's file when it is opened, not from a saved graph. Making a second
    # Sessions over the same folder stands for that process; it takes about 100 ms, past the unit budget.
    with context("with a class written in its workpath, that another process first opens"):
        with before.each:
            self.repo = _session_with_ticket_code()

        with it("should hold the class once that process opens the class's file"):
            reopened = Sessions(self.repo).current().graph
            reopened.reads.open_files([self.repo / TICKET_FILE])
            practice = reopened.practices.held["clean_engineering"]
            expect([node.name for node in practice.reading.in_graph.nodes()]).to(contain("Ticket"))


# Seed: a git project of many code files, each of several classes with two operations, so the session's graph holds tens
# of thousands of nodes, as this repository's does, beside thousands of files no practice of the session reads, some git
# tracks and some it does not yet, as this repository held 9,052 when its Graph app sent them all with each call (card
# 789435d8660d). The Files app's All files lists every one of them, and the Graph app sends that list. Dataset
# a-project-of-9000-files-4300-untracked: 400 code files and 8,600 others, 4,300 of them not tracked yet.
MANY_FILES = 400
CLASSES_IN_A_FILE = 10
OTHER_FILES = 8600
# The other files committed; those after them are written once the project is committed, so git does not track them yet.
OTHER_FILES_COMMITTED = OTHER_FILES // 2
# The most a person waits for the graph view of every file listed once the session's graph holds the whole working copy:
# switching to the graph view reads nothing again, so it answers from the graph as held.
TREES_ON_A_HELD_GRAPH_SECONDS = 1.0
# The most a person waits for a node to open, or an edit to read its entry again, once the page has opened it before
# (Render Practice Graph In Practice Explorer, 'A node opens at once with every file of a large project listed'). The
# Knowledge Graph app sends every file it lists with each node it opens: on this repository a branch read took 5.5-9.9 s
# with its 9,052 files listed, and 0.56 s with one (card 789435d8660d).
NODE_OPENS_SECONDS = 1.0


def _code_of(number: int) -> str:
    return "".join(f"class Thing{number}x{each}:\n    def open(self) -> None:\n        return None\n\n    def close(self) -> None:\n        return None\n\n" for each in range(CLASSES_IN_A_FILE))


def _other_file(repo: Path, number: int) -> None:
    """One file no practice of the session reads, in a folder of a hundred, as a repository's notes and data are."""
    folder = repo / "work" / "notes" / f"part_{number // 100}"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"note_{number}.txt").write_text(f"note {number}\n", encoding="utf-8")


def _session_of_many_files():
    """A session working in work/ of a git project, whose code folder holds many code files and whose notes folder holds
    many files no practice reads, half of them not tracked yet, with only Clean Engineering on."""
    repo = Path(SPEC_FOLDERS.made(prefix="many-trees-"))
    git = Git(repo)
    git.run("init", "-q")
    code = repo / "work" / "code"
    code.mkdir(parents=True)
    for number in range(MANY_FILES):
        (code / f"module_{number}.py").write_text(_code_of(number), encoding="utf-8")
    for number in range(OTHER_FILES_COMMITTED):
        _other_file(repo, number)
    git.run("add", "-A")
    git.run("-c", "user.name=spec", "-c", "user.email=spec@example.invalid", "commit", "-q", "-m", "many files")
    for number in range(OTHER_FILES_COMMITTED, OTHER_FILES):
        _other_file(repo, number)
    Sessions(repo).switch("many-files", repo / "work", create=True)
    session = Sessions(repo).current()
    for key, practice in session.own_practices.items():
        if key != "clean_engineering":
            practice.enable(False)
    return session


def _listed_by_the_files_app(session) -> list[str]:
    """The files the Files app's All files lists and the Graph app sends with each call: each from the project's top,
    those there to read (files-graph.ts ``paths``), tracked and not tracked yet (*WorkingCopyFiles*)."""
    return [entry.path for entry in session.all_files() if entry.exists]


with description("the graph view of a large project's files, read for a chat's page") as self:
    with before.all:
        self.home = ExampleHome()
        self.session = _session_of_many_files()
        self.listed = _listed_by_the_files_app(self.session)

    with after.all:
        shutil.rmtree(Path(self.session.checkout.root), ignore_errors=True)
        self.home.close()

    with it("should list every file of the project, those git does not track yet among them, as the Graph app sends them"):
        expect(len(self.listed)).to(equal(MANY_FILES + OTHER_FILES))

    with context("once the session's graph holds the whole working copy"):
        with before.all:
            self.session.session_graph.current()
            # A page's call is served in an answer of its own, which holds what the session reads from its files.
            self.session.sessions.answers.begin()
            started = time.perf_counter()
            self.trees = self.session.graph_trees(self.listed).trees
            self.seconds = time.perf_counter() - started

        with it("should answer Clean Engineering's tree"):
            expect([tree.node.practice.key for tree in self.trees]).to(equal(["clean_engineering"]))

        with it("should answer the trees of every file listed within the time a person waits"):
            expect(self.seconds).to(be_below(TREES_ON_A_HELD_GRAPH_SECONDS))

        with context("that a page opened a node once, listing every file of the project"):
            with before.all:
                node_id = self.trees[0].node.node_id
                self.session.graph_branch(node_id, self.listed)
                started = time.perf_counter()
                self.session.graph_branch(node_id, self.listed)
                self.branch_seconds = time.perf_counter() - started

            with it("should open it again within the time a person waits"):
                expect(self.branch_seconds).to(be_below(NODE_OPENS_SECONDS))
