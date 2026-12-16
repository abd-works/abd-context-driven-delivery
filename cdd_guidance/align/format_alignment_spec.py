"""Specs for the rules one object of a format alignment decides: what one graph reading lacks from another, how a gap
says it, which gaps a render closes, and which edge a callout shows. The diagnosis and the alignment on a real project
are in format_alignment_heavy_spec.py."""
import shutil
import sys
import tempfile
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from types import SimpleNamespace

from expects import be_false, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.edge import Edge
from harness.graph.saved_graph import SavedNode, SavedPractice
from cdd_guidance.align.callout_alignment import PlacedNode
from cdd_guidance.align.format_alignment import FORMAT_LACKS, FORMATS_CONFLICT, MISSING_FILE, AlignedFile, AlignmentDiagnosis, AlignmentFailure, AlignmentGap, GraphDifference, GraphReading, LeadingNote, RendersDone, _FidelityAlignment
from space.session.practices.guidance_selection import GuidanceSelection

STORY_MAP = ".context/story-map.md"
DRAWING = ".context/story-map.drawio"


def _node(node_id: str, type: str, name: str, line: int = 1, end_line: int = 1) -> SavedNode:
    return SavedNode({"node_id": node_id, "name": name, "type": type, "practice": "stories", "file": STORY_MAP, "line": line, "end_line": end_line, "stage": "", "facts": {}})


def _reading(stories: list[str], ids: str = "") -> GraphReading:
    """The reading of a story map holding the sub-epic Review Cart and stories, its node ids led by ids, as each format
    gives its nodes ids of its own."""
    nodes = [_node(f"{ids}review-cart", "SubEpic", "Review Cart")] + [_node(f"{ids}{name}", "Story", name) for name in stories]
    edges = [Edge.from_record({"parent": f"{ids}review-cart", "child": f"{ids}{name}", "kind": "decomposedInto", "order": 1, "display": "direct"}) for name in stories]
    return GraphReading(SavedPractice.from_fields("stories", "", {}, nodes, edges, []))


with description("the graph's reading of one document") as self:
    with context("compared with the reading of the same document in another format"):
        with it("should lack nothing when both hold the same nodes and edges under other ids"):
            expect(bool(_reading(["Remove Cart Line"], "drawio-").lacking_from(_reading(["Remove Cart Line"])))).to(be_false)

        with context("that holds a story more"):
            with it("should lack the story, named by its type and name"):
                lacks = _reading(["Change Quantity"]).lacking_from(_reading(["Change Quantity", "Remove Cart Line"]))
                expect(lacks.node_names).to(equal(["Story 'Remove Cart Line'"]))

            with it("should lack the edge to the story, named by its two nodes and its kind"):
                lacks = _reading(["Change Quantity"]).lacking_from(_reading(["Change Quantity", "Remove Cart Line"]))
                expect(lacks.edge_names).to(equal(["SubEpic 'Review Cart' decomposedInto Story 'Remove Cart Line'"]))

        with context("that holds a story renamed"):
            with it("should lack the story by its new name"):
                lacks = _reading(["Remove Cart Line"]).lacking_from(_reading(["Take Item Out"], "drawio-"))
                expect(lacks.node_names).to(equal(["Story 'Take Item Out'"]))

    with context("compared with a markdown reading that holds the File node of its document"):
        with it("should lack neither the File node nor the nodes it holds, which describe the file, not the model"):
            markdown = _reading(["Remove Cart Line"])
            practice = SavedPractice.from_fields("stories", "", {}, [_node("file", "File", "story-map.md"), _node("review-cart", "SubEpic", "Review Cart"), _node("Remove Cart Line", "Story", "Remove Cart Line")], [
                Edge.from_record({"parent": "review-cart", "child": "Remove Cart Line", "kind": "decomposedInto", "order": 1, "display": "direct"}),
                Edge.from_record({"parent": "file", "child": "Remove Cart Line", "kind": "holds", "order": 7, "display": "relationship"}),
            ], [])
            expect(bool(_reading(["Remove Cart Line"], "drawio-").lacking_from(GraphReading(practice)))).to(be_false)

    with context("that holds no node"):
        with it("should be empty"):
            expect(GraphReading(SavedPractice("stories")).is_empty).to(be_true)


with description("what one reading holds and another lacks") as self:
    with context("with more nodes than a message names"):
        with it("should name the first five and count the rest"):
            lacks = GraphDifference({("Story", f"Story {number}") for number in range(1, 8)}, set())
            expect(lacks.described).to(equal("Story 'Story 1', Story 'Story 2', Story 'Story 3', Story 'Story 4', Story 'Story 5' and 2 more"))


with description("a gap between a session's formats") as self:
    with context("that names the file to align from"):
        with it("should be closed by a render when its format is a drawing"):
            expect(AlignmentGap(MISSING_FILE, "stories-story-map", DRAWING, "", "drawio", STORY_MAP).is_alignable).to(be_true)

        with it("should be closed by a render when its format is code, which a render saves at the declared paths"):
            expect(AlignmentGap(MISSING_FILE, "ddd-model", "{bounded_context}/{aggregate}/{aggregate}.py", "", "python", ".context/domain-model.md").is_alignable).to(be_true)

        with context("that is held because another format of its document conflicts"):
            with it("should name no file to align from"):
                left = AlignmentGap(FORMAT_LACKS, "stories-story-map", DRAWING, "It lacks a story.", "drawio", STORY_MAP).held_while_formats_conflict()
                expect((left.source, left.is_alignable)).to(equal(("", False)))

            # The lead's answer, 2026-11-22: conflicting formats go to the agent's decide pass, not to the person.
            with it("should say it waits until the agent has decided each item the conflicting formats hold alone"):
                left = AlignmentGap(FORMAT_LACKS, "stories-story-map", DRAWING, "It lacks a story.", "drawio", STORY_MAP).held_while_formats_conflict()
                expect(left.message).to(contain("It lacks a story.", "until each item the conflicting formats of this document hold alone is decided"))

    with context("that names no file to align from"):
        with it("should not be closed by a render"):
            expect(AlignmentGap(FORMAT_LACKS, "stories-story-map", DRAWING, "", "drawio").is_alignable).to(be_false)


with description("a diagnosis of a session's formats") as self:
    with context("with no gap"):
        with it("should be aligned"):
            expect(AlignmentDiagnosis(["stories-story-map"], []).is_aligned).to(be_true)

    with context("with a gap"):
        with it("should not be aligned"):
            expect(AlignmentDiagnosis(["stories-story-map"], [AlignmentGap(MISSING_FILE, "stories-story-map", DRAWING, "")]).is_aligned).to(be_false)


with description("a file an alignment rendered") as self:
    with context("that is a whiteboard"):
        with it("should say it still goes on its board in Claude"):
            expect(AlignedFile(".context/story-map.whiteboard", "claude_artifact", STORY_MAP).follow_up).to(contain("render.publish_board"))

    with context("that is code keeping a member its model no longer holds"):
        with it("should say which member waits to be migrated, and that it is deleted only after"):
            aligned = AlignedFile("src/ordering/ordering.py", "python", STORY_MAP, ["Cart.total"])
            expect(aligned.follow_up).to(contain("Migrate in src/ordering/ordering.py: Cart.total", "then delete it"))

        with it("should hand the member to the agent to decide by reading, whoever added or removed it"):
            aligned = AlignedFile("src/ordering/ordering.py", "python", STORY_MAP, ["Cart.total"])
            expect(aligned.follow_up).to(contain("Decide each by reading it against what the source now holds", "who added or removed it plays no part"))

    with context("that is a drawing"):
        with it("should leave nothing to do"):
            expect(AlignedFile(DRAWING, "drawio", STORY_MAP).follow_up).to(equal(""))


with description("a node of the graph placed in its file") as self:
    with context("that is a story spanning lines 9 to 30"):
        with it("should hold a scenario on lines 12 to 20, so a callout on the story shows the scenario's edges"):
            story = PlacedNode(_node("story", "Story", "Submit Order", 9, 30), STORY_MAP)
            expect(story.holds(PlacedNode(_node("scenario", "Scenario", "Submit a cart", 12, 20), STORY_MAP))).to(be_true)

        with it("should not hold a scenario that starts after it ends"):
            story = PlacedNode(_node("story", "Story", "Submit Order", 9, 30), STORY_MAP)
            expect(story.holds(PlacedNode(_node("scenario", "Scenario", "Pack an order", 40, 50), STORY_MAP))).to(be_false)


class _MasteredSession:
    """A session whose guidance selection holds the master a person made, as session.json keeps it."""

    def __init__(self, master: str) -> None:
        self.record = SimpleNamespace(fields=SimpleNamespace(guidance=SimpleNamespace(master_format=master)))
        self.guidance = GuidanceSelection(self)
        self.paths = SimpleNamespace(from_project=lambda file: Path(file).as_posix(), path_named=Path)


class _StoryMapOutput:
    """A story map's formats in a session: the formats chosen, markdown and draw.io unless given, the master they were
    last drawn from, and the files written of each format, those that are there."""

    def __init__(self, drawn_from: str, chosen: list[str] | None = None, files: dict[str, Path] | None = None) -> None:
        self.chosen_formats = list(chosen or ["markdown", "drawio"])
        self.drawn_from = drawn_from
        written = dict(files or {})
        self.written = SimpleNamespace(
            files=lambda: {name: [SimpleNamespace(path=file.as_posix(), exists=file.is_file())] for name, file in written.items()},
            saved_beside=lambda file, format: written.get(format),
        )

    def record_drawn_from(self, group: str) -> None:
        self.drawn_from = group


def _story_map_alignment(master: str = "", stage: str = "discovery", drawn_from: str = "", output: _StoryMapOutput | None = None) -> _FidelityAlignment:
    """The alignment of a story map written in markdown and draw.io, or in the formats output holds, in a session whose
    master is master, its formats last drawn from the master drawn_from."""
    held = output or _StoryMapOutput(drawn_from)
    fidelity = SimpleNamespace(session_output=held, stage=stage, slug="stories-story-map", practice_guidance=SimpleNamespace(key="stories"), declared=SimpleNamespace(file_name_beside=lambda file, format: ""))
    return _FidelityAlignment(fidelity, _MasteredSession(master), None)


def _markdown_against_drawing(alignment: _FidelityAlignment, markdown: GraphReading, drawing: GraphReading) -> list[AlignmentGap]:
    """The gaps alignment finds between the story map's markdown, the format it leads from, and its drawing."""
    return alignment._compared(Path(STORY_MAP), markdown, Path(DRAWING), drawing, ("markdown", "drawio"))


# Card 19c7d566207b: alignment led from the markdown whatever the person made the master, so the Master chip misled.
with description("the format a fidelity's formats are aligned from"):
    with it("should be the master a person made"):
        expect(_story_map_alignment("markdown").leading_format).to(equal("markdown"))

    with it("should be the diagram at Discovery while no person made a master"):
        expect(_story_map_alignment().leading_format).to(equal("drawio"))

    with it("should be the markdown at Specification while no person made a master"):
        expect(_story_map_alignment(stage="specification").leading_format).to(equal("markdown"))


# Card 19c7d566207b, the person, 2026-12-16: "so you need a last format master rendered thingy on the session's copy of
# the graph". Formats last drawn from one master, aligned after the person made another the master, are drawn again from
# the new master, what the old one held alone included; with the master unchanged, a source behind is never drawn over.
with description("a story map whose markdown lacks a story its drawing holds"):
    with context("last drawn from the diagram, with the markdown made the master since"):
        with it("should draw the drawing again from the markdown"):
            gaps = _markdown_against_drawing(_story_map_alignment("markdown", drawn_from="diagram"), _reading(["Pack Order"]), _reading(["Pack Order", "Ship Order"], "d-"))
            expect([(gap.file, gap.source, gap.is_alignable) for gap in gaps]).to(equal([(DRAWING, STORY_MAP, True)]))

    with context("last drawn from the markdown, the master still"):
        with it("should draw nothing"):
            gaps = _markdown_against_drawing(_story_map_alignment("markdown", drawn_from="markdown"), _reading(["Pack Order"]), _reading(["Pack Order", "Ship Order"], "d-"))
            expect([gap.is_alignable for gap in gaps]).to(equal([False]))

    with context("never drawn from a master the session kept"):
        with it("should draw nothing"):
            gaps = _markdown_against_drawing(_story_map_alignment("markdown"), _reading(["Pack Order"]), _reading(["Pack Order", "Ship Order"], "d-"))
            expect([gap.is_alignable for gap in gaps]).to(equal([False]))

with description("a story map whose markdown and drawing each hold a story the other lacks"):
    with context("last drawn from the diagram, with the markdown made the master since"):
        with it("should draw the drawing again from the markdown"):
            gaps = _markdown_against_drawing(_story_map_alignment("markdown", drawn_from="diagram"), _reading(["Pack Order", "Weigh Parcel"]), _reading(["Pack Order", "Ship Order"], "d-"))
            expect([(gap.file, gap.source, gap.is_alignable) for gap in gaps]).to(equal([(DRAWING, STORY_MAP, True)]))

with description("a story map aligned"):
    with it("should keep the master its formats were drawn from"):
        alignment = _story_map_alignment("markdown", drawn_from="diagram")
        alignment.drawn()
        expect(alignment._output.drawn_from).to(equal("markdown"))


def _gap(fidelity: str, kind: str = FORMAT_LACKS) -> AlignmentGap:
    return AlignmentGap(kind, fidelity, DRAWING, "", "drawio", STORY_MAP)


def _drawn(renders: RendersDone, *left: AlignmentGap, compared: tuple[str, ...] = ("stories-story-map",)) -> list[str]:
    """The fidelities renders keep as drawn from their master, of the story map covered, with the gaps left after the
    renders and the fidelities whose formats the diagnosis after compared, the story map unless told."""
    return sorted(renders.drawn(AlignmentDiagnosis(["stories-story-map"], list(left), list(compared))))


# Card 927e1a9fa8e2: an alignment kept every fidelity as drawn from its master, even one no render ran for or one left
# in conflict, which only made the next alignment draw it again.
with description("the renders an alignment made"):
    with context("with a fidelity a render drew"):
        with it("should keep it as drawn from its master"):
            renders = RendersDone()
            renders.took(_gap("stories-story-map"), [AlignedFile(DRAWING, "drawio", STORY_MAP)])
            expect(_drawn(renders)).to(equal(["stories-story-map"]))

    # Card 09892a47f712: a session already in step kept no master, so a master made since redrew nothing.
    with context("with a fidelity in step that no render ran for, whose formats the diagnosis compared"):
        with it("should keep it as drawn from its master"):
            expect(_drawn(RendersDone())).to(equal(["stories-story-map"]))

    # Card 553590a9e6eb: a fidelity written in one format compared nothing, yet kept its master as drawn from, so a
    # second format made the master later was drawn over the first one's content instead of reported as a conflict.
    with context("with a fidelity in step whose formats the diagnosis compared nowhere, as one written in one format"):
        with it("should keep nothing"):
            expect(_drawn(RendersDone(), compared=())).to(equal([]))

    with context("with a fidelity left with a gap no render closed"):
        with it("should keep nothing"):
            expect(_drawn(RendersDone(), _gap("stories-story-map"))).to(equal([]))

    with context("with a fidelity whose render failed"):
        with it("should keep nothing"):
            renders = RendersDone()
            renders.took(_gap("stories-story-map"), [AlignmentFailure("render_failed", DRAWING, "it broke")])
            expect(_drawn(renders)).to(equal([]))

    with context("with a fidelity drawn and a conflict left in it"):
        with it("should keep nothing"):
            renders = RendersDone()
            renders.took(_gap("stories-story-map"), [AlignedFile(DRAWING, "drawio", STORY_MAP)])
            expect(_drawn(renders, _gap("stories-story-map", FORMATS_CONFLICT))).to(equal([]))


# Card 553590a9e6eb: only a fidelity whose diagnosis compared a file of one format group with a file of another has
# its formats drawn from a master; any other has nothing drawn from anything.
with description("a story map's formats as a diagnosis compares them") as self:
    with before.each:
        self.folder = Path(tempfile.mkdtemp())
        self.markdown, self.drawing, self.whiteboard = self.folder / "story-map.md", self.folder / "story-map.drawio", self.folder / "story-map.whiteboard"

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with the drawing chosen alone"):
        with it("should compare nothing"):
            self.drawing.write_text("<mxfile/>", encoding="utf-8")
            output = _StoryMapOutput("", ["drawio"], {"drawio": self.drawing})
            expect(_story_map_alignment(output=output).is_compared).to(be_false)

    with context("with the markdown and the drawing chosen, both written"):
        with it("should compare them"):
            self.markdown.write_text("# Story map", encoding="utf-8")
            self.drawing.write_text("<mxfile/>", encoding="utf-8")
            output = _StoryMapOutput("", ["markdown", "drawio"], {"markdown": self.markdown, "drawio": self.drawing})
            expect(_story_map_alignment(output=output).is_compared).to(be_true)

    with context("with the markdown and the drawing chosen, and only the drawing written"):
        with it("should compare nothing"):
            self.drawing.write_text("<mxfile/>", encoding="utf-8")
            output = _StoryMapOutput("", ["markdown", "drawio"], {"markdown": self.markdown, "drawio": self.drawing})
            expect(_story_map_alignment(output=output).is_compared).to(be_false)

    with context("with the drawing and the whiteboard chosen, both written, which are of the one diagram group"):
        with it("should compare no file of one group with a file of another"):
            self.drawing.write_text("<mxfile/>", encoding="utf-8")
            self.whiteboard.write_text("{}", encoding="utf-8")
            output = _StoryMapOutput("", ["drawio", "claude_artifact"], {"drawio": self.drawing, "claude_artifact": self.whiteboard})
            expect(_story_map_alignment(output=output).is_compared).to(be_false)


def _aligned_in_step(alignment: _FidelityAlignment) -> None:
    """Keep alignment's formats as drawn from their master as an alignment in step does: only when its diagnosis
    compared them."""
    compared = [alignment.slug] if alignment.is_compared else []
    if alignment.slug in RendersDone().drawn(AlignmentDiagnosis([alignment.slug], [], compared)):
        alignment.drawn()


with description("a story map drawn in draw.io alone, aligned in step") as self:
    with context("whose markdown, holding a story the drawing lacks, is then chosen and made the master"):
        with it("should report the conflict, not draw the drawing again over the story it holds alone"):
            folder = Path(tempfile.mkdtemp())
            try:
                drawing = folder / "story-map.drawio"
                drawing.write_text("<mxfile/>", encoding="utf-8")
                output = _StoryMapOutput("", ["drawio"], {"drawio": drawing})
                _aligned_in_step(_story_map_alignment(output=output))
                output.chosen_formats = ["markdown", "drawio"]
                gaps = _markdown_against_drawing(_story_map_alignment("markdown", output=output), _reading(["Pack Order", "Weigh Parcel"]), _reading(["Pack Order", "Ship Order"], "d-"))
            finally:
                shutil.rmtree(folder, ignore_errors=True)
            expect([(gap.kind, gap.is_alignable) for gap in gaps]).to(equal([(FORMATS_CONFLICT, False)]))


# Card 927e1a9fa8e2: sessions made before each stage had a master of its own led every stage from the markdown; the
# Align result tells the person once which stages now lead from another format.
with description("the note an alignment gives on the formats its stages lead from"):
    with context("with Discovery led from the diagram, Specification from the markdown and Implementation from the code"):
        with before.each:
            self.leads = {"Discovery": {"diagram"}, "Specification": {"markdown"}, "Implementation": {"code"}}

        with it("should name each stage led from another format than the markdown"):
            expect(LeadingNote(self.leads, []).text).to(equal(
                "Align now draws Discovery from the diagram and Implementation from the code, not from the markdown: "
                "where their formats differ, the others follow them."
            ))

        with it("should keep that the person was told of them"):
            expect(LeadingNote(self.leads, []).told).to(equal(["Discovery:diagram", "Implementation:code"]))

        with context("that the person was told of already"):
            with it("should say nothing"):
                expect(LeadingNote(self.leads, ["Discovery:diagram", "Implementation:code"]).text).to(equal(""))

    with context("with every stage led from the markdown"):
        with it("should say nothing"):
            expect(LeadingNote({"Specification": {"markdown"}}, []).text).to(equal(""))
