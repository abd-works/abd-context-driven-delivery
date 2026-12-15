from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

from expects import be_empty, equal, expect

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering  # noqa: E402
from cdd_guidance.practices.ddd.ddd import Ddd  # noqa: E402
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from cdd_guidance.practices.ux.ux import Ux  # noqa: E402
from harness.markdown.format import Format  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, given, scenario, story, then, when  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from node_edit_examples import (  # noqa: E402
    BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, CLASS_CODE, CLASS_CODE_TEXT, CLASS_MEMBERS_MODEL_TEXT, CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_USER, CLASS_USER_TEXT, DOMAIN_MODEL, DOMAIN_MODEL_TEXT, DOMAIN_MODEL_TWO_AGGREGATES_TEXT,
    STORY_MAP, STORY_MAP_TEXT,
    UX_MAP, UX_MAP_TEXT,
)

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Write Edits To Active Formats
# Map: ../../../../.context/story-map.md
# Scenarios: write_node_edit_to_whiteboard_story.test.md#story-write-node-edit-to-whiteboard

SESSION = "write-whiteboard"
SESSION_FILE = f".sessions/{SESSION}/session.json"
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
    "cdd_guidance.practices.ux.model.nodes:Screen",
    "cdd_guidance.practices.ddd.model.nodes:Aggregate",
    "cdd_guidance.practices.ddd.model.nodes:BoundedContext",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
)
UX_MAP_BOARD = "ux/ux.whiteboard"
CLASS_MODEL_BOARD = "harness/graph/.context/change-log-persistence-model.whiteboard"
DOMAIN_MODEL_BOARD = ".context/domain-model.whiteboard"
BOUNDED_CONTEXT_MAP_BOARD = ".context/bounded-context-map.whiteboard"
STORY_MAP_BOARD = ".context/story-map.whiteboard"
ADD_BOOK = "sell-books/fill-cart/add-book"


class BoardProject:
    """A throwaway project holding one practice's file and the board its whiteboard format renders of it, whose node
    tools run on a cdd server's toolsets as an agent's chat calls them, with the whiteboard chosen for the fidelity that
    writes both, beside the file's own format when a person picks it."""

    def __init__(self, file: str, text: str, board: str, drawn: str, practice: str, fidelity: str) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / SESSION
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        self.board, self.drawn = board, drawn
        for path, written in ((file, text), (board, drawn)):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(written, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})
        own = Format.from_extension(Path(file).suffix)
        for chosen in ((own.name, "claude_artifact") if own.is_offered else ("claude_artifact",)):
            self.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": practice, "fidelity": fidelity, "format": chosen, "is_chosen": True})

    def with_code(self, files: dict[str, str], practice: str, fidelity: str) -> BoardProject:
        """The project with the code files that declare its nodes, and python chosen for fidelity, the practice's
        fidelity that writes code, so the graph reads those nodes from their code."""
        for path, written in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(written, encoding="utf-8")
        self.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": practice, "fidelity": fidelity, "format": "python", "is_chosen": True})
        return self

    def call_from_chat(self, tool: str, **arguments: str) -> dict:
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call."""
        answered = self.server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    @property
    def written(self) -> dict:
        return json.loads(self.file_text(self.board))

    def file_text(self, path: str) -> str:
        return (self.root / path).read_text(encoding="utf-8")

    def passed(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.lowest_position_of("claude_artifact")

    @property
    def last_change(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.last_position


class FailuresTold(logging.Handler):
    """What the server's log is told of each write a format failed, which a graph whose session has no live chat tells
    there instead of the chat."""

    def __init__(self) -> None:
        super().__init__()
        self.told: list[str] = []
        logging.getLogger("harness.graph.write_failures").addHandler(self)

    def emit(self, record: logging.LogRecord) -> None:
        self.told.append(record.getMessage())


def board_of(practice: type, model: object) -> dict:
    """model as the practice's Claude artifact renders it at its first fidelity, a Claude Whiteboard board, read as the
    board file's JSON."""
    return json.loads(practice().formats.at(practice.first_fidelity).adapter_class("claude_artifact")().render(model))


def class_model_read(text: str) -> object:
    """The class model text writes in markdown, as its format reads it."""
    return CleanEngineering().formats.adapter_class("markdown")().parse(text)


def story_map_read(text: str) -> object:
    """The story map text writes in markdown, as its format reads it."""
    return Stories().formats.adapter_class("markdown")().parse(text)


def story_on_board(board: dict, name: str):
    """The story called name as the Stories whiteboard format reads board back."""
    read = Stories().formats.adapter_class("claude_artifact")().parse(json.dumps(board))
    return next(story for story in read.descendants.stories() if story.name == name)


def drawn_words(board: dict) -> dict:
    """Each element of board, by its key, without the size and place it is drawn at."""
    return {key: {field: value for field, value in element.items() if field not in ("x", "y", "w", "h")} for key, element in board["elements"].items()}


def domain_model_read(text: str) -> object:
    """The domain model text writes in markdown, as its format reads it."""
    return Ddd().formats.adapter_class("markdown")().parse(text)


def ux_map_read(text: str) -> object:
    """The UX map text writes in JSON, as its format reads it."""
    return Ux().formats.adapter_class("json")().parse(text)


# Story: Write Node Edit To Whiteboard
# Actor: Agent
with story("Write Node Edit To Whiteboard"):
    with scenario("Each practice writes its node's edit on the node's own lines in its whiteboard file | Stories | story Add Book | .context/story-map.whiteboard"):
        with given("the whiteboard format is active for the Stories practice"):
            drawn = Stories().formats.adapter_class("claude_artifact")().render(story_map_read(STORY_MAP_TEXT))
            self.project = BoardProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_BOARD, drawn, "stories", "story_map")
        with and_(".context/story-map.whiteboard holds the story Add Book on its own lines"):
            pass
        with when("the Agent renames the story Add Book through its node tool"):
            # Agent -> story.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> PersistentNode._drawn_renamed -> DrawnAgain.renamed (the ids a render now gives paired with those the
            #   board holds, DrawnIds.paired, the elements rekeyed) -> ChangeLog.passed("claude_artifact")
            #   -> OpenedStoryMap.slice_renamed (its lane cards on the thin slice's board, the same way)
            self.project.call_from_chat("story.rename", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", name="Add Title")
        with then(".context/story-map.whiteboard holds the new name on the story's own lines"):
            renamed = board_of(Stories, story_map_read(self.project.file_text(STORY_MAP)))
            card = next(key for key, element in renamed["elements"].items() if key.startswith("story.") and "Add Title" in element.get("text", ""))
            expect(self.project.written["elements"][card]["text"]).to(equal(renamed["elements"][card]["text"]))
        with and_("every other line of .context/story-map.whiteboard is as it was"):
            renamed = board_of(Stories, story_map_read(self.project.file_text(STORY_MAP)))
            expect((self.project.written["elements"], self.project.written["order"])).to(equal((renamed["elements"], renamed["order"])))
        with and_("the whiteboard format has passed the rename in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("A story removed is taken off the board"):
        with given("the whiteboard format is active for the Stories practice"):
            drawn = Stories().formats.adapter_class("claude_artifact")().render(story_map_read(STORY_MAP_TEXT))
            self.project = BoardProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_BOARD, drawn, "stories", "story_map")
        with and_(".context/story-map.whiteboard holds the story Remove Book on its own lines"):
            expect(any(element.get("text", "").endswith("Remove Book") for element in self.project.written["elements"].values())).to(equal(True))
        with when("the Agent removes the story Remove Book through its node tool"):
            # Agent -> story.remove (DrawnBefore of the board and the thin slice's board, before it leaves the map)
            #   -> PersistentNode.write_in -> StoryNode.drawn_in -> RemovalWritten.written_in -> DrawnAgain.taken_out
            #   -> OpenedStoryMap.slice_taken_out -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("story.remove", file=STORY_MAP, read_path="sell-books/fill-cart/remove-book")
        with then(".context/story-map.whiteboard draws what the map now holds, without the story Remove Book"):
            removed = board_of(Stories, story_map_read(self.project.file_text(STORY_MAP)))
            expect(sorted(self.project.written["elements"])).to(equal(sorted(removed["elements"])))
        with and_("the whiteboard format has passed the removal in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("A story moved is drawn where the map now puts it"):
        with given("the whiteboard format is active for the Stories practice"):
            # A map whose last story ends with a blank line, which a move puts before another story.
            listed = STORY_MAP_TEXT + "\n"
            drawn = Stories().formats.adapter_class("claude_artifact")().render(story_map_read(listed))
            self.project = BoardProject(STORY_MAP, listed, STORY_MAP_BOARD, drawn, "stories", "story_map")
        with when("the Agent moves the story Remove Book before the story Add Book through its node tool"):
            # Agent -> story.move_before -> PersistentNode.write_in -> StoryNode.drawn_in -> OpenedStoryMap.drawn_again
            #   -> WhiteboardStoryMap.render (an epic whose kept places read back otherwise is laid out afresh)
            self.project.call_from_chat("story.move_before", file=STORY_MAP, read_path="sell-books/fill-cart/remove-book",
                                        other={"file": STORY_MAP, "read_path": "sell-books/fill-cart/add-book"})
        with then(".context/story-map.whiteboard reads back with Remove Book before Add Book"):
            read = Stories().formats.adapter_class("claude_artifact")().parse(json.dumps(self.project.written))
            expect([story.name for story in read.descendants.stories()]).to(equal(["Remove Book", "Add Book"]))
        with and_("the whiteboard format has passed the move in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its whiteboard file | DDD | bounded context Ordering | .context/bounded-context-map.whiteboard"):
        with given("the whiteboard format is active for the DDD practice"):
            drawn = Ddd().formats.adapter_class("claude_artifact")().render(domain_model_read(BOUNDED_CONTEXT_MAP_TEXT))
            self.project = BoardProject(BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, BOUNDED_CONTEXT_MAP_BOARD, drawn, "ddd", "bounded_context")
        with and_(".context/bounded-context-map.whiteboard holds the bounded context Ordering on its own lines"):
            pass
        with when("the Agent renames the bounded context Ordering through its node tool"):
            # Agent -> bounded-context.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> the whiteboard adapter's render of the renamed node over its elements -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("bounded-context.rename", file=BOUNDED_CONTEXT_MAP, read_path="ordering", name="Sales")
        with then(".context/bounded-context-map.whiteboard holds the new name on the bounded context Ordering's own lines"):
            expect(any(element.get("text", "").startswith("Sales") for element in self.project.written["elements"].values())).to(equal(True))
        with and_("every other line of .context/bounded-context-map.whiteboard is as it was"):
            # Each element is what the whiteboard adapter renders of the renamed map, at its key and in its order.
            renamed = board_of(Ddd, domain_model_read(BOUNDED_CONTEXT_MAP_TEXT.replace("## Ordering | custom\n", "## Sales | custom\n")))
            expect((drawn_words(self.project.written), self.project.written["order"])).to(equal((drawn_words(renamed), renamed["order"])))
        with and_("the whiteboard format has passed the rename in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its whiteboard file | DDD | aggregate Order | .context/bounded-context-map.whiteboard"):
        with given("the whiteboard format is active for the DDD practice"):
            drawn = Ddd().formats.adapter_class("claude_artifact")().render(domain_model_read(BOUNDED_CONTEXT_MAP_TEXT))
            self.project = BoardProject(BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, BOUNDED_CONTEXT_MAP_BOARD, drawn, "ddd", "bounded_context")
        with and_(".context/bounded-context-map.whiteboard holds the aggregate Order on its own lines"):
            pass
        with when("the Agent renames the aggregate Order through its node tool"):
            # Agent -> aggregate.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> the whiteboard adapter's render of the renamed node over its elements -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("aggregate.rename", file=BOUNDED_CONTEXT_MAP, read_path="ordering/order", name="Purchase")
        with then(".context/bounded-context-map.whiteboard holds the new name on the aggregate Order's own lines"):
            # The aggregate's element, nested in its context's and labelled by its whole path, names it by its new name.
            expect(any(element.get("text", "").startswith("**Ordering | custom/Purchase**") for element in self.project.written["elements"].values())).to(equal(True))
        with and_("every other line of .context/bounded-context-map.whiteboard is as it was"):
            # Each element is what the whiteboard adapter renders of the renamed map, at its key and in its order.
            renamed = board_of(Ddd, domain_model_read(BOUNDED_CONTEXT_MAP_TEXT.replace("### Order\n", "### Purchase\n")))
            expect((drawn_words(self.project.written), self.project.written["order"])).to(equal((drawn_words(renamed), renamed["order"])))
        with and_("the whiteboard format has passed the rename in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its whiteboard file | UX | screen Story Map | .context/information-architecture.whiteboard"):
        with given("the whiteboard format is active for the UX practice"):
            drawn = Ux().formats.at("ia").adapter_class("claude_artifact")().render(ux_map_read(UX_MAP_TEXT))
            self.project = BoardProject(UX_MAP, UX_MAP_TEXT, UX_MAP_BOARD, drawn, "ux", "ia")
        with and_("ux/ux.whiteboard holds the screen Catalog on its own lines"):
            pass
        with when("the Agent renames the screen Catalog through its node tool"):
            # Agent -> screen.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> PersistentNode._drawn_renamed -> DrawnAgain.renamed (the ids a render now gives paired with those the
            #   board holds, DrawnIds.paired, the elements rekeyed) -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("screen.rename", file=UX_MAP, read_path="ordering/catalog", name="Story Map")
        with then("ux/ux.whiteboard holds the new name on the screen's own lines"):
            renamed = board_of(Ux, ux_map_read(self.project.file_text(UX_MAP)))
            screen = next(key for key, element in renamed["elements"].items() if key.startswith("screen.") and element.get("text") == "Story Map")
            expect(self.project.written["elements"][screen]["text"]).to(equal("Story Map"))
        with and_("every other line of ux/ux.whiteboard is as it was"):
            # Every element of the screen, of what it holds and of the transitions joining it is at the key a fresh
            # render of the renamed ux.json gives it, in the board's order, and holds what that render writes; the
            # renamed ux.json reads, each transition and destination naming the screen by its new path.
            renamed = board_of(Ux, ux_map_read(self.project.file_text(UX_MAP)))
            expect((self.project.written["elements"], self.project.written["order"])).to(equal((renamed["elements"], renamed["order"])))
        with and_("the whiteboard format has passed the rename in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its whiteboard file | Clean Engineering | class ChangeLog | harness/graph/.context/change-log-persistence-model.whiteboard"):
        with given("the whiteboard format is active for the Clean Engineering practice"):
            drawn = CleanEngineering().formats.adapter_class("claude_artifact")().render(class_model_read(CLASS_MODEL_TEXT))
            self.project = BoardProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_BOARD, drawn, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.whiteboard holds the class ChangeLog on its own lines"):
            pass
        with when("the Agent renames the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> PersistentNode._drawn_renamed -> DrawnAgain.renamed (the ids a render now gives paired with those the
            #   board holds, DrawnIds.paired, the elements rekeyed) -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("ooad-class.rename", file=CLASS_MODEL, read_path="change-log", name="ChangeJournal")
        with then("harness/graph/.context/change-log-persistence-model.whiteboard holds the new name on the class's own lines"):
            renamed = board_of(CleanEngineering, class_model_read(self.project.file_text(CLASS_MODEL)))
            card = next(key for key, element in renamed["elements"].items() if key.startswith("class.") and "**ChangeJournal**" in element.get("text", ""))
            expect(self.project.written["elements"][card]["text"]).to(equal(renamed["elements"][card]["text"]))
        with and_("every other line of harness/graph/.context/change-log-persistence-model.whiteboard is as it was"):
            renamed = board_of(CleanEngineering, class_model_read(self.project.file_text(CLASS_MODEL)))
            expect((self.project.written["elements"], self.project.written["order"])).to(equal((renamed["elements"], renamed["order"])))
        with and_("the whiteboard format has passed the rename in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its whiteboard file | DDD | aggregate Order | .context/domain-model.whiteboard"):
        with given("the whiteboard format is active for the DDD practice"):
            drawn = Ddd().formats.adapter_class("claude_artifact")().render(domain_model_read(DOMAIN_MODEL_TEXT))
            self.project = BoardProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, DOMAIN_MODEL_BOARD, drawn, "ddd", "model")
        with and_(".context/domain-model.whiteboard holds the aggregate Order on its own lines"):
            pass
        with when("the Agent renames the aggregate Order through its node tool"):
            # Agent -> aggregate.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> PersistentNode._drawn_renamed -> DrawnAgain.renamed (the ids a render now gives paired with those the
            #   board holds, DrawnIds.paired, the elements rekeyed) -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("aggregate.rename", file=DOMAIN_MODEL, read_path="ordering/order", name="Purchase")
        with then(".context/domain-model.whiteboard holds the new name on the aggregate's own lines"):
            renamed = board_of(Ddd, domain_model_read(self.project.file_text(DOMAIN_MODEL)))
            page = next(key for key, element in renamed["elements"].items() if key.startswith("page.") and element.get("text") == "Purchase")
            expect(self.project.written["elements"][page]["text"]).to(equal("Purchase"))
        with and_("every other line of .context/domain-model.whiteboard is as it was"):
            # Each element is at the key a fresh render of the renamed model gives it, in its order, writing what that
            # render writes; a card stays the size and place it had, which the next render keeps, though its new words
            # are a little longer.
            renamed = board_of(Ddd, domain_model_read(self.project.file_text(DOMAIN_MODEL)))
            expect((drawn_words(self.project.written), self.project.written["order"])).to(equal((drawn_words(renamed), renamed["order"])))
        with and_("the whiteboard format has passed the rename in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice draws its added node on its whiteboard file | Clean Engineering | class ChangeEntry after class ChangeLog | harness/graph/.context/change-log-persistence-model.whiteboard"):
        with given("the whiteboard format is active for the Clean Engineering practice"):
            drawn = CleanEngineering().formats.adapter_class("claude_artifact")().render(class_model_read(CLASS_MODEL_TEXT))
            self.project = BoardProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_BOARD, drawn, "clean_engineering", "model")
        with when("the Agent adds the class ChangeEntry after the class ChangeLog through its node tool"):
            # Agent -> ooad-class.new_class_after -> PersistentNode.put_after -> PersistentNode.write_in("claude_artifact", change)
            #   -> PersistentNode._drawn_again -> DrawnAgain.drawn_from_graph -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("ooad-class.new_class_after", file=CLASS_MODEL, read_path="change-log", name="ChangeEntry")
        with then("harness/graph/.context/change-log-persistence-model.whiteboard draws the class ChangeEntry on a card of its own"):
            expect(any("**ChangeEntry**" in element.get("text", "") for element in self.project.written["elements"].values())).to(equal(True))
        with and_("the board's elements are those the model now in the file draws, in its order"):
            drawn = board_of(CleanEngineering, class_model_read(self.project.file_text(CLASS_MODEL)))
            expect((drawn_words(self.project.written), self.project.written["order"])).to(equal((drawn_words(drawn), drawn["order"])))
        with and_("the whiteboard format has passed the addition in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on its node's card on its whiteboard file | Clean Engineering | stereotype Value Object | class NodeChange | harness/graph/.context/change-log-persistence-model.whiteboard"):
        with given("the whiteboard format is active for the Clean Engineering practice"):
            drawn = CleanEngineering().formats.adapter_class("claude_artifact")().render(class_model_read(CLASS_MODEL_TEXT))
            self.project = BoardProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_BOARD, drawn, "clean_engineering", "model")
        with when("the Agent marks the class NodeChange a Value Object through its node tool"):
            # Agent -> ooad-class.set_stereotypes -> PersistentNode.rendered -> PersistentNode.write_in("claude_artifact", change)
            #   -> PersistentNode._drawn_again -> DrawnAgain.drawn_from_graph -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("ooad-class.set_stereotypes", file=CLASS_MODEL, read_path="node-change", stereotypes=["Value Object"])
        with then("harness/graph/.context/change-log-persistence-model.whiteboard shows the stereotype Value Object on the card of the class NodeChange"):
            expect(any("Value Object" in element.get("text", "") for element in self.project.written["elements"].values())).to(equal(True))
        with and_("the board's elements are those the model now in the file draws, in its order"):
            drawn = board_of(CleanEngineering, class_model_read(self.project.file_text(CLASS_MODEL)))
            expect((drawn_words(self.project.written), self.project.written["order"])).to(equal((drawn_words(drawn), drawn["order"])))
        with and_("the whiteboard format has passed the stereotype in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on its node's card in its whiteboard file | Stories | kind system | story Add Book | .context/story-map.whiteboard"):
        with given("the whiteboard format is active for the Stories practice"):
            drawn = Stories().formats.adapter_class("claude_artifact")().render(story_map_read(STORY_MAP_TEXT))
            self.project = BoardProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_BOARD, drawn, "stories", "story_map")
        with when("the Agent marks the story Add Book with the kind system through its node tool"):
            # Agent -> story.change_kind -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> StoryNode.lines_written_in (Story.writes_edit_in: drawn again) -> OpenedStoryMap.drawn_again
            #   -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("story.change_kind", file=STORY_MAP, read_path=ADD_BOOK, kind="system")
        with then("the card of the story Add Book in .context/story-map.whiteboard shows the kind system"):
            expect(story_on_board(self.project.written, "Add Book").story_type.value).to(equal("system"))
        with and_("every other card is as it was"):
            changed = board_of(Stories, story_map_read(self.project.file_text(STORY_MAP)))
            expect((drawn_words(self.project.written), self.project.written["order"])).to(equal((drawn_words(changed), changed["order"])))
        with and_("the whiteboard format has passed the kind in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on its node's card in its whiteboard file | Stories | actor Clerk | story Add Book | .context/story-map.whiteboard"):
        with given("the whiteboard format is active for the Stories practice"):
            drawn = Stories().formats.adapter_class("claude_artifact")().render(story_map_read(STORY_MAP_TEXT))
            self.project = BoardProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_BOARD, drawn, "stories", "story_map")
        with when("the Agent marks the story Add Book with the actor Clerk through its node tool"):
            # Agent -> story.change_actor -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> StoryNode.lines_written_in (Story.writes_edit_in: drawn again) -> OpenedStoryMap.drawn_again
            #   -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("story.change_actor", file=STORY_MAP, read_path=ADD_BOOK, actor="Clerk")
        with then("the card of the story Add Book in .context/story-map.whiteboard shows the actor Clerk"):
            expect(story_on_board(self.project.written, "Add Book").actor).to(equal("Clerk"))
        with and_("every other card is as it was"):
            changed = board_of(Stories, story_map_read(self.project.file_text(STORY_MAP)))
            expect((drawn_words(self.project.written), self.project.written["order"])).to(equal((drawn_words(changed), changed["order"])))
        with and_("the whiteboard format has passed the actor in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("A class's member edit is drawn again on its whiteboard file from the class the graph holds | takes off | operation | append(change: NodeChange): NodeChange | without append | harness/graph/.context/change-log-persistence-model.whiteboard"):
        with given("the whiteboard format is active for the Clean Engineering practice's model"):
            drawn = CleanEngineering().formats.adapter_class("claude_artifact")().render(class_model_read(CLASS_MEMBERS_MODEL_TEXT))
            self.project = BoardProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, CLASS_MODEL_BOARD, drawn, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class ChangeLog with its operation append(change: NodeChange): NodeChange, which harness/graph/.context/change-log-persistence-model.whiteboard draws"):
            pass
        with when("the Agent takes off the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool"):
            # Agent -> ooad-class.remove_member -> PersistentNode.rendered (markdown) -> PersistentNode.write_in("claude_artifact", change)
            #   -> PersistentNode._drawn_again -> DrawnAgain.drawn_from_graph -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("ooad-class.remove_member", file=CLASS_MODEL, read_path="change-log", member="change-log/append")
        with then("the card of the class ChangeLog in harness/graph/.context/change-log-persistence-model.whiteboard lists its members without append"):
            expect(any("append(" in element.get("text", "") for element in self.project.written["elements"].values())).to(equal(False))
        with and_("the board's elements are those the class model now in its file draws, in its order"):
            drawn = board_of(CleanEngineering, class_model_read(self.project.file_text(CLASS_MODEL)))
            expect((drawn_words(self.project.written), self.project.written["order"])).to(equal((drawn_words(drawn), drawn["order"])))
        with and_("the whiteboard format has passed the edit in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("A class's member edit is drawn again on its whiteboard file from the class the graph holds | renames to add | operation | append(change: NodeChange): NodeChange | holding add(change: NodeChange): NodeChange | harness/graph/.context/change-log-persistence-model.whiteboard"):
        with given("the whiteboard format is active for the Clean Engineering practice's model"):
            drawn = CleanEngineering().formats.adapter_class("claude_artifact")().render(class_model_read(CLASS_MEMBERS_MODEL_TEXT))
            self.project = BoardProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, CLASS_MODEL_BOARD, drawn, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class ChangeLog with its operation append(change: NodeChange): NodeChange, which harness/graph/.context/change-log-persistence-model.whiteboard draws"):
            pass
        with when("the Agent renames to add the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename_member -> PersistentNode.rendered (markdown) -> PersistentNode.write_in("claude_artifact", change)
            #   -> PersistentNode._drawn_again -> DrawnAgain.drawn_from_graph -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("ooad-class.rename_member", file=CLASS_MODEL, read_path="change-log", member="change-log/append", name="add")
        with then("the card of the class ChangeLog in harness/graph/.context/change-log-persistence-model.whiteboard lists its members holding add(change: NodeChange): NodeChange"):
            expect(any("add(change: NodeChange): NodeChange" in element.get("text", "") for element in self.project.written["elements"].values())).to(equal(True))
        with and_("the board's elements are those the class model now in its file draws, in its order"):
            drawn = board_of(CleanEngineering, class_model_read(self.project.file_text(CLASS_MODEL)))
            expect((drawn_words(self.project.written), self.project.written["order"])).to(equal((drawn_words(drawn), drawn["order"])))
        with and_("the whiteboard format has passed the edit in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice takes its removed node off its whiteboard file | Clean Engineering | class NodeChange | harness/graph/.context/change-log-persistence-model.whiteboard"):
        with given("the whiteboard format is active for the Clean Engineering practice"):
            drawn = CleanEngineering().formats.adapter_class("claude_artifact")().render(class_model_read(CLASS_MODEL_TEXT))
            self.project = BoardProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_BOARD, drawn, "clean_engineering", "model")
        with when("the Agent removes the class NodeChange through its node tool"):
            # Agent -> ooad-class.remove -> PersistentNode.removed (DrawnBefore of the board's ids, before it leaves the
            #   graph) -> PersistentNode.write_in("claude_artifact") -> RemovalWritten.written_in -> DrawnAgain.taken_out
            #   -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("ooad-class.remove", file=CLASS_MODEL, read_path="node-change")
        with then("harness/graph/.context/change-log-persistence-model.whiteboard draws what the class model now holds, without the class NodeChange"):
            removed = board_of(CleanEngineering, class_model_read(self.project.file_text(CLASS_MODEL)))
            expect((self.project.written["elements"], self.project.written["order"])).to(equal((removed["elements"], removed["order"])))
        with and_("the whiteboard format has passed the removal in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("Each practice takes its removed node off its whiteboard file | DDD | aggregate Order | .context/domain-model.whiteboard"):
        with given("the whiteboard format is active for the DDD practice"):
            drawn = Ddd().formats.adapter_class("claude_artifact")().render(domain_model_read(DOMAIN_MODEL_TWO_AGGREGATES_TEXT))
            self.project = BoardProject(DOMAIN_MODEL, DOMAIN_MODEL_TWO_AGGREGATES_TEXT, DOMAIN_MODEL_BOARD, drawn, "ddd", "model")
        with when("the Agent removes the aggregate Order through its node tool"):
            # Agent -> aggregate.remove -> PersistentNode.removed (DrawnBefore of the board's ids, before it leaves the
            #   graph) -> PersistentNode.write_in("claude_artifact") -> RemovalWritten.written_in -> DrawnAgain.taken_out
            self.project.call_from_chat("aggregate.remove", file=DOMAIN_MODEL, read_path="ordering/order")
        with then(".context/domain-model.whiteboard draws what the domain model now holds, without the aggregate Order"):
            removed = board_of(Ddd, domain_model_read(self.project.file_text(DOMAIN_MODEL)))
            expect((sorted(self.project.written["elements"]), self.project.written["order"])).to(equal((sorted(removed["elements"]), removed["order"])))
        with and_("the whiteboard format has passed the removal in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("A board that does not draw what an edit changes is left as it was | Clean Engineering | moves before | class NodeChange | harness/graph/.context/change-log-persistence-model.whiteboard"):
        with given("the whiteboard format is active for the Clean Engineering practice"):
            drawn = CleanEngineering().formats.adapter_class("claude_artifact")().render(class_model_read(CLASS_MODEL_TEXT))
            self.project = BoardProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_BOARD, drawn, "clean_engineering", "model")
        with when("the Agent moves the class NodeChange before the class ChangeLog through its node tool"):
            # Agent -> ooad-class.move_before -> PersistentNode.write_in("claude_artifact") -> a board keeps each card where
            #   it is, no order of the classes -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("ooad-class.move_before", file=CLASS_MODEL, read_path="node-change", other={"file": CLASS_MODEL, "read_path": "change-log"})
        with then("harness/graph/.context/change-log-persistence-model.whiteboard is as it was"):
            expect(self.project.file_text(CLASS_MODEL_BOARD)).to(equal(self.project.drawn))
        with and_("the whiteboard format has passed the move in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("A board that does not draw what an edit changes is left as it was | DDD | edits the description of | aggregate Order | .context/domain-model.whiteboard"):
        with given("the whiteboard format is active for the DDD practice"):
            drawn = Ddd().formats.adapter_class("claude_artifact")().render(domain_model_read(DOMAIN_MODEL_TEXT))
            self.project = BoardProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, DOMAIN_MODEL_BOARD, drawn, "ddd", "model")
        with when("the Agent edits the description of the aggregate Order through its node tool"):
            # Agent -> aggregate.edit_description -> PersistentNode.write_in("claude_artifact") -> a domain model's board
            #   writes no description -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("aggregate.edit_description", file=DOMAIN_MODEL, read_path="ordering/order", description="Every order a shopper places.")
        with then(".context/domain-model.whiteboard is as it was"):
            expect(self.project.file_text(DOMAIN_MODEL_BOARD)).to(equal(self.project.drawn))
        with and_("the whiteboard format has passed the edit in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("A node read from its code is drawn on the board of the model that holds it | Clean Engineering | class ChangeLog | code | harness/graph/.context/change-log-persistence-model.whiteboard"):
        with given("the whiteboard format is active for the Clean Engineering practice's model, and its code format for its code"):
            drawn = CleanEngineering().formats.adapter_class("claude_artifact")().render(class_model_read(CLASS_MODEL_TEXT))
            self.project = BoardProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_BOARD, drawn, "clean_engineering", "model")
            self.project.with_code({CLASS_CODE: CLASS_CODE_TEXT, CLASS_USER: CLASS_USER_TEXT}, "clean_engineering", "code")
        with and_("harness/graph/.context/change-log-persistence-model.whiteboard holds the class ChangeLog its code declares"):
            pass
        with when("the Agent renames the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> PersistentNode._drawn_in (the board beside the class model, which writes the class's card)
            #   -> DrawnAgain.renamed (DrawnIds.paired, the elements rekeyed) -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("ooad-class.rename", file=CLASS_CODE, read_path="graph/change-log", name="ChangeJournal")
        with then("harness/graph/.context/change-log-persistence-model.whiteboard holds the new name on the class's own lines"):
            expect([key for key, element in self.project.written["elements"].items() if key.startswith("class.") and "**ChangeJournal**" in element.get("text", "")]).not_to(be_empty)
        with and_("the whiteboard format has passed the rename in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))

    with scenario("A board that does not draw the node yet draws it under its new name"):
        with given("the whiteboard format is active for a practice whose board was drawn before the node was written"):
            # Clean Engineering, with a board drawn before the class ChangeLog was written in the class model: no
            # element is keyed by the class's path, so the board is drawn again from the graph and draws it anew.
            formats = CleanEngineering().formats
            drawn = formats.adapter_class("claude_artifact")().render(class_model_read(CLASS_MODEL_TEXT[CLASS_MODEL_TEXT.index("## NodeChange"):]))
            self.project = BoardProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_BOARD, drawn, "clean_engineering", "model")
        with when("the Agent renames one of its nodes"):
            # Agent -> ooad-class.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("claude_artifact", change)
            #   -> DrawnAgain.renamed (no element to give a new key) -> the board drawn again from the graph
            #   -> ChangeLog.passed("claude_artifact")
            self.project.call_from_chat("ooad-class.rename", file=CLASS_MODEL, read_path="change-log", name="ChangeJournal")
        with then("the class model's board draws the class under its new name"):
            expect([key for key, element in self.project.written["elements"].items() if key.startswith("class.") and "**ChangeJournal**" in element.get("text", "")]).not_to(be_empty)
        with and_("the whiteboard format has passed the rename in the Change Log"):
            expect(self.project.passed()).to(equal(self.project.last_change))
