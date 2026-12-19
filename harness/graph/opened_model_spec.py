"""A practice's model opened from one file in a session, and the save of an edit on the own lines of the nodes it
changes: written in the text the graph keeps of each file, taken by the graph on its nodes, or put back and refused."""

import ast
import shutil
import threading
from pathlib import Path
from types import SimpleNamespace

from expects import be_a, be_empty, contain, equal, expect
from mamba import after, before, context, description, it

import harness.graph.opened_model as opened_model_module
from harness.graph.file_texts import FileChangedOutside, FileTexts
from harness.graph.location import Location
from harness.graph.opened_model import FileOfNoFidelity, LinesEdit, OpenedModel
from harness.graph.refused_writes_spec_support import NoFilesWait
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FILE = "notes.md"
# The notes file as it was before any edit.
_AS_IT_WAS = "# First\n\nsome words\n# Second\n"


class NotesEditRefused(Exception):
    """The refusal the notes practice gives an edit its nodes' lines cannot write."""


class GraphTakeFailed(Exception):
    """A failure the graph meets as it takes an edit, as a link of another practice it cannot make again fails."""


class TakenNotes:
    """What the graph is asked to take of an edit of the notes: the file it was opened on, and each change it took."""

    def __init__(self, nodes: object, file: str) -> None:
        self.file = file
        self.taken: list[str] = []

    def renamed(self, name: str) -> bool:
        self.taken.append(name)
        if name == "breaks the graph":
            raise GraphTakeFailed(name)
        return name != "untakeable"


class OpenedNotes(OpenedModel):
    """A practice of plain notes, its model opened from one markdown file, shown again from the graph as a new name."""

    moved_in_graph = TakenNotes

    def edited(self, model: object) -> None:
        self._model = model

    def save(self, edit: LinesEdit) -> object:
        return self._save_on_own_lines(edit)

    def nodes_read_here(self, part: object) -> list:
        return self._nodes_read_here(part)

    def _shown_as_held(self) -> object:
        self._model = "notes shown again"
        return self._model

    def _refused_off_own_lines(self, why: str = ""):
        raise NotesEditRefused(f"{self.file} cannot write this edit on its own lines: {why}")


class FakeSessionGraph:
    """The session's graph as a save reaches it: the files it reads again, and the change it takes in place."""

    def __init__(self) -> None:
        self.read_again_files: list[Path] = []
        self.changed_files: list[Path] = []

    def read_again(self, paths: list[Path]) -> None:
        self.read_again_files.extend(paths)

    def changed_in_place(self, paths: list[Path], change) -> bool:
        self.changed_files.extend(paths)
        return change()


def _node(name: str, file: str, line: int) -> SimpleNamespace:
    return SimpleNamespace(name=name, path=name, source=Location(file, line, line))


def _renamed_line(texts: FileTexts, path: Path, line: int, name: str) -> bool:
    """Write name over the heading at line of path, as a node's own lines write a rename; refused for 'unwritable'."""
    if name == "unwritable":
        return False
    lines = texts.of(path)
    texts.write(path, [*lines[:line - 1], f"# {name}\n", *lines[line:]])
    return True


with description("a model opened from one file in a session"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made()).resolve()
        self.path = self.root / _FILE
        self.path.write_text("# First\n\nsome words\n# Second\n", encoding="utf-8")
        (self.root / "other.md").write_text("# First\n", encoding="utf-8")
        self.texts = FileTexts()
        self.changed_by_hand = False
        self.session_graph = FakeSessionGraph()
        self.first, self.elsewhere = _node("first", _FILE, 1), _node("first", "other.md", 1)
        in_graph = SimpleNamespace(source_root=str(self.root), nodes_at_path=lambda path: [self.first, self.elsewhere] if path == "first" else [])
        manifest = SimpleNamespace(file_key=SimpleNamespace(changed_since_read=lambda path: self.changed_by_hand))
        graph = SimpleNamespace(file_texts=self.texts, changes=SimpleNamespace(taking_turns=threading.RLock()), manifest=manifest, answers_put_off=False, files_waiting=NoFilesWait())
        self.graph = graph
        session = SimpleNamespace(graph=graph, session_graph=self.session_graph, paths=SimpleNamespace(named_by_tools=lambda path: Path(path).name))
        practice = SimpleNamespace(key="notes", reading=SimpleNamespace(in_graph=in_graph), formats=SimpleNamespace(reading=lambda path: "markdown"))
        self.opened = OpenedNotes(self.path, session, practice)
        self.opened.edited("notes edited")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    def refusal_of(self, save) -> Exception | None:
        """The refusal save meets; none when it saves."""
        try:
            save()
        except (NotesEditRefused, FileChangedOutside) as refused:
            return refused
        return None

    def _rename(self, name: str) -> LinesEdit:
        """An edit renaming the first note to name, written on its heading's own line and taken by the graph."""
        return LinesEdit(SimpleNamespace(read_path="first"), [self.first], lambda lines, node: _renamed_line(self.texts, self.path, 1, name), lambda in_graph: in_graph.renamed(name))

    with it("should be made of the framework alone, with no practice's code"):
        tree = ast.parse(Path(opened_model_module.__file__).read_text(encoding="utf-8"))
        imported = [node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)] + [alias.name for node in ast.walk(tree) if isinstance(node, ast.Import) for alias in node.names]
        expect([module for module in imported if module.split(".")[0] in ("cdd_guidance", "space", "tools")]).to(be_empty)

    with it("should hold the nodes read from its own file, not those of the same path read from another"):
        expect(self.opened.nodes_read_here(SimpleNamespace(read_path="first"))).to(equal([self.first]))

    with context("with an edit every node's lines write and the graph takes"):
        with before.each:
            self.answer = self.opened.save(self._rename("Renamed"))

        with it("should write the edit on the node's own line, every other line as it was"):
            expect(self.path.read_text(encoding="utf-8")).to(equal("# Renamed\n\nsome words\n# Second\n"))

        with it("should have the graph take the change on its nodes for the file it wrote"):
            expect(self.session_graph.changed_files).to(equal([self.path]))

        with it("should read no file again"):
            expect(self.session_graph.read_again_files).to(be_empty)

        with it("should answer the model as the graph now holds it"):
            expect(self.answer).to(equal("notes shown again"))

    with context("with an edit of a batch whose answer is put off"):
        with before.each:
            self.graph.answers_put_off = True
            self.answer = self.opened.save(self._rename("Renamed"))

        with it("should answer the model edited without showing it again"):
            expect(self.answer).to(equal("notes edited"))

    with context("with an edit a node's lines cannot write"):
        with before.each:
            self.refused = self.refusal_of(lambda: self.opened.save(self._rename("unwritable")))

        with it("should refuse it as the practice refuses an edit off its own lines"):
            expect(self.refused).to(be_a(NotesEditRefused))

        with it("should say a node's own lines did not take it (card e5986fc226b9)"):
            expect(str(self.refused)).to(contain("a node's own lines did not take the edit"))

        with it("should leave the file as it was"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_AS_IT_WAS))

        with it("should have the graph read the file again"):
            expect(self.session_graph.read_again_files).to(contain(self.path))

    with context("with an edit the graph cannot take"):
        with before.each:
            self.refused = self.refusal_of(lambda: self.opened.save(self._rename("untakeable")))

        with it("should refuse it as the practice refuses an edit off its own lines"):
            expect(self.refused).to(be_a(NotesEditRefused))

        with it("should say the knowledge graph could not take the change on its nodes (card e5986fc226b9)"):
            expect(str(self.refused)).to(contain("the knowledge graph could not take the change on its nodes"))

        with it("should put the lines it wrote back as they were"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_AS_IT_WAS))

    # Card ed516792316e (issue #181): the graph failed as it took a step's new And (a UX link it could not make again),
    # after the scenarios file was written, so the file held the And though no format passed it, and every replay of
    # the change log as the server started wrote it again.
    with context("with an edit the graph fails on as it takes it, after its lines are written"):
        with before.each:
            self.failed = None
            try:
                self.opened.save(self._rename("breaks the graph"))
            except GraphTakeFailed as failed:
                self.failed = failed

        with it("should pass the failure on"):
            expect(self.failed).to(be_a(GraphTakeFailed))

        with it("should put the lines it wrote back as they were"):
            expect(self.path.read_text(encoding="utf-8")).to(equal(_AS_IT_WAS))

        with it("should have the graph read the file again"):
            expect(self.session_graph.read_again_files).to(contain(self.path))

    with context("with its file changed by hand since the graph read it"):
        with before.each:
            self.changed_by_hand = True
            self.path.write_text("# First by hand\n", encoding="utf-8")

            self.refused = self.refusal_of(lambda: self.opened.save(self._rename("Renamed")))

        with it("should refuse the edit as a hand edit"):
            expect(self.refused).to(be_a(FileChangedOutside))

        with it("should write nothing over the hand edit"):
            expect(self.path.read_text(encoding="utf-8")).to(equal("# First by hand\n"))


with description("a model opened from a file no fidelity of its practice declares"):
    with before.each:
        session = SimpleNamespace(paths=SimpleNamespace(named_by_tools=lambda path: ".sessions/shop/robot-brief.md"))
        practice = SimpleNamespace(key="notes", fidelities=[])
        self.opened = OpenedNotes(Path("robot-brief.md"), session, practice)

    with it("should refuse its fidelity by name, naming the file and the practice"):
        try:
            self.opened.fidelity
            refused = None
        except FileOfNoFidelity as met:
            refused = str(met)
        expect(refused).to(equal("FileOfNoFidelity: .sessions/shop/robot-brief.md is a file of no fidelity of the notes practice, so it holds no model of it to open"))
