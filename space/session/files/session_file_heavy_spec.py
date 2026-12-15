"""A session's file as the Files app's viewer opens it with its folds, once the Graph app has read the session's practice
roots, with the graph built in a worker process as the cdd server builds it for a chat's page (ryder-04): the folds come
from that one file, and the whole working copy is never read again for them. The Graph app's load narrows the graph to
the files under the practices' folders, so making the whole graph current for one file's folds read the whole working copy
again, fifteen minutes and more on this repository, and held the Graph app's next open behind it."""
import json
import shutil
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_below, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.graph_build import BuildStep
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.installation.context_config import ContextConfig
from space.session import Sessions
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

PRACTICE_CATALOGUE.create_all()

# Seed: the Bookshop project, whose Stories, DDD and Clean Engineering work in three folders of their own.
_BOOKSHOP = _REPO_ROOT / "cdd_guidance" / "practices" / "stories" / "model" / "fixtures" / "bookshop"
_PRACTICE_FOLDERS = {"stories": "story_tests", "ddd": "ordering", "clean_engineering": "src"}
_TURNED_OFF = ("ux", "bdd")
# The code file the viewer opens, under Clean Engineering's folder.
ORDER_FILE = "src/bookshop/order.py"
# A call the cdd server answers for a chat's page, which builds the graph in a worker process.
FROM_A_CHAT = ToolCall(request=ToolRequest(answers_a_chat=True))


def _bookshop_session():
    """The main session of a copy of the Bookshop project, its practices working in their own folders."""
    project = Path(SPEC_FOLDERS.made(prefix="folds-")) / "bookshop"
    copy_tree(_BOOKSHOP, project)
    (project / ".git").mkdir()
    ContextConfig(project).update(practice_folders=_PRACTICE_FOLDERS)
    record = project / ".sessions" / "main"
    record.mkdir(parents=True)
    fields = {"name": "main", "practices": {key: {"enabled": False} for key in _TURNED_OFF}}
    (record / "session.json").write_text(json.dumps(fields), encoding="utf-8")
    return Sessions(project).current()


def _counting_builds(session) -> list:
    """The step of each build the session's graph runs from now on, appended to the list answered as it runs."""
    build = session.graph.build
    carried_out = build.run
    steps: list = []
    build.run = lambda task, state=None: steps.append(task.step) or carried_out(task, state)
    return steps


with description("a session's file opened in the viewer with its folds") as self:
    with before.all:
        self.home = ExampleHome()
        self.session = _bookshop_session()

    with after.all:
        shutil.rmtree(Path(self.session.checkout.root).parent, ignore_errors=True)
        self.home.close()

    with context("once the Graph app has read the folders of the session's practices"):
        with before.all:
            self.session.graph.load_practice_roots(call=FROM_A_CHAT)
            self.steps = _counting_builds(self.session)
            opened = self.session.file(ORDER_FILE, folds=True)
            self.folds = [(fold.kind, fold.name) for fold in opened.folds]

        with it("should answer the folds of the file's classes"):
            expect(self.folds).to(contain(("class", "Order"), ("class", "OrderRepository")))

        with it("should never read the whole working copy again for them"):
            expect(self.steps).not_to(contain(BuildStep.READ))


# Seed: a project of many code files, each of several classes with two operations, so the session's graph holds tens of
# thousands of nodes, as this repository's does, once it has read the whole working copy (ryder-06).
MANY_FILES = 400
CLASSES_IN_A_FILE = 10
OPENED_FILE = "work/code/module_7.py"
# The most a person waits for the folds of one file once the session's graph holds the whole working copy.
FOLDS_ON_A_HELD_GRAPH_SECONDS = 0.1


def _code_of(number: int) -> str:
    return "".join(f"class Thing{number}x{each}:\n    def open(self) -> None:\n        return None\n\n    def close(self) -> None:\n        return None\n\n" for each in range(CLASSES_IN_A_FILE))


def _session_of_many_files():
    """A session working in work/, whose code folder holds many code files, with only Clean Engineering on."""
    repo = Path(SPEC_FOLDERS.made(prefix="many-folds-"))
    (repo / ".git").mkdir()
    code = repo / "work" / "code"
    code.mkdir(parents=True)
    for number in range(MANY_FILES):
        (code / f"module_{number}.py").write_text(_code_of(number), encoding="utf-8")
    Sessions(repo).switch("many-files", repo / "work", create=True)
    session = Sessions(repo).current()
    for key, practice in session.own_practices.items():
        if key != "clean_engineering":
            practice.enable(False)
    return session


with description("a session's file of a large project opened in the viewer with its folds") as self:
    with before.all:
        self.home = ExampleHome()
        self.session = _session_of_many_files()

    with after.all:
        shutil.rmtree(Path(self.session.checkout.root), ignore_errors=True)
        self.home.close()

    with context("once the session's graph holds the whole working copy"):
        with before.all:
            self.session.session_graph.current()
            self.session.file(OPENED_FILE, folds=True).folds
            started = time.perf_counter()
            opened = self.session.file(OPENED_FILE, folds=True)
            self.folds = len(opened.folds)
            opened.reaches
            self.seconds = time.perf_counter() - started

        with it("should answer a fold for each class and each of its operations"):
            expect(self.folds).to(equal(CLASSES_IN_A_FILE * 3))

        with it("should answer them and what the lines open within the time a person waits"):
            expect(self.seconds).to(be_below(FOLDS_ON_A_HELD_GRAPH_SECONDS))
