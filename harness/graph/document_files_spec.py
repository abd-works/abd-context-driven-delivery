"""The File node the graph holds for any file a view opens (*DocumentFiles*): the File node of the practice that reads it,
else one the graph reads itself, which no practice holds. Each keeps its heading sections with their anchors, and links
to what each link it writes reaches, so the Files app folds headings and opens links in place from the graph alone."""

import os
import shutil
from pathlib import Path
from unittest.mock import patch

from expects import be_empty, be_none, equal, expect
from mamba import after, before, context, description, it

from harness.graph.document_files import DocumentFiles
from harness.graph.documents_read import DocumentsRead
from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP = "board/.context/story-map.md"
_READING = "notes/reading.md"
_PLAIN = "notes/plain.md"
_TEST = "board/remove_story.test.py"
_TICKET = "board/ticket.py"
# Seed: the board's map, which Stories reads, links to the ticket's code, which no practice holds a File node for, and
# to a heading a note no practice reads does not have.
_MAP_TEXT = (
    "# Story Map — Board\n\nTickets live in [the ticket](../ticket.py).\n\n# (E) Move Work On Board\n\n## (E) Display Board\n\n"
    "### (S) Person --> Open Board\n\nIts notes are under [a heading](../../notes/plain.md#no-such-heading).\n"
)
# Seed: a note no practice reads, linking to another note, to the map's epic, to a heading the map lacks and to a file not there.
_READING_TEXT = (
    "# Reading\n\n"
    "See the [plain note](plain.md).\n"
    "Work moves on the [board epic](../board/.context/story-map.md#e-move-work-on-board).\n"
    "Nothing is under [no heading](../board/.context/story-map.md#e-no-such-epic).\n"
    "Nothing is in [the gone file](gone.md).\n\n"
    "## Later\n\nMore.\n"
)
_PLAIN_TEXT = "# Plain\n\nA note.\n"
# Seed: a story test in code whose Given links a term of the map, whose When reads as a link, and whose header names the map.
_TEST_TEXT = (
    "with story(\"Open Board\"):\n"
    "    with given(\"a [board](.context/story-map.md#e-move-work-on-board) with a ticket\"):\n"
    "        handlers[name](event)\n"
    "# Map: .context/story-map.md\n"
)
_TICKET_TEXT = "class Ticket:\n    pass\n"


def _write(root: Path, name: str, text: str) -> None:
    (root / name).parent.mkdir(parents=True, exist_ok=True)
    (root / name).write_text(text, encoding="utf-8")


def _links(graph: Graph, root: Path, name: str) -> list:
    """Each link the File node of name holds: the file and first line of the node it reaches, the lines it is named on,
    and the target each line writes."""
    node = graph.documents.file_node(root / name)
    return sorted((Path(edge.child.source.root, edge.child.source.file).resolve().relative_to(root.resolve()).as_posix(), edge.child.source.start_line, edge.named_on, edge.facts.get("link_targets", [])) for edge in graph.documents.links(node))


# Card 300fb6bcbc31: the first click on a story took 3 to 11 s on this repository, its source following each of the 750
# links of the story map for nothing it shows, and each link asking of every file reached before whether it was written.
with description("a map that links to many files no practice reads"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        notes = [f"notes/note-{number}.md" for number in range(6)]
        links = "\n".join(f"- [note](../../{note})" for note in notes)
        for name, text in ((_MAP, f"{_MAP_TEXT}\n{links}\n"), (_PLAIN, _PLAIN_TEXT), (_TICKET, _TICKET_TEXT), *((note, _PLAIN_TEXT) for note in notes)):
            _write(self.root, name, text)
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP])
        story = next(node for node in self.graph.practices.named("stories").reading.in_graph.nodes("Story"))
        with patch.object(DocumentFiles, "_read_file", autospec=True, side_effect=DocumentFiles._read_file) as read:
            self.folds = [fold.anchor for fold in self.graph.source(story.node_id).heading_folds]
            self.read_to_show = [call.args[1] for call in read.call_args_list]
        with patch.object(DocumentsRead, "is_written_since", autospec=True, side_effect=DocumentsRead.is_written_since) as checked:
            self.linked = len(self.graph.documents.links(self.graph.documents.file_node(self.root / _MAP)))
            self.times_checked = checked.call_count

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should show a story's source, folded at its heading, having read none of those files"):
        expect(self.folds).to(equal(["s-person----open-board"]))
        expect(self.read_to_show).to(be_empty)

    with it("should link to each of them, having asked of none whether it was written since"):
        expect((self.linked, self.times_checked)).to(equal((7, 0)))


with description("the File node the graph holds for a file a view opens"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made())
        for name, text in ((_MAP, _MAP_TEXT), (_READING, _READING_TEXT), (_PLAIN, _PLAIN_TEXT), (_TEST, _TEST_TEXT), (_TICKET, _TICKET_TEXT)):
            _write(self.root, name, text)
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories"], [_MAP])

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("a markdown file no practice reads"):
        with it("should be a File node no practice holds"):
            node = self.graph.documents.file_node(self.root / _READING)
            expect((node.type, node.practice_key)).to(equal(("File", "")))

        with it("should keep each heading's section with the anchor a link names it by"):
            node = self.graph.documents.file_node(self.root / _READING)
            expect([tuple(section) for section in self.graph.documents.sections(node)]).to(equal([("reading", 1, 10), ("later", 8, 10)]))

        with it("should link to the note and the heading node each link reaches, keeping the target each line writes"):
            expect(_links(self.graph, self.root, _READING)).to(equal([(_MAP, 5, [4], ["4 ../board/.context/story-map.md#e-move-work-on-board"]), (_PLAIN, 1, [3], ["3 plain.md"])]))

        with it("should keep each link whose heading or file is not there, saying what is missing"):
            node = self.graph.documents.file_node(self.root / _READING)
            expect([(missing["line"], missing["missing"]) for missing in node.get_fact("missing_links")]).to(
                equal([(5, f"{_MAP} has no heading #e-no-such-epic"), (6, "notes/gone.md is not there")])
            )

    with context("a code file whose step and header link to a markdown file"):
        with it("should link the step's term and the header line to what they name"):
            expect(_links(self.graph, self.root, _TEST)).to(equal([(_MAP, 1, [4], ["4 .context/story-map.md"]), (_MAP, 5, [2], ["2 .context/story-map.md#e-move-work-on-board"])]))

        with it("should keep no missing link for code that reads as a link"):
            node = self.graph.documents.file_node(self.root / _TEST)
            expect(node.get_fact("missing_links")).to(be_none)

    with context("a markdown file a practice reads"):
        with it("should be that practice's File node"):
            expect(self.graph.documents.file_node(self.root / _MAP).practice_key).to(equal("stories"))

        with it("should link to a file no practice holds a File node for, as a whole"):
            expect(_links(self.graph, self.root, _MAP)).to(equal([(_TICKET, 1, [3], ["3 ../ticket.py"])]))

        # Card 4c5738cf56a8: the build reaches no file no practice holds, and the link beyond it kept no missing link.
        with it("should keep a link to a heading a file no practice holds does not have, saying what is missing"):
            node = self.graph.documents.file_node(self.root / _MAP)
            expect([(missing["line"], missing["missing"]) for missing in node.get_fact("missing_links")]).to(equal([(11, f"{_PLAIN} has no heading #no-such-heading")]))

    with context("that was written since the graph read it"):
        with it("should read it again"):
            _write(self.root, _PLAIN, "# Plain\n\nA note.\n\n## Again\n\nMore.\n")
            stat = (self.root / _PLAIN).stat()
            os.utime(self.root / _PLAIN, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
            node = self.graph.documents.file_node(self.root / _PLAIN)
            expect([section.anchor for section in self.graph.documents.sections(node)]).to(equal(["plain", "again"]))

    with context("that is not there"):
        with it("should hold no File node"):
            expect(self.graph.documents.file_node(self.root / "notes/gone.md")).to(be_none)

    with context("that another call reads while the file is asked for"):
        with it("should answer the File node when another file is read in while the graph checks what it holds"):
            documents = self.graph.documents
            checked = documents._read.is_written_since

            def read_in_meanwhile(path_text, read):
                documents._read.is_written_since = checked
                documents.target(self.root / _TICKET)
                return checked(path_text, read)

            documents.file_node(self.root / _PLAIN)
            documents._read.is_written_since = read_in_meanwhile
            try:
                node = documents.file_node(self.root / _READING)
            finally:
                documents._read.is_written_since = checked
            expect(node.source.file).to(equal(_READING))
