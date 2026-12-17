"""A class of a module's model markdown that its tools name by that markdown, its card, when code declares it too: the
knowledge graph holds one class, at the path its code gives it, written on the card as well, so a tool names it by the
card at that path; a tool that names it at a path the graph holds no class of the card at is refused naming the paths
of the classes the card's file holds, so the caller can name it again (card 602c21c704a5: ooad-class.new_member on
tools/.context/tools-model.md at 'Queue' and at 'tools/Queue' answered only that no class was there). A member added on
the card that the code already declares is written on the card alone, the code left as it was, and the drawing beside
the card draws it on the page that holds the class (card 6abdd11a0680: ooad-class.new_member appended a second
Queue.accept_reviews to code that declared it, and drew a new page in front of the drawing's own)."""

import re

import json
import threading
import time
from contextlib import contextmanager

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from cdd_guidance.practices.clean_engineering.model.base_class_model import CardListsNoMembers
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.drawn_again import DrawnAgain
from harness.graph.file_texts import FileTexts
from harness.graph.render_stamps import RenderStamps
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.markdown.format import Format
from harness.graph.persistent_node import OwnLinesNotWritten, PersistentNodeNotFound
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

_MODEL = "tools/.context/tools-model.md"
_FILES = {
    "tools/.context/module-context.md": "# tools\n",
    _MODEL: "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n------\n----\n+ show(): Queue\n\n## GivenAnswer\n\nAn answer waiting to be sent.\n",
    "tools/prompt_queue/prompt_queue.py": 'class Queue:\n    def show(self) -> "Queue":\n        return self\n\n    def accept_reviews(self) -> dict:\n        """Approve every review waiting on the queue."""\n        return {}\n',
}
_CODE = "tools/prompt_queue/prompt_queue.py"
_DRAWING = "tools/.context/tools-model.drawio"
# The one drawing a project keeps of its modules.
_MODULES_DRAWING = ".context/modules.drawio"
# The path the graph holds the class at: the package of the code that declares it, under the module.
_QUEUE = "tools/prompt-queue/queue"
# The path of a class only the card declares: the module the model markdown describes.
_GIVEN_ANSWER = "tools/given-answer"
# The projects the examples hold open (``_projects_closed``).
_OPEN: list["_ToolsProject"] = []
_TOOLSETS = ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "cdd_guidance.practices.clean_engineering.model.base_class_model:Module", "space.session.sessions:Sessions", "harness.graph.graph:Graph")


# A section of the model markdown that is read as a class named by its whole heading, words, spaces and all, as
# graph-populate-model.md writes "What a practice declares on its PracticeGuidance".
_SECTION = "What a practice declares on its PracticeGuidance"
_SECTION_PATH = "tools/what-a-practice-declares-on-its-practice-guidance"
_SECTION_TEXT = f"## {_SECTION}\n\nThe graph names no practice.\n\n- `types` — its node types.\n"
_FORMAT_SETTINGS = "The formats each fidelity of each practice is read and written in."


# Card 19075971dc24: a class holding a property, on its card and in its code, which ooad-class.remove_member names by
# its path under the class; every property's path was its bare name, the same for every class that had one.
_WITH_ROOT = {
    _MODEL: "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n------\n+ root: str\n----\n+ show(): Queue\n",
    _CODE: 'class Queue:\n    root: str\n\n    def show(self) -> "Queue":\n        return self\n',
}
# The same property assigned in the constructor, as space/session/practices/practice_session_output.py assigns its
# fields: the code's own read of the class holds no line declaring it, only the statement assigning it.
_ASSIGNING_ROOT = {
    _MODEL: "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n------\n+ root: str\n+ is_root_chosen: bool\n----\n+ show(): Queue\n",
    _CODE: 'class Queue:\n    def __init__(self) -> None:\n        self.root = ""\n        self.is_root_chosen = False\n\n    def show(self) -> "Queue":\n        return self\n',
}


# A class under a decorator, whose lines begin at the decorator while the graph holds it at its `class` line, with another
# class below it: a member added at its foot stood past the end the graph kept for it, so the graph dropped it, and
# ooad-class.remove_member then refused the member just added (card 33c0429ed024).
_DECORATED = {
    _CODE: 'from dataclasses import dataclass\n\n\n@dataclass\nclass Queue:\n    def show(self) -> "Queue":\n        return self\n\n\nclass Below:\n    pass\n',
}


# A class of the code no card of the model markdown declares, holding plain class attributes, as a rule class does.
_LONE = '\n\nclass Lone:\n    slug = "lone"\n    node_types = ("Queue",)\n'
_LONE_PATH = "tools/prompt-queue/lone"


# A spec beside the code whose private helper class is at the path of the class Queue, since a path drops the underscore.
_HELPER_SPEC = {"tools/prompt_queue/queue_page_spec.py": "class _Queue:\n    def show(self) -> None:\n        return None\n"}


# How long another call holds the graph's reads at most: a call that waits for them takes at least this long.
_HELD_SECONDS = 2.0


@contextmanager
def _held_by_another_call(reads):
    """The graph's reads held by another call's thread while the block runs, as a refresh holds them; let go of when the
    block ends, or after _HELD_SECONDS, whichever comes first."""
    taken, done = threading.Event(), threading.Event()

    def hold() -> None:
        with reads.changing:
            taken.set()
            done.wait(_HELD_SECONDS)

    holder = threading.Thread(target=hold, daemon=True)
    holder.start()
    taken.wait(_HELD_SECONDS)
    try:
        yield
    finally:
        done.set()
        holder.join(_HELD_SECONDS)


# What a person writes at the top of the code while a tool edits it.
_BY_HAND = "import os\nimport re\n"


@contextmanager
def _written_above_by_hand(file):
    """A person writing lines at the top of file just after the first write a tool makes of it while the block runs,
    before the graph reads what the tool wrote."""
    write, waiting = FileTexts.write, [file.resolve()]

    def written(texts, path, lines):
        write(texts, path, lines)
        if path.resolve() in waiting:
            waiting.clear()
            file.write_text(_BY_HAND + file.read_text(encoding="utf-8"), encoding="utf-8")

    FileTexts.write = written
    try:
        yield
    finally:
        FileTexts.write = write


def _projects_closed() -> None:
    """Close every project open, each once the writes waiting after its edits' answers are made: a project whose folder
    went first left them failing on files that were gone, printed beside the examples as if one had failed."""
    while _OPEN:
        _OPEN.pop().settled()
    OPEN_PROJECTS.close_all()


class _ToolsProject:
    """A throwaway project holding the tools module, its model markdown and the code of its Queue, its session's
    Clean Engineering model written in markdown, whose class tools run on a ProjectToolsets; the model markdown ends
    with more, such as a section, when given, and the project holds files besides, when given."""

    def __init__(self, formats: tuple[str, ...] = ("markdown",), more: str = "", files: dict[str, str] | None = None) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "main"
        session.mkdir(parents=True)
        practices = {"clean_engineering": {"enabled": True, "fidelities": {"modules": {"formats": [each for each in formats if each != "python"]}, "model": {"formats": list(formats)}}}}
        (session / "session.json").write_text(json.dumps({"name": "main", "workpath": str(self.root), "practices": practices}), encoding="utf-8")
        for relative, text in {**_FILES, _MODEL: _FILES[_MODEL] + (f"\n{more}" if more else ""), **(files or {})}.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in _TOOLSETS])
        _OPEN.append(self)

    def settled(self) -> None:
        """Make the writes still waiting after an edit's answer."""
        graph = ToolCall({}, self.root).session.session_graph.graph
        if graph is not None:
            WRITES_AFTER_ANSWER.of(graph.changes).write_waiting()

    def call(self, tool: str, **arguments):
        return json.loads(json.dumps(self.server.invoke(tool, arguments), default=data_of))

    def chat_call(self, tool: str, **arguments):
        """What a chat's agent is sent for a call of tool, as the cdd server answers a chat (``McpHost.answer_for_chat``)."""
        host = McpHost(self.server)
        return json.loads(json.dumps(host.answer_for_chat(ToolCall(arguments, self.root, ToolRequest(tool=tool, mcp_host=host)), None), default=data_of))

    def held_at_first_line(self, path: str) -> None:
        """Have the graph hold the class at path at the document's first line, the line of another card, the title, as
        a graph read back from its saved file held a card its read never placed before a saved line of 0 was kept as no
        line (card e48b9d7f40ab)."""
        session = ToolCall({}, self.root).session
        session.session_graph.current_of("clean_engineering", [self.root / _MODEL])
        graph = session.session_graph.graph
        practice = next(each for each in graph.practices.opened.values() if each.key == "clean_engineering")
        node = next(each for each in practice.reading.in_graph.nodes("OoadClass") if each.path == path)
        node.source.start_line, node.source.end_line = 1, 1

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def read(self, file: str) -> None:
        """Have the session's graph read file, as a graph of the whole working copy holds it."""
        ToolCall({}, self.root).session.session_graph.current_of("clean_engineering", [self.root / file])

    def changed_by_hand(self, file: str, old: str, new: str) -> None:
        """Have the graph read file, then write new in place of old in it, as a person's editor does, the graph not told."""
        self.read(file)
        (self.root / file).write_text(self.text(file).replace(old, new), encoding="utf-8")

    def members_held(self, path: str) -> list[tuple[str, int]]:
        """The name and first line of each member the session's graph holds under the class at path, by name."""
        graph = ToolCall({}, self.root).session.session_graph.graph
        in_graph = next(each for each in graph.practices.opened.values() if each.key == "clean_engineering").reading.in_graph
        held = next(each for each in in_graph.nodes("OoadClass") if each.path == path)
        return sorted((child.name, child.source.start_line) for child in in_graph.edge_index.direct_children(held))

    def waiting(self, format: str) -> list[str]:
        """The operation of each change still waiting for format in the session's change log."""
        graph = ToolCall({}, self.root).session.session_graph.graph
        return [change.operation for each in graph.active_fidelity_formats if each.format == format for change in graph.changes.waiting_for(each)]

    def drawn(self) -> None:
        """Draw the card's model beside it on one page named for the module, tools, as the project's own drawing is,
        and have the graph read the drawing."""
        session = ToolCall({}, self.root).session
        session.session_graph.current_of("clean_engineering", [self.root / _MODEL])
        graph = session.session_graph.graph
        drawing = self.root / _DRAWING
        drawing.write_text("", encoding="utf-8")
        practice = next(each for each in graph.practices.opened.values() if each.key == "clean_engineering")
        # Drawn as the project's own drawing was, before this graph wrote it, so it keeps no stamp of it.
        DrawnAgain(RenderStamps(), drawing, Format("drawio")).drawn_from_graph(practice.formats, graph, [self.root / _MODEL])
        text = drawing.read_text(encoding="utf-8")
        drawing.write_text(re.sub(r'<diagram name="[^"]*" id="[^"]*"', '<diagram name="tools" id="page-tools"', text), encoding="utf-8")
        session.session_graph.read_again([drawing])

    def modules_drawn(self, cards: list[str]) -> None:
        """Draw the modules cards describe on the project's modules drawing."""
        session = ToolCall({}, self.root).session
        files = [self.root / card for card in cards]
        session.session_graph.current_of("clean_engineering", files)
        graph = session.session_graph.graph
        drawing = self.root / _MODULES_DRAWING
        drawing.parent.mkdir(exist_ok=True)
        drawing.write_text("", encoding="utf-8")
        practice = next(each for each in graph.practices.opened.values() if each.key == "clean_engineering")
        DrawnAgain(RenderStamps(), drawing, Format("drawio")).drawn_from_graph(practice.formats, graph, files)
        session.session_graph.read_again([drawing])


with description("a class of a module's model markdown that code declares too, named by its card"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = _ToolsProject()

    with after.all:
        _projects_closed()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with description("at a path the graph holds no class of the card at"):
        with before.all:
            # The first call reads the project's graph, which takes longer than one example may.
            try:
                self.project.call("ooad-class.new_member", file=_MODEL, read_path="Queue", declaration="accept_reviews(): dict")
                self.refused = None
            except PersistentNodeNotFound as refused:
                self.refused = refused

        with it("should refuse, naming the path of each class the card's file holds"):
            expect(str(self.refused)).to(contain(_QUEUE))

        with context("the path of the folder its card is in"):
            with before.all:
                self.by_folder = _ToolsProject(("markdown", "python"))
                try:
                    self.by_folder.call("ooad-class.new_member", file=_MODEL, read_path="tools/queue", declaration="close(): None")
                    self.refused_by_folder = ""
                except PersistentNodeNotFound as refused:
                    self.refused_by_folder = str(refused)

            with it("should refuse, naming the path its code gives it, with the card and the code as they were"):
                expect((_QUEUE in self.refused_by_folder, self.by_folder.text(_MODEL), self.by_folder.text(_CODE))).to(equal((True, _FILES[_MODEL], _FILES[_CODE])))

        # Issue 241: ooad-class.new_member at 'ddd-reading' in ddd-model.md waited over a minute for the graph's reads,
        # which other calls held, only to be refused; its caller heard "still running" five times and never the refusal.
        with context("while another call holds the graph's reads"):
            with before.all:
                reads = ToolCall({}, self.project.root).session.session_graph.graph.reads
                with _held_by_another_call(reads):
                    began = time.monotonic()
                    try:
                        self.project.call("ooad-class.new_member", file=_MODEL, read_path="Queue", declaration="accept_reviews(): dict")
                        self.refused_at_once = None
                    except PersistentNodeNotFound as refused:
                        self.refused_at_once = refused
                    self.seconds = time.monotonic() - began

            with it("should refuse without waiting for that call"):
                expect(self.seconds < _HELD_SECONDS).to(equal(True))

            with it("should refuse word for word as a call that waits for the reads is refused"):
                expect(str(self.refused_at_once)).to(equal(str(self.refused)))

    with description("at the path its code gives it"):
        with before.all:
            self.project.call("ooad-class.new_member", file=_MODEL, read_path=_QUEUE, declaration="accept_reviews(): dict")

        with it("should write the member on the class's card"):
            expect(self.project.text(_MODEL)).to(contain("+ accept_reviews(): dict"))

    with context("that has a property taken off, named by its path under the class"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"), files=_WITH_ROOT)
            self.project.call("ooad-class.remove_member", file=_MODEL, read_path=_QUEUE, member=f"{_QUEUE}/root")

        with it("should take the property off the card"):
            expect(self.project.text(_MODEL)).to(contain("## Queue\n\nThe work a chat has queued.\n\n------\n----\n+ show(): Queue\n"))

        with it("should take the property out of the code"):
            expect(self.project.text(_CODE)).to(equal('class Queue:\n    def show(self) -> "Queue":\n        return self\n'))

    with context("that has a property its constructor assigns taken off"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"), files=_ASSIGNING_ROOT)
            self.project.call("ooad-class.remove_member", file=_MODEL, read_path=_QUEUE, member=f"{_QUEUE}/root")

        with it("should take the statement assigning it out of the constructor, the other statements as they were"):
            expect(self.project.text(_CODE)).to(equal('class Queue:\n    def __init__(self) -> None:\n        self.is_root_chosen = False\n\n    def show(self) -> "Queue":\n        return self\n'))

    with context("that code declares under a decorator, above another class, given a member"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"), files=_DECORATED)
            self.project.call("ooad-class.new_member", file=_MODEL, read_path=_QUEUE, declaration="close(): None")
            self.project.settled()
            self.added = self.project.text(_CODE)

        with it("should declare the member in the code"):
            expect(self.added.count("def close(")).to(equal(1))

        with context("then another, while a person writes lines above the class"):
            with before.all:
                self.written = _ToolsProject(("markdown", "python"), files=_DECORATED)
                self.written.read(_CODE)
                with _written_above_by_hand(self.written.root / _CODE):
                    self.written.call("ooad-class.new_member", file=_CODE, read_path=_QUEUE, declaration="close(): None")
                    self.written.settled()

            with it("should hold the class as a read of the file does, the person's lines kept"):
                expect((self.written.text(_CODE).startswith(_BY_HAND), self.written.members_held(_QUEUE))).to(equal((True, [("close", 11), ("show", 8)])))

        with context("then that member taken off"):
            with before.all:
                self.project.call("ooad-class.remove_member", file=_MODEL, read_path=_QUEUE, member=f"{_QUEUE}/close")
                self.project.settled()

            with it("should leave the card and the code as they were"):
                expect((self.project.text(_MODEL), self.project.text(_CODE))).to(equal((_FILES[_MODEL], _DECORATED[_CODE])))


with description("a member the code of a class already declares, added on the class's card with its code and drawing active"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = _ToolsProject(("markdown", "python", "drawio"))
        self.project.drawn()
        self.project.call("ooad-class.new_member", file=_MODEL, read_path=_QUEUE, declaration="accept_reviews(): dict")

    with after.all:
        _projects_closed()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with it("should write the member on the class's card"):
        expect(self.project.text(_MODEL)).to(contain("+ accept_reviews(): dict"))

    with it("should leave the code declaring the member once"):
        expect(self.project.text(_CODE).count("def accept_reviews(")).to(equal(1))

    with it("should keep the code's declaration of the member as it was written"):
        expect(self.project.text(_CODE)).to(contain('"""Approve every review waiting on the queue."""'))

    with it("should draw on the drawing's own page alone"):
        expect(re.findall(r'<diagram name="([^"]*)"', self.project.text(_DRAWING))).to(equal(["tools"]))

    with it("should draw the member on that page"):
        expect(self.project.text(_DRAWING)).to(contain("accept_reviews"))

    with description("then a member the code does not declare"):
        with before.all:
            started = time.perf_counter()
            self.project.call("ooad-class.new_member", file=_MODEL, read_path=_QUEUE, declaration="close(): None")
            self.seconds = time.perf_counter() - started

        with it("should declare the member in the code"):
            expect(self.project.text(_CODE).count("def close(")).to(equal(1))

        with it("should write it in every format within a second, as one node edit does"):
            expect(self.seconds < 1.0).to(equal(True))


with description("a class with a card, while a spec beside its code has a private class of the same name"):
    # Change 2100: harness/graph's _Graph, a helper of persistent_node_drawings_spec.py, is at the path of Graph, so the
    # card joined neither, and markdown could not write the member added to Graph through its code.
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = _ToolsProject(("markdown", "python"), files=_HELPER_SPEC)
        self.project.call("ooad-class.new_member", file=_CODE, read_path=_QUEUE, declaration="close(): None")

    with after.all:
        _projects_closed()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with it("should write a member added through the code on the class's card"):
        expect(self.project.text(_MODEL)).to(contain("+ close(): None"))

    with it("should declare the member in the class's own code"):
        expect(self.project.text(_CODE).count("def close(")).to(equal(1))

    with it("should leave the spec's private class as it was"):
        expect(self.project.text("tools/prompt_queue/queue_page_spec.py")).to(equal(_HELPER_SPEC["tools/prompt_queue/queue_page_spec.py"]))


# Card 9b7ac53f1672: ooad-class.edit_description on space/kanban/.context/kanban-model.md at space/kanban/ticket wrote
# the card's whole paragraph over the docstring of Ticket in space/kanban/ticket.py. The card's description and the
# code's docstring are two texts, each written for its own reader.
_DOCUMENTED_CODE = {_CODE: 'class Queue:\n    """Hold the cards a chat queued."""\n\n    def show(self) -> "Queue":\n        return self\n'}
# Card 0b5d20ce528c: a card may write its description as `- ` bullets, each with its `  - ->` calls under it, as
# space/guidance_panel/.context/files-app-model.md does; the card's read takes them all as the description, so an edit of
# the description writes over them all.
_BULLETED_MODEL = {_MODEL: (
    "# tools\n\n## Queue\n\n- The work a chat has queued.\n- `show()` shows it to the person.\n  - -> Chat.show\n\n------\n----\n+ show(): Queue\n\n"
    "## GivenAnswer\n\n- An answer waiting to be sent.\n- **Invariant:** sent once.\n  - -> Chat.send\n"
)}


with description("a class's description, written on its card and as its code's docstring, with both active"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with after.all:
        _projects_closed()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with description("that is edited on the card"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"), files=_DOCUMENTED_CODE)
            self.project.call("ooad-class.edit_description", file=_MODEL, read_path=_QUEUE, description="Every card a chat queued, in order.")

        with it("should write the description on the card"):
            expect(self.project.text(_MODEL)).to(contain("## Queue\n\nEvery card a chat queued, in order.\n"))

        with it("should leave the code's docstring as it was"):
            expect(self.project.text(_CODE)).to(equal(_DOCUMENTED_CODE[_CODE]))

    with description("that is edited through the code"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"), files=_DOCUMENTED_CODE)
            self.project.call("ooad-class.edit_description", file=_CODE, read_path=_QUEUE, description="The cards, first to last.")

        with it("should write the description as the code's docstring"):
            expect(self.project.text(_CODE)).to(contain('"""The cards, first to last."""'))

        with it("should leave the card's description as it was"):
            expect(self.project.text(_MODEL)).to(contain("## Queue\n\nThe work a chat has queued.\n"))

    with context("that is written as bullets on the card"):
        with before.all:
            self.project = _ToolsProject(files=_BULLETED_MODEL)
            self.project.call("ooad-class.edit_description", file=_MODEL, read_path=_QUEUE, description="Every card a chat queued, in order.")
            self.project.call("ooad-class.edit_description", file=_MODEL, read_path=_GIVEN_ANSWER, description="An answer to send.")

        with it("should write the description in place of every bullet, the card's members as they were"):
            expect(self.project.text(_MODEL)).to(contain("## Queue\n\nEvery card a chat queued, in order.\n\n------\n----\n+ show(): Queue\n\n## GivenAnswer\n"))

        with it("should write the description in place of every bullet of a card that writes nothing else"):
            expect(self.project.text(_MODEL)).to(equal("# tools\n\n## Queue\n\nEvery card a chat queued, in order.\n\n------\n----\n+ show(): Queue\n\n## GivenAnswer\n\nAn answer to send.\n"))


# ooad-model.md headed ClassCard `ClassCard (markdown/class_card.py)`, which the graph held as a class of its own beside
# the code's (card e8ba6f4fecb3, from 3d9b1ed796bd).
with description("a class whose card's heading names its file in brackets"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = _ToolsProject(("markdown", "python"), files={_MODEL: _FILES[_MODEL].replace("## Queue\n", "## Queue (prompt_queue/prompt_queue.py)\n")})
        self.project.call("ooad-class.new_member", file=_MODEL, read_path=_QUEUE, declaration="close(): None")

    with after.all:
        _projects_closed()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with it("should be edited at the path its code gives it, its heading as it was"):
        expect(self.project.text(_MODEL)).to(contain("## Queue (prompt_queue/prompt_queue.py)\n\nThe work a chat has queued.\n\n------\n----\n+ show(): Queue\n+ close(): None\n"))

    with it("should have the member declared in its code"):
        expect(self.project.text(_CODE)).to(contain("def close(self) -> None:"))


# Session's robot added members to ReadFromPath, which only space/session's model markdown declares, and was answered
# read-from-path, its folder lost: the edit reads the card again, and the answer stood on the node that read replaced
# (card e8ba6f4fecb3).
with description("a member added by a chat's agent to a class only its card declares"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = _ToolsProject()
        self.answered = [
            self.project.chat_call("ooad-class.new_member", file=_MODEL, read_path=_GIVEN_ANSWER, declaration=declaration)
            for declaration in ("GivenAnswer(text: str)", "is_sent(): bool", "{property} highest: int")
        ]

    with after.all:
        _projects_closed()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with it("should answer the class at the path its tools name it by"):
        expect([answer["read_path"] for answer in self.answered]).to(equal([_GIVEN_ANSWER] * 3))


with description("a class added just after a class card of a module's model markdown"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    # Card 68ad8c8d44f3: ooad-class.new_class_after after GivenAnswer in tools/.context/tools-model.md was refused with
    # OwnLinesNotWritten, since every class of a module's model markdown is held under the module it describes.
    with description("that only the card declares"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.project = _ToolsProject()
            started = time.perf_counter()
            self.project.call("ooad-class.new_class_after", file=_MODEL, read_path=_GIVEN_ANSWER, name="NewItem", description="An item a call creates whole.")
            self.seconds = time.perf_counter() - started

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should write the new class's card, its description under it, after that card"):
            expect(self.project.text(_MODEL)).to(contain("## GivenAnswer\n\nAn answer waiting to be sent.\n\n## NewItem\n\nAn item a call creates whole.\n"))

        with it("should hold the new class in the module the markdown describes, where its tools find it"):
            self.project.call("ooad-class.edit_description", file=_MODEL, read_path="tools/new-item", description="An item made whole.")
            expect(self.project.text(_MODEL)).to(contain("## NewItem\n\nAn item made whole.\n"))

        with it("should write it within a second, as one node edit does"):
            expect(self.seconds < 1.0).to(equal(True))

    with description("that the code declares too, named at the path its code gives it"):
        with before.all:
            self.project = _ToolsProject()
            self.project.call("ooad-class.new_class_after", file=_MODEL, read_path=_QUEUE, name="Bot", description="A robot the chat hands cards to.")

        with it("should write the new class's card between that card and the next"):
            expect(self.project.text(_MODEL)).to(contain("+ show(): Queue\n\n## Bot\n\nA robot the chat hands cards to.\n\n## GivenAnswer\n"))

        with it("should hold the new class in the module the markdown describes, not the code's package"):
            self.project.call("ooad-class.edit_description", file=_MODEL, read_path="tools/bot", description="A robot.")
            expect(self.project.text(_MODEL)).to(contain("## Bot\n\nA robot.\n"))

    # Card 5ccdc8d8fc57: ooad-class.new_class_after LinkedFile after FileText on space/session/files/.context/files-model.md
    # wrote the card and no class in file_manager.py, which declares FileText, while new_member writes both.
    with context("that the code declares too, with the code's language active"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"))
            self.answered = self.project.call("ooad-class.new_class_after", file=_MODEL, read_path=_QUEUE, name="Bot", description="A robot the chat hands cards to.")

        with it("should write the new class's card between that card and the next"):
            expect(self.project.text(_MODEL)).to(contain("+ show(): Queue\n\n## Bot\n\nA robot the chat hands cards to.\n\n## GivenAnswer\n"))

        with it("should declare the new class just after that class in its code, its description as its doc comment"):
            expect(self.project.text(_CODE)).to(equal(_FILES[_CODE] + '\n\nclass Bot:\n    """A robot the chat hands cards to."""\n\n    pass\n'))

        with it("should answer the class at the path its code gives it"):
            expect(self.answered["path"]).to(equal("tools/prompt-queue/bot"))

    # Card b79f8c85c203: ooad-class.new_class_after on harness/graph/.context/graph-populate-model.md after FileTexts
    # answered FileTexts, the class it was called on, rather than the class it added.
    with description("by a chat's agent"):
        with before.all:
            self.project = _ToolsProject()
            self.answered = self.project.chat_call("ooad-class.new_class_after", file=_MODEL, read_path=_QUEUE, name="Bot", description="A robot the chat hands cards to.")

        with it("should answer the class it added"):
            expect(self.answered["name"]).to(equal("Bot"))

    # Card b79f8c85c203: ooad-class.new_class_after after "What a practice declares on its PracticeGuidance" was refused,
    # the graph holding that section at no line of its own, and wrote a level-1 card at the end of the document's title.
    with description("that is a section named by its whole heading"):
        with before.all:
            self.project = _ToolsProject(more=_SECTION_TEXT)
            self.project.call("ooad-class.new_class_after", file=_MODEL, read_path=_SECTION_PATH, name="FormatSettings", description=_FORMAT_SETTINGS)

        with it("should write the new class's card after the section, at the section's level"):
            expect(self.project.text(_MODEL)).to(contain(f"- `types` — its node types.\n\n## FormatSettings\n\n{_FORMAT_SETTINGS}\n"))

    # Card 5f6847ca70a3: ooad-class.new_class_after on cdd_guidance/practices/clean_engineering/reading/kept_reads.py
    # after KeptReads was refused with "OwnLinesNotWritten: python cannot write the add of PythonClass KeptReads on its
    # own lines", so no tool added a class to a Python file.
    with description("in the code that declares a class, named by that code"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"))
            started = time.perf_counter()
            self.answered = self.project.call("ooad-class.new_class_after", file=_CODE, read_path=_QUEUE, name="Bot", description="A robot the chat hands cards to.")
            self.seconds = time.perf_counter() - started

        with it("should declare the new class just after that class, its description as its doc comment"):
            expect(self.project.text(_CODE)).to(equal(_FILES[_CODE] + '\n\nclass Bot:\n    """A robot the chat hands cards to."""\n\n    pass\n'))

        with it("should answer the class it added"):
            expect(self.answered["name"]).to(equal("Bot"))

        with it("should leave the class's card and the rest of the model markdown as they were"):
            expect(self.project.text(_MODEL)).to(equal(_FILES[_MODEL]))

        with it("should write it within a second, as one node edit does"):
            expect(self.seconds < 1.0).to(equal(True))

        with it("should hold the new class at the path its code gives it, where its tools find it"):
            self.project.call("ooad-class.edit_description", file=_CODE, read_path="tools/prompt-queue/bot", description="A robot.")
            expect(self.project.text(_CODE)).to(contain('class Bot:\n    """A robot."""\n'))

    # Card 1d714c1b67d9: ooad-class.new_class_after on cdd_guidance/practices/ddd/rules/tactical.py after ExactlyOneRoot,
    # a class no model markdown has a card of, waited in the change log for markdown: "markdown cannot write one
    # PythonClass's own lines yet".
    with context("in the code that declares a class no card declares, named by that code, with markdown on"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"), files={_CODE: _FILES[_CODE] + _LONE})
            self.project.call("ooad-class.new_class_after", file=_CODE, read_path=_LONE_PATH, name="Bot", description="A robot the chat hands cards to.")

        with it("should declare the new class just after that class"):
            expect(self.project.text(_CODE)).to(equal(_FILES[_CODE] + _LONE + '\n\nclass Bot:\n    """A robot the chat hands cards to."""\n\n    pass\n'))

        with it("should leave no change waiting for markdown"):
            expect(self.project.waiting("markdown")).to(equal([]))

    with description("held by the graph at a line that heads another card"):
        with before.all:
            self.project = _ToolsProject(more=_SECTION_TEXT)
            self.before = self.project.text(_MODEL)
            self.project.held_at_first_line(_SECTION_PATH)
            try:
                self.project.call("ooad-class.new_class_after", file=_MODEL, read_path=_SECTION_PATH, name="FormatSettings", description=_FORMAT_SETTINGS)
                self.refused = None
            except OwnLinesNotWritten as refused:
                self.refused = refused

        with it("should refuse the add"):
            expect(self.refused).not_to(equal(None))

        with it("should leave the markdown as it was"):
            expect(self.project.text(_MODEL)).to(equal(self.before))

    with after.all:
        _projects_closed()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


# Card f508b2f9cc7d: ooad-class.rename of RootChoiceClient in space/kanban/app/src/kanban/ticket/root-choice-client.ts
# was refused with OwnLinesNotWritten, and on a shorter class wrote the new declaration among the old one's lines: the
# class rendered by TypeScript's adapter, which declares the constructor's field apart and leaves out comments, lined up
# with the file's lines nowhere near the declaration line.
_DIALOG = "tools/src/root-choice-client.ts"
_DIALOG_TEXT = """import type { BoardPage } from './board-page'

// The dialog where a ticket's session works.
export class RootChoiceClient {
  constructor(private readonly page: BoardPage) {}

  // The title of the item being started.
  private starting: string | null = null

  get ticket(): string {
    return this.page.name
  }
}
"""


with description("a class renamed in the code that declares it, named by that code"):
    with context("in TypeScript, whose constructor declares a field and whose members are commented"):
        with before.all:
            self.project = _ToolsProject(("markdown", "typescript"), files={_DIALOG: _DIALOG_TEXT})
            self.project.call("ooad-class.rename", file=_DIALOG, read_path="tools/src/root-choice-client", name="AreasDialogClient")

        with after.all:
            _projects_closed()

        with it("should write the new name on the declaration line, every other line as it was"):
            expect(self.project.text(_DIALOG)).to(equal(_DIALOG_TEXT.replace("class RootChoiceClient", "class AreasDialogClient")))


# Card 16bdb756ecda (issue #273): ooad-class.set_bases(bases=[]) on BoardClient in board-client.tsx answered the class as
# made and wrote nothing, change 993 waiting in the log with "typescript cannot write one TypeScriptClass's own lines
# yet", every later edit of the file behind it: TypeScript's render of the class leaves out a field given a value and a
# getter's `get`, so it lined up with the file's lines nowhere near the declaration.
_BOARD = "tools/src/board-client.tsx"
_BOARD_PATH = "tools/src/board-client"
_BOARD_TEXT = """import { BoardClientGenerated } from './board'

// One read of the board.
export class BoardClient extends BoardClientGenerated {
  private heldColumns: string[] | null = null

  get shownColumns(): string[] {
    this.heldColumns ??= []
    return this.heldColumns
  }
}
"""
_BOARD_ON_TWO_LINES = _BOARD_TEXT.replace("export class BoardClient extends", "export class BoardClient\n  extends")


with description("a TypeScript class's bases given in the code that declares it, named by that code"):
    with context("on a declaration of one line"):
        with before.all:
            self.project = _ToolsProject(("markdown", "typescript"), files={_BOARD: _BOARD_TEXT})
            self.project.call("ooad-class.set_bases", file=_BOARD, read_path=_BOARD_PATH, bases=[])
            self.project.settled()

        with after.all:
            _projects_closed()

        with it("should write the bases on the declaration line alone, every other line as it was"):
            expect(self.project.text(_BOARD)).to(equal(_BOARD_TEXT.replace("export class BoardClient extends BoardClientGenerated {", "export class BoardClient {")))

        with it("should leave no change waiting for typescript"):
            expect(self.project.waiting("typescript")).to(equal([]))

    with context("on a declaration whose bases run onto the next line, which typescript cannot write"):
        with before.all:
            self.project = _ToolsProject(("markdown", "typescript"), files={_BOARD: _BOARD_ON_TWO_LINES})
            try:
                self.project.call("ooad-class.set_bases", file=_BOARD, read_path=_BOARD_PATH, bases=[])
                self.refused = None
            except OwnLinesNotWritten as refused:
                self.refused = refused

        with after.all:
            _projects_closed()

        with it("should refuse the edit, naming typescript and the file"):
            expect(str(self.refused)).to(contain(f"typescript cannot write the set_bases of TypeScriptClass BoardClient on its own lines in {_BOARD}"))

        with it("should leave the code as it was"):
            expect(self.project.text(_BOARD)).to(equal(_BOARD_ON_TWO_LINES))

        with it("should leave no change waiting for typescript"):
            expect(self.project.waiting("typescript")).to(equal([]))


# Card c482c64b2805: ooad-class.new_class_after ModuleCardLines on ooad-model.md, change 3401, which
# module_card_lines.py declared and the chat's graph, opened by names, had not read, answered the path of a class no
# code declares, and the next call found no class there.
with description("a class added on a model document, whose code the chat's graph has not read"):
    with before.all:
        parcel = "tools/post/parcel.py"
        self.project = _ToolsProject(files={parcel: "class Parcel:\n    weight: int\n"})
        self.answered = self.project.chat_call("ooad-class.new_class_after", file=_MODEL, read_path=_QUEUE, name="Parcel", description="What is sent.")
        graph = ToolCall({}, self.project.root).session.session_graph.graph
        self.by_names = graph.reads.opened_by_names
        self.project.chat_call("ooad-class.new_member", file=_MODEL, read_path=self.answered["read_path"], declaration="weight: int")

    with after.all:
        _projects_closed()

    with it("should be answered at the path its code gives it"):
        expect((self.by_names, self.answered["read_path"])).to(equal((True, "tools/post/parcel")))

    with it("should take the next edit at that path"):
        expect(self.project.text(_MODEL)).to(contain("## Parcel\n\nWhat is sent.\n\n------\n+ weight: int\n"))


# Card e8ba6f4fecb3: a batch answers its last edit alone, so a member rename before it told nobody the calls it left with
# the old name, and an override in a file the chat's graph had not read kept the old name without a word.
_PARCELS = {
    "tools/post/parcel.py": "class Parcel:\n    weight: int\n\n    def send(self) -> None:\n        pass\n",
    "tools/post/crate.py": "from tools.post.parcel import Parcel as Sent\n\n\nclass Crate(Sent):\n    pass\n",
    "tools/ship/barrel.py": "from tools.post.crate import Crate\n\n\nclass Barrel(Crate):\n    def send(self) -> None:\n        super().send()\n",
    "tools/ship/dock.py": "from tools.ship.barrel import Barrel\n\n\ndef shipped(barrel: Barrel, other) -> None:\n    barrel.send()\n    other.send()\n",
}


with description("a member renamed before the last edit of a batch, its override in a file the chat's graph has not read"):
    with before.all:
        self.project = _ToolsProject(("markdown", "python"), files=_PARCELS)
        named = {"file": "tools/post/parcel.py", "read_path": "tools/post/parcel"}
        renames = [{"member": "tools/post/parcel/send", "name": "post"}, {"member": "tools/post/parcel/weight", "name": "mass"}]
        self.answered = self.project.chat_call("graph.batch", edits=[{"tool": "ooad-class.rename_member", "arguments": {**named, **each}} for each in renames])
        graph = ToolCall({}, self.project.root).session.session_graph.graph
        self.by_names = graph.reads.opened_by_names
        self.kept = [(change.operation, change.node_path) for change in graph.changes.after(0)]

    with after.all:
        _projects_closed()

    with it("should rename the override and each call with it"):
        texts = {file: self.project.text(file) for file in _PARCELS}
        renamed = {file: text.replace("send", "post").replace("other.post", "other.send").replace("weight", "mass") for file, text in _PARCELS.items()}
        expect((self.by_names, texts)).to(equal((True, renamed)))

    with it("should keep the override's rename as a change of its own"):
        expect(self.kept).to(equal([("rename_member", "tools/post/parcel"), ("rename_override", "tools/ship/barrel"), ("rename_member", "tools/post/parcel")]))

    with it("should tell the call it left alone with its own edit"):
        expect([edit["told"] for edit in self.answered["edits"]]).to(equal([{"calls_left_alone": ["tools/ship/dock.py line 6: other.send()"]}, {}]))


# Card e8ba6f4fecb3, change 3643: PracticeGuidance is carded in two documents of its module and the graph holds one of
# them, so every edit left the other as it was without a word.
_POST = "tools/post/.context/post-model.md"
_SENT = "tools/post/.context/sent-model.md"
_PARCEL_CARD = "## Parcel\n\n------\n+ weight: int\n----\n+ send(): None\n"
_TWO_CARDS = {
    "tools/post/parcel.py": "class Sent:\n    pass\n\n\nclass Parcel:\n    weight: int\n\n    def send(self) -> None:\n        pass\n",
    _POST: f"# post\n\n{_PARCEL_CARD}",
    _SENT: f"# sent\n\n{_PARCEL_CARD}",
}
_EDITS_OF_PARCEL = {
    "edit_member": {"member": "tools/post/parcel/weight", "declaration": "weight: float"},
    "rename_member": {"member": "tools/post/parcel/send", "name": "post"},
    "new_member": {"declaration": "size: int"},
    "set_bases": {"bases": ["Sent"]},
    "remove_member": {"member": "tools/post/parcel/weight"},
    "rename": {"name": "Crate"},
}


with description("a class carded in two model documents, edited"):
    with before.all:
        self.project = _ToolsProject(("markdown", "python"), files=_TWO_CARDS)
        self.told = {}
        for tool, arguments in _EDITS_OF_PARCEL.items():
            answered = self.project.chat_call(f"ooad-class.{tool}", file="tools/post/parcel.py", read_path="tools/post/parcel", **arguments)
            self.told[tool] = answered["cards_left_alone"]
        batched = {"tool": "ooad-class.new_member", "arguments": {"file": "tools/post/parcel.py", "read_path": "tools/post/crate", "declaration": "colour: str"}}
        self.one_card = self.project.chat_call("graph.batch", edits=[batched])["edits"][0]["told"]

    with after.all:
        _projects_closed()

    # Card 001bfc807fd2, the person's "accept all" of 2026-12-16: a node keeps a place in every file of a format it is
    # written in, so each edit writes both cards, and neither is left as it was.
    with it("should write each edit on both cards"):
        cards = [self.project.text(file).split("\n", 2)[2] for file in (_POST, _SENT)]
        expect(cards[0]).to(equal(cards[1]))

    with it("should write the last edit on both cards"):
        expect(["colour: str" in self.project.text(file) for file in (_POST, _SENT)]).to(equal([True, True]))

    with it("should name no card left as it was"):
        expect([*self.told.values(), self.one_card]).to(equal([[]] * len(_EDITS_OF_PARCEL) + [{}]))


# Card 001bfc807fd2: ooad-class.remove_member named Graph by graph-model.md, its second card in harness/graph, and was
# refused with the classes of graph-model.md the graph holds, Graph not among them, so the class looked unreadable: the
# graph held one card of a class, and now holds both (the person, 2026-12-16).
with description("a class carded in two model documents, named by its second card"):
    with before.all:
        project = _ToolsProject(("markdown", "python"), files=_TWO_CARDS)
        project.call("ooad-class.remove_member", file=_SENT, read_path="tools/post/parcel", member="tools/post/parcel/weight")
        self.texts = {file: project.text(file) for file in _TWO_CARDS}

    with after.all:
        _projects_closed()

    with it("should take the member off the card it was named by"):
        expect(self.texts[_SENT]).to(equal("# sent\n\n## Parcel\n\n------\n----\n+ send(): None\n"))

    with it("should take the member off the other card"):
        expect(self.texts[_POST]).to(equal("# post\n\n## Parcel\n\n------\n----\n+ send(): None\n"))

    with it("should take the member out of the code"):
        expect(self.texts["tools/post/parcel.py"]).not_to(contain("weight"))


# Card c9d2d5c287b6: ooad-class.remove_member named Graph by graph-model.md to take off load_working_copy, a member only
# that second card declares, neither the code nor the first card: the server ran code from before d9378476d and refused
# it with PersistentNodeNotFound.
_SECOND_CARD_ONLY = {**_TWO_CARDS, _SENT: f"# sent\n\n{_PARCEL_CARD}+ load(folder: str): None\n"}


with description("a member only the second card of its class declares, removed by naming that card"):
    with before.all:
        project = _ToolsProject(("markdown", "python"), files=_SECOND_CARD_ONLY)
        project.call("ooad-class.remove_member", file=_SENT, read_path="tools/post/parcel", member="tools/post/parcel/load")
        project.settled()
        self.texts = {file: project.text(file) for file in _SECOND_CARD_ONLY}

    with after.all:
        _projects_closed()

    with it("should take the member off the card it was named by"):
        expect(self.texts[_SENT]).to(equal(_TWO_CARDS[_SENT]))

    with it("should leave the first card and the code as they were"):
        expect([self.texts[_POST], self.texts["tools/post/parcel.py"]]).to(equal([_TWO_CARDS[_POST], _TWO_CARDS["tools/post/parcel.py"]]))


# Card e477126c485d: a member of a class carded in two model documents that only the cards declare, as Graph's
# load_working_copy is on graph-model.md, is read from the first card, so its own file is markdown, and its place on the
# second card was kept under the plain format's name, which its own file's format already took: the graph dropped that
# place, so the member was found by no tool, file view or drawing that names that card.
_CARD_MEMBER = {**_TWO_CARDS, "tools/post/parcel.py": "class Sent:\n    pass\n\n\nclass Parcel:\n    weight: int\n"}


with description("a member only the two cards of its class declare"):
    with before.all:
        project = _ToolsProject(files=_CARD_MEMBER)
        session = ToolCall({}, project.root).session
        session.session_graph.current_of("clean_engineering", [project.root / file for file in _CARD_MEMBER])
        graph = session.session_graph.graph
        in_graph = next(each for each in graph.practices.opened.values() if each.key == "clean_engineering").reading.in_graph
        self.member = next(each for each in in_graph.nodes("Operation") if each.path == "tools/post/parcel/send")

    with after.all:
        _projects_closed()

    with it("should be held at its line on the card it was read from"):
        expect(self.member.place_in(_POST).line).to(equal(8))

    with it("should be held at its line on its second card"):
        expect(self.member.place_in(_SENT).line).to(equal(8))


# Card 1773026f777c: ooad-class.rename_member and edit_member of such a member, named by its card with code active, were
# refused with "MemberNotOnClass: Parcel holds no property or operation at tools/post/parcel/send": the code has no line
# of it to write, so it is left as it is, and every card that declares the member is written.
_CARD_MEMBER_EDITS = {
    "rename_member": ({"name": "post"}, "+ post(): None"),
    "edit_member": ({"declaration": "send(to: str): None"}, "+ send(to: str): None"),
}


with description("a member only the two cards of its class declare, edited with its code active"):
    with before.all:
        self.written = {}
        for tool, (arguments, _) in _CARD_MEMBER_EDITS.items():
            project = _ToolsProject(("markdown", "python"), files=_CARD_MEMBER)
            project.call(f"ooad-class.{tool}", file=_POST, read_path="tools/post/parcel", member="tools/post/parcel/send", **arguments)
            project.settled()
            self.written[tool] = {file: project.text(file) for file in _CARD_MEMBER}

    with after.all:
        _projects_closed()

    with it("should write the member as edited on every card that declares it"):
        wanted = {tool: [_CARD_MEMBER[card].replace("+ send(): None", line) for card in (_POST, _SENT)] for tool, (_, line) in _CARD_MEMBER_EDITS.items()}
        expect({tool: [texts[card] for card in (_POST, _SENT)] for tool, texts in self.written.items()}).to(equal(wanted))

    with it("should leave the code as it was"):
        expect({tool: texts["tools/post/parcel.py"] for tool, texts in self.written.items()}).to(equal(dict.fromkeys(_CARD_MEMBER_EDITS, _CARD_MEMBER["tools/post/parcel.py"])))


# Card e8ba6f4fecb3: a class renamed left every other card that named it typed by, and extending, a class that was gone.
_LINES_CODE = "class OrderLine:\n    price: int\n\n\nclass Order:\n    lines: list[OrderLine]\n\n    def add(self, line: OrderLine) -> OrderLine:\n        return line\n"
_NAMING_CARDS = {
    "tools/order/order.py": _LINES_CODE,
    "tools/order/.context/order-model.md": "# order\n\n## OrderLine\n\n------\n+ price: int\n\n## Order\n\nHolds each OrderLine.\n\n------\n+ lines: list[OrderLine]\n----\n+ add(line: OrderLine): OrderLine\n\t// an OrderLine it has\n",
    "tools/desk/desk.py": "from tools.order.order import OrderLine\n\n\nclass Desk:\n    last: OrderLine\n\n\nclass Wide(OrderLine):\n    pass\n",
    "tools/desk/.context/desk-model.md": "# desk\n\n## Desk\n\n------\n+ last: OrderLine\n\n## Wide : OrderLine\n",
    "tools/till/till.py": "class OrderLine:\n    pass\n\n\nclass Till:\n    shown: OrderLine\n",
    "tools/till/.context/till-model.md": "# till\n\n## Till\n\n------\n+ shown: OrderLine\n",
    "tools/plan/.context/plan-model.md": "# plan\n\n## Plan\n\n------\n+ next: OrderLine\n",
}


def _with_class_renamed(files: dict[str, str]) -> dict[str, str]:
    """files with OrderLine called Line, but in what is written of the cards in words, in till, whose OrderLine is its
    own, and in plan, whose code does not say."""
    renamed = {file: re.sub(r"(?<!each )(?<!an )OrderLine", "Line", text) for file, text in files.items()}
    return {**renamed, **{file: text for file, text in files.items() if "/till/" in file or "/plan/" in file}}


with description("a class renamed that other classes' cards name"):
    with before.all:
        self.renamed, self.left = {}, {}
        for file in ("tools/order/order.py", "tools/order/.context/order-model.md"):
            project = _ToolsProject(("markdown", "python"), files=_NAMING_CARDS)
            answered = project.chat_call("ooad-class.rename", file=file, read_path="tools/order/order-line", name="Line")
            project.settled()
            self.renamed[file] = {each: project.text(each) for each in _NAMING_CARDS}
            self.left[file] = answered["cards_left_alone"]
        self.batched = _ToolsProject(("markdown", "python"), files=_NAMING_CARDS)
        spare = {"file": "tools/desk/.context/desk-model.md", "read_path": "tools/desk/desk", "declaration": "spare: OrderLine"}
        line = {"file": "tools/order/.context/order-model.md", "read_path": "tools/order/order-line", "name": "Line"}
        self.batched.chat_call("graph.batch", edits=[{"tool": "ooad-class.new_member", "arguments": spare}, {"tool": "ooad-class.rename", "arguments": line}])
        self.batched.settled()

    with after.all:
        _projects_closed()

    with it("should be renamed on each card the graph links to it, its own words and another class of the name left"):
        expect(self.renamed).to(equal(dict.fromkeys(self.renamed, _with_class_renamed(_NAMING_CARDS))))

    with it("should name the line of the card the graph links to no class"):
        expect(self.left).to(equal(dict.fromkeys(self.left, ["tools/plan/.context/plan-model.md line 6: + next: OrderLine"])))

    with it("should be renamed on a line that an edit before it in the same batch wrote"):
        expect(self.batched.text("tools/desk/.context/desk-model.md")).to(contain("+ last: Line\n+ spare: Line\n"))


_LEDGER = "tools/shop/ledger.py"
_SHOP_MODEL = "tools/shop/.context/shop-model.md"
_EXTENDED = {
    _LEDGER: "class Ledger:\n    def record(self, what: str) -> None:\n        pass\n\n\nclass Near(Ledger):\n    def record(self, what: str) -> None:\n        pass\n",
    "tools/shop/late.py": "from tools.shop.ledger import Ledger\n\n\nclass Late(Ledger):\n    def record(self, what: str) -> None:\n        super().record(what)\n",
    "tools/shop/desk.py": "from tools.shop.late import Late\n\n\ndef used(late: Late) -> None:\n    late.record('x')\n",
    _SHOP_MODEL: "# shop\n\n## Ledger\n\n------\n----\n+ record(what: str): None\n\n## Late : Ledger\n\n------\n----\n+ record(what: str): None\n",
}


with description("a class renamed, then an operation of it that other classes override"):
    with before.all:
        self.written = {}
        for file in (_LEDGER, _SHOP_MODEL):
            project = _ToolsProject(("markdown", "python"), files=_EXTENDED)
            project.chat_call("ooad-class.rename", file=file, read_path="tools/shop/ledger", name="Book")
            project.chat_call("ooad-class.rename_member", file=file, read_path="tools/shop/book", member="tools/shop/book/record", name="keep")
            project.settled()
            self.written[file] = {each: project.text(each) for each in _EXTENDED}

    with after.all:
        _projects_closed()

    with it("should rename each override with it, in the class's own file and in others, on its card and where it is called"):
        wanted = {file: re.sub(r"\bLedger\b", "Book", text).replace("record", "keep") for file, text in _EXTENDED.items()}
        expect(self.written).to(equal(dict.fromkeys(self.written, wanted)))


_RUN_CODE = "class Job:\n    def run(self) -> None:\n        pass\n"
_RUN_CARD = "# work\n\n## Job\n\n----\n+ run(): None\n"
_THING_MODEL = "tools/thing/.context/thing-model.md"
# A card no code or import says which Job it means: with one Job in the project, and with a second in another module; with
# its members under no section too; and with the text "Job", which is no class, given by default.
_UNDECIDED = {
    "tools/work/job.py": _RUN_CODE,
    "tools/work/.context/work-model.md": _RUN_CARD,
    "tools/thing/thing.py": "class Thing:\n    pass\n",
    _THING_MODEL: '# thing\n\n## Thing\n\n- Job is a word here.\n\n------\n+ job: Job\n+ named: str = "Job"\n----\n+ made(name: str = "Job", to: \'Job\' = None): None\n\n## Loose\n\n+ job: Job\n',
}


with description("a class renamed that a card names where nothing says which class it means"):
    with before.all:
        self.told, self.cards = {}, {}
        for says, formats, files in (("one", ("markdown", "python"), {}), ("two", ("markdown", "python"), {"tools/other/job.py": _RUN_CODE}), ("markdown off", ("python",), {})):
            project = _ToolsProject(formats, files={**_UNDECIDED, **files})
            self.told[says] = project.chat_call("ooad-class.rename", file="tools/work/job.py", read_path="tools/work/job", name="Task")["cards_left_alone"]
            project.settled()
            self.cards[says] = project.text(_THING_MODEL)

    with after.all:
        _projects_closed()

    with it("should name each line that names a class, and no line that gives its name as a text"):
        lines = [(8, "+ job: Job"), (11, "+ made(name: str = \"Job\", to: 'Job' = None): None"), (15, "+ job: Job")]
        expect(self.told).to(equal(dict.fromkeys(self.told, [f"{_THING_MODEL} line {at}: {line}" for at, line in lines])))

    with it("should leave the card as it was"):
        expect(self.cards).to(equal(dict.fromkeys(self.cards, _UNDECIDED[_THING_MODEL])))


with description("an operation a card lists with no line of dashes above it, renamed by that card"):
    with before.all:
        project = _ToolsProject(("markdown", "python"), files=_UNDECIDED)
        try:
            project.call("ooad-class.rename_member", file="tools/work/.context/work-model.md", read_path="tools/work/job", member="tools/work/job/run", name="go")
            self.refused = ""
        except CardListsNoMembers as refused:
            self.refused = str(refused)

    with after.all:
        _projects_closed()

    with it("should refuse, naming the line and what the card lacks"):
        expect(self.refused).to(contain("+ run(): None has no `------` above it"))


# Card f508b2f9cc7d: module.rename and module.set_dependencies with file="harness/process", the folder the graph read
# the module from, took the folder for the file its lines are in: the rename was refused, and the dependencies asked
# for the adapter of format ''.
_MODULE_CARD = "tools/.context/module-context.md"


with description("a module its tools name by its folder"):
    with context("that is renamed"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"))
            self.project.call("module.rename", file="tools", read_path="tools", name="kit")

        with after.all:
            _projects_closed()

        with it("should write the new name on its card, in its folder of that name"):
            expect(self.project.text(_MODULE_CARD.replace("tools", "kit"))).to(equal("# kit\n"))

    with context("that is given the modules it depends on"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"))
            self.project.call("module.set_dependencies", file="tools", read_path="tools", dependencies=["harness/git"])

        with after.all:
            _projects_closed()

        with it("should write them on its card"):
            expect(self.project.text(_MODULE_CARD)).to(contain("harness/git"))

    with context("that is given the terms of its seam, with a drawing of the project's modules"):
        with before.all:
            shelf = "shelf/.context/module-context.md"
            self.project = _ToolsProject(("markdown", "python", "drawio"), files={
                _MODULE_CARD: "# tools\n\n- **Purpose:** Queue prompts.\n- **Seam (terms):** Queue, Parcel\n",
                shelf: "# shelf\n\n- **Purpose:** Hold books.\n- **Seam (terms):** Bookend\n",
            })
            self.project.modules_drawn([_MODULE_CARD, shelf])
            self.project.call("module.edit_field", file="tools", read_path="tools", field="seam_terms", text='["Queue", "Robot"]')
            self.project.call("graph.synch")

        with after.all:
            _projects_closed()

        with it("should write them on its card"):
            expect(self.project.text(_MODULE_CARD)).to(contain("- **Seam (terms):** Queue, Robot\n"))

        with it("should draw them on the drawing, with the other modules as they were"):
            drawn = self.project.text(_MODULES_DRAWING)
            expect([term in drawn for term in ("Robot", "Parcel", "Bookend")]).to(equal([True, False, True]))


# Card 88e7d1e8f98d: on harness/graph/change_log.py, a class no card declares, ooad-class.remove_member of EditTurn's
# release, an operation with a written body that __exit__ calls, was refused with "OwnLinesNotWritten: python cannot
# write the remove_member of PythonClass EditTurn on its own lines"; ooad-class.set_bases to WaitedLock wrote no import
# of it, so the module did not load; and set_bases back to [] answered the read_path "edit-turn" for
# "harness/graph/edit-turn".
_TURN = "tools/prompt_queue/edit_turn.py"
_TURN_PATH = "tools/prompt-queue/edit-turn"
_TURN_TEXT = '''"""The turn the edits of one change log take."""

from __future__ import annotations

import threading


class EditTurn:
    """A lock one thread holds at a time, as many times as it takes it, that knows which thread holds it."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        # The thread holding the turn and how many times it took it; none and 0 while no thread holds it.
        self._holder: int | None = None
        self._depth = 0

    def acquire(self, blocking: bool = True, timeout: float = -1) -> bool:
        """Take the turn; whether it was taken."""
        taken = self._lock.acquire(blocking, timeout)
        if taken:
            self._holder = threading.get_ident()
            self._depth += 1
        return taken

    def release(self) -> None:
        """Let go of the turn this thread took once."""
        if not self.is_held_here:
            self._lock.release()
            return
        self._depth -= 1
        if self._depth == 0:
            self._holder = None
        self._lock.release()

    def __enter__(self) -> EditTurn:
        self.acquire()
        return self

    def __exit__(self, *_exc: object) -> None:
        self.release()

    @property
    def is_held_here(self) -> bool:
        """Whether this thread holds the turn now."""
        return self._holder == threading.get_ident()
'''
_WAITED_LOCK = {"tools/prompt_queue/waited_lock.py": "class WaitedLock:\n    def take(self) -> None:\n        return None\n"}
_RELEASE_TEXT = _TURN_TEXT[_TURN_TEXT.index("    def release("):_TURN_TEXT.index("    def __enter__(")]


with description("the members and bases of a class only its code declares, edited through that code"):
    with after.all:
        _projects_closed()

    with context("that has an operation with a written body taken off, which another operation calls"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"), files={_TURN: _TURN_TEXT})
            self.project.call("ooad-class.remove_member", file=_TURN, read_path=_TURN_PATH, member=f"{_TURN_PATH}/release")

        with it("should take the operation and its body out of the code, every other line as it was"):
            expect(self.project.text(_TURN)).to(equal(_TURN_TEXT.replace(_RELEASE_TEXT, "")))

    with context("that is given a base another file of the project declares"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"), files={_TURN: _TURN_TEXT, **_WAITED_LOCK})
            self.project.read(next(iter(_WAITED_LOCK)))
            self.project.call("ooad-class.set_bases", file=_TURN, read_path=_TURN_PATH, bases=["WaitedLock"])

        with it("should import the base in the code that declares the class"):
            expect(self.project.text(_TURN)).to(contain("import threading\n\nfrom tools.prompt_queue.waited_lock import WaitedLock\n\n\nclass EditTurn(WaitedLock):\n"))

    with context("that has its bases set back to none, its code changed by hand since the graph read it"):
        with before.all:
            self.project = _ToolsProject(("markdown", "python"), files={_TURN: _TURN_TEXT.replace("class EditTurn:", "class EditTurn(object):")})
            self.project.changed_by_hand(_TURN, "import threading\n", "import os\nimport threading\n")
            self.answered = self.project.chat_call("ooad-class.set_bases", file=_TURN, read_path=_TURN_PATH, bases=[])

        with it("should answer the class at the whole path the graph holds it at"):
            expect(self.answered["read_path"]).to(equal(_TURN_PATH))
