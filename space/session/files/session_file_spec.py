"""A session's file as the Files app shows it with its rules: each rule broken once, on the lines that hold it now, though
the session's last validate saved its graph before the file's lines moved (ember-07)."""

import shutil
from pathlib import Path
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.reading.code_read import CodeRead
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import PracticeNodes
from harness.graph.saved_graph import SavedGraph
from harness.installation.json_file import JsonFile
from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.validation.violation_identity import node_within_file
from space.session.spec_support.throwaway_project import ExampleHome
from space.kanban.graph_view_examples import STORY_MAP, session_of
from space.kanban.graph_view_rule_examples import VIOLATING_MAP_TEXT, seed_checkout_flow_with_violating_stories
from space.kanban.session_board_tiers import DomainTier

# A line a person adds under the story map's title after the last validate, moving every story a line down.
LINE_ADDED_ABOVE = VIOLATING_MAP_TEXT.replace("# Story Map\n", "# Story Map\nA line added after the validate.\n", 1)


def _broken(world) -> list[tuple]:
    """Each broken rule the file view lists, with its message and lines."""
    shown = world.data_of(session_of(world).file(path=STORY_MAP, rules=True))["violations"]
    return [(found["violation"]["rule"], found["violation"]["message"], found["range"]["start_line"]) for found in shown]


# Reading the story map's rules reads its graph, so the file is read once for both examples, which only look at it.
with description("a session's file shown with its rules") as self:
    with before.all:
        self.world = DomainTier().open()
        seed_checkout_flow_with_violating_stories(self.world)
        self.before_the_edit = _broken(self.world)

    with after.all:
        DomainTier().close(self.world)

    with context("whose lines moved since the session's last validate saved its graph"):
        with before.all:
            graph = session_of(self.world).session_graph
            graph.graph.reads.refreshed(["."], graph.saved_file)
            self.world.project.seed_file(STORY_MAP, LINE_ADDED_ABOVE)
            self.after_the_edit = _broken(self.world)

        with it("should list each broken rule once"):
            expect(sorted((rule, message) for rule, message, _line in self.after_the_edit)).to(equal(sorted((rule, message) for rule, message, _line in self.before_the_edit)))

        with it("should list each on the line that holds it now"):
            expect(sorted(self.after_the_edit)).to(equal(sorted((rule, message, line + 1) for rule, message, line in self.before_the_edit)))


# Seed: a session working in work/, whose code folder holds a few code files of two classes each, with only Clean
# Engineering on.
_CODE_FILES = 3
_OPENED_FILE = "work/code/module_1.py"


def _code_of(number: int) -> str:
    return "".join(f"class Thing{number}x{each}:\n    def open(self) -> None:\n        return None\n\n" for each in range(2))


def _session_of_code_files():
    repo = Path(SPEC_FOLDERS.made(prefix="file-nodes-"))
    (repo / ".git").mkdir()
    code = repo / "work" / "code"
    code.mkdir(parents=True)
    for number in range(_CODE_FILES):
        (code / f"module_{number}.py").write_text(_code_of(number), encoding="utf-8")
    Sessions(repo).switch("code-files", repo / "work", create=True)
    session = Sessions(repo).current()
    for key, practice in session.own_practices.items():
        if key != "clean_engineering":
            practice.enable(False)
    return session


class _EveryNodeRead:
    """How many times a practice's every node is read while it is held: the file view of a graph of tens of thousands of
    nodes read every one of each practice to find the few of one file (card 2f59d5e59009)."""

    def __init__(self) -> None:
        self.times = 0
        self._nodes = PracticeNodes.nodes

    def __enter__(self) -> "_EveryNodeRead":
        held = self._nodes

        def counted(practice, type=None):
            if type is None:
                self.times += 1
            return held(practice, type)

        PracticeNodes.nodes = counted
        return self

    def __exit__(self, *raised) -> None:
        PracticeNodes.nodes = self._nodes


with description("a session's file opened in the viewer with its folds, once the session's graph holds it") as self:
    with before.all:
        self.home = ExampleHome()
        self.session = _session_of_code_files()
        self.session.session_graph.current()
        self.session.file(_OPENED_FILE, folds=True).folds
        with _EveryNodeRead() as read:
            opened = self.session.file(_OPENED_FILE, folds=True)
            self.folds = sorted(fold.name for fold in opened.folds)
            opened.reaches
        self.every_node_read = read.times

    with after.all:
        shutil.rmtree(Path(self.session.checkout.root), ignore_errors=True)
        self.home.close()

    with it("should answer a fold for each class and each of its operations"):
        expect(self.folds).to(equal(["Thing1x0", "Thing1x1", "open", "open"]))

    with it("should find them by the file, never reading every node the graph holds"):
        expect(self.every_node_read).to(equal(0))

    # Card c4f072ef9c9d: the page worked out which folds to close as a code file opens from the folds again; the session
    # answers them, the first line of each operation sitting directly in a class it folds whole.
    with it("should answer the first line of each operation to fold, so the file opens as an outline of its classes"):
        expect(self.session.file(_OPENED_FILE, folds=True).outline_fold_lines).to(equal([2, 6]))

    # Card 0bcd3fe6578c: a file of no class was looked for in what the last validate saved as well, a graph of 250 MB
    # on this repository, over two seconds each time such a file was opened.
    with context("that holds no class"):
        with it("should answer no fold without reading what the session's last validate saved"):
            graph = self.session.session_graph
            JsonFile(graph.saved_file, compact=True).write(SavedGraph.from_graph(graph.graph).document)
            (Path(self.session.checkout.root) / "work" / "code" / "constants.py").write_text("LIMIT = 3\n", encoding="utf-8")
            with patch.object(SavedGraph, "from_file", side_effect=AssertionError("read what the last validate saved")):
                expect(self.session.file("work/code/constants.py", folds=True).folds).to(equal([]))


# Seed: a markdown file whose # Checkout, on line 1, holds ## Place an order on line 3 and ## Pay on line 6, and whose
# code block on lines 8 to 10 holds a line that reads as a heading.
_MARKDOWN_FILE = "work/README.md"
_MARKDOWN_TEXT = "# Checkout\n\n## Place an order\nPick the books.\n\n## Pay\n\n```\n# not a heading\n```\nCard or invoice.\n"


# Card c4f072ef9c9d: the Content Viewer read a markdown file's headings a second time to show a chosen epic down to the
# next epic; the session answers each heading's section with the file's text, with no folds asked and no graph read.
with description("a session's markdown file opened in the viewer with no folds") as self:
    with before.all:
        self.home = ExampleHome()
        self.session = _session_of_code_files()
        (Path(self.session.checkout.root) / _MARKDOWN_FILE).write_text(_MARKDOWN_TEXT, encoding="utf-8")
        with patch.object(SavedGraph, "from_file", side_effect=AssertionError("read what the last validate saved")):
            opened = self.session.file(_MARKDOWN_FILE)
            self.sections = [(section.name, section.range.start_line, section.range.end_line) for section in opened.sections]
            self.folds = opened.folds

    with after.all:
        shutil.rmtree(Path(self.session.checkout.root), ignore_errors=True)
        self.home.close()

    with it("should answer each heading's section, from its heading through its last line before the next as high"):
        expect(self.sections).to(equal([("checkout", 1, 11), ("place-an-order", 3, 4), ("pay", 6, 11)]))

    with it("should answer no fold, since none was asked"):
        expect(self.folds).to(equal([]))

    with context("that is a code file"):
        with it("should answer no section, since a line opening with # is a comment there"):
            expect(self.session.file(_OPENED_FILE).sections).to(equal([]))


# Card ff6d88a35590: a session's graph opens by names (card baf9af6cecfc), so a file shown with the rules only the whole
# working copy finds reads that file into the graph itself, or the view finds nothing of it there.
_CROSS_FILE = "work/code/module_2.py"

with description("a session's file shown with the rules only the whole working copy finds, on a graph opened by names") as self:
    with before.all:
        self.home = ExampleHome()
        self.session = _session_of_code_files()
        self.session.session_graph.current()
        self.read_before = self.session.graph.reads.has_read(Path(self.session.checkout.root) / _CROSS_FILE)
        self.session.file(_CROSS_FILE, cross_file=True).reaches

    with after.all:
        shutil.rmtree(Path(self.session.checkout.root), ignore_errors=True)
        self.home.close()

    with it("should find the file not read before it is shown"):
        expect(self.read_before).to(equal(False))

    with it("should read the file into the session's graph"):
        expect(self.session.graph.reads.has_read(Path(self.session.checkout.root) / _CROSS_FILE)).to(equal(True))


# Card 300fb6bcbc31: a file shown with those rules had the whole check read every changed file of the repository before it
# answered, 308 s on the cdd server on 2026-12-15 with 250 of them changed.
def _class_of(name: str, uses: str = "") -> str:
    body = f"        return {uses}().open()\n" if uses else "        return None\n"
    return (f"from code.{uses.lower()} import {uses}\n\n\n" if uses else "") + f"class {name}:\n    def open(self) -> None:\n{body}"


class _FilesParsed:
    """The code files parsed while it is held in a chat's call, each by its name."""

    def __init__(self) -> None:
        self.names: list[str] = []
        parsed, names = CodeRead._parsed, self.names
        self._patches = [
            patch.object(CodeRead, "_parsed", lambda read, file, resolved: (names.append(file.name), parsed(read, file, resolved))[1]),
        ]
        self._answering = CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True)))

    def __enter__(self) -> "_FilesParsed":
        for held in (*self._patches, self._answering):
            held.__enter__()
        return self

    def __exit__(self, *raised) -> None:
        for held in (self._answering, *self._patches):
            held.__exit__(None, None, None)


def _unused(shown) -> bool:
    """Whether a file shown is said to hold a class nothing uses, which only the other files can tell."""
    return any(found.violation.rule == "delete-unused-classes" for found in shown.violations)


with description("a session's file shown with the rules only the whole working copy finds, with other files changed since") as self:
    with before.all:
        self.home = ExampleHome()
        self.session = _session_of_code_files()
        code = Path(self.session.checkout.root) / "work" / "code"
        for name, uses in (("Cart", ""), ("Desk", "Cart"), ("Lamp", ""), *((f"Shelf{at}", "") for at in range(8))):
            (code / f"{name.lower()}.py").write_text(_class_of(name, uses), encoding="utf-8")
        self.session.session_graph.current()
        with _FilesParsed():
            self.unused_before = _unused(self.session.file("work/code/cart.py", cross_file=True))
        for name in ("Desk", "Lamp"):
            (code / f"{name.lower()}.py").write_text(_class_of(name) + "\n", encoding="utf-8")
        with _FilesParsed() as parsed:
            shown = self.session.file("work/code/cart.py", cross_file=True)
            self.unused_after = _unused(shown)
        self.parsed = parsed.names
        # The Cross-file switch reads every file in the background (the person, 2026-12-16; card 66d34c3befd1).
        self.session.graph.reads.every_file_read.wait()
        self.files_left = self.session.file("work/code/cart.py", cross_file=True).files_left

    with after.all:
        shutil.rmtree(Path(self.session.checkout.root), ignore_errors=True)
        self.home.close()

    with it("should find what is broken now that another file uses it no more"):
        expect((self.unused_before, self.unused_after)).to(equal((False, True)))

    with it("should read again the changed file that used it before it answers"):
        expect(self.parsed).to(contain("desk.py"))

    with it("should read every other file in the background, so none is left once that read ends"):
        expect(self.files_left).to(equal(""))


# Card 6b3c6bef9123: the panel counts a file's violations from the session's graph, which names the file from the
# session's folder (code/ticket.py), and leaves out those a person accepted; the file viewer reads the file on its own
# from the project's root (work/code/ticket.py) and the rules that compare files from the session's folder.
_TICKET = "work/code/ticket.py"
_TICKET_CODE = "class Ticket:\n    def activate(self) -> int:\n        return 86400\n\n    def close(self) -> int:\n        return 3600\n"


def _told(violation) -> tuple:
    """A violation as both reads agree on it: its rule, the node it is on named without its file, and its message."""
    return (violation.rule, node_within_file(violation.node_id, violation.location), violation.message)


def _seen_by_viewer(session) -> list[tuple]:
    """Each violation the file viewer shows in the ticket's file, read with its own rules and those that compare files."""
    return sorted(_told(found.violation) for found in session.file(_TICKET, rules=True, cross_file=True).violations)


def _held_by_panel(session) -> list:
    """Each violation the panel counts in the ticket's file, whichever of the session's folders names it."""
    ticket = (Path(session.checkout.root) / _TICKET).resolve()
    folders = (Path(session.work_root), Path(session.checkout.root))
    return [violation for violation in session.session_graph.violations_held("clean_engineering") if any((folder / violation.location).resolve() == ticket for folder in folders)]


with description("a session's file shown with its own rules and those that compare files, in a session working in a folder of its project") as self:
    with before.all:
        self.home = ExampleHome()
        self.session = _session_of_code_files()
        (Path(self.session.checkout.root) / _TICKET).write_text(_TICKET_CODE, encoding="utf-8")
        self.session.session_graph.current()
        self.viewer_before = _seen_by_viewer(self.session)
        self.panel_before = sorted(_told(violation) for violation in _held_by_panel(self.session))

    with after.all:
        shutil.rmtree(Path(self.session.checkout.root), ignore_errors=True)
        self.home.close()

    with it("should show the violations the panel counts in it"):
        expect(self.viewer_before).to(equal(self.panel_before))

    # One accepted as the session's graph names the file (code/ticket.py), one as the file's own read names it from the
    # project's root (work/code/ticket.py).
    with context("with a violation a person accepted under each of the session's folders"):
        with before.all:
            held = _held_by_panel(self.session)
            self.accepted = [violation for violation in held if violation.rule == "delete-unused-classes" or violation.node_id.endswith(":activate:Ticket")]
            for violation in self.accepted:
                self.session.accepted_violations.accept(violation)
            self.viewer_after = _seen_by_viewer(self.session)
            self.panel_after = sorted(_told(violation) for violation in _held_by_panel(self.session))

        with it("should be accepted under both folders"):
            expect(sorted(violation.location for violation in self.accepted)).to(equal(["code/ticket.py", "work/code/ticket.py"]))

        with it("should leave out of the viewer each violation the panel leaves out"):
            expect(self.viewer_after).to(equal(self.panel_after))

        with it("should still show the violations nobody accepted"):
            expect([rule for rule, _node, _message in self.viewer_after]).to(equal(["missing-module-context", "provide-meaningful-context"]))
