from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

from expects import be_empty, contain, equal, expect

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: E402,F401 - registers the patterns a graph applies as overlays
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberInherited, MemberNotRenamable  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberNotMovable  # noqa: E402
from harness.graph.persistent_node import OwnLinesNotWritten  # noqa: E402
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER  # noqa: E402
from harness.markdown.format import Format  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, given, pending, scenario, story, then, when  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES as BOARD_FILES, MAP_FILE as BOARD_MAP, SCENARIO as BOARD_SCENARIO, SCENARIOS_FILE as BOARD_SCENARIOS, SHARED_FILE as BOARD_SHARED, STORY as BOARD_STORY, BoardsProject, server_tier  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from node_edit_examples import AGGREGATE_CODE, AGGREGATE_CODE_TEXT, BDD_REALIZATION, BDD_REALIZATION_TEXT, BDD_REALIZATION_TWO_CONTEXTS_TEXT, BDD_SPEC_CODE, BDD_SPEC_CODE_TEXT, BOUNDED_CONTEXT, DOMAIN_MODEL, DOMAIN_MODEL_TEXT, CLASS_CODE, CLASS_CODE_TEXT, CLASS_MEMBERS_MODEL_TEXT, CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_TS_CODE, CLASS_TS_CODE_TEXT, CLASS_USER, CLASS_USER_TEXT, STORY_MAP, STORY_MAP_TEXT, SCREEN_AGGREGATE, SCREEN_AGGREGATE_TEXT, SCREEN_VIEW, SCREEN_VIEW_TEXT, STORY_TEST, STORY_TEST_TEXT, UX_MAP, UX_MAP_TEXT  # noqa: E402

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Write Edits To Active Formats
# Map: ../../../../.context/story-map.md
# Scenarios: write_node_edit_to_code_story.test.md#story-write-node-edit-to-code

SESSION = "write-code"
# Open Boards' tier spec files beside its shared story file, which replay its scenarios on the server and domain tiers.
BOARD_SERVER = "story_tests/show-boards/open-boards/open-boards.story.server.spec.py"
BOARD_DOMAIN = "story_tests/show-boards/open-boards/open-boards.story.domain.spec.py"
BOARD_DOMAIN_TEXT = 'from space.kanban.story_test import load_shared, replay\n\nglobals().update(replay(load_shared(__file__, "open-boards"), DomainTier()))\n'
SESSION_FILE = f".sessions/{SESSION}/session.json"
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
    "cdd_guidance.practices.ddd.model.nodes:Aggregate",
    "cdd_guidance.practices.ddd.model.building_blocks:DomainClass",
    "cdd_guidance.practices.bdd.model.bdd_model:BddModel",
    "cdd_guidance.practices.bdd.model.nodes:Description",
    "cdd_guidance.practices.bdd.model.nodes:Context",
    "cdd_guidance.practices.bdd.model.nodes:Observation",
    "cdd_guidance.practices.ux.model.nodes:Screen",
)


class FailuresTold(logging.Handler):
    """What the server's log is told of each write a format failed, which a graph whose session has no live chat tells
    there instead of the chat."""

    def __init__(self) -> None:
        super().__init__()
        self.told: list[str] = []
        logging.getLogger("harness.graph.write_failures").addHandler(self)

    def emit(self, record: logging.LogRecord) -> None:
        self.told.append(record.getMessage())


class CodeProject:
    """A throwaway project holding one practice's file and the code file that writes the same node, whose node tools
    run on a cdd server's toolsets as an agent's chat calls them, with the code's format chosen for the fidelity that
    writes the code, beside the file's own format for its fidelity."""

    def __init__(self, files: dict[str, str], practice: str, chosen: dict[str, str]) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / SESSION
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        self.files = files
        for path, written in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(written, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})
        for fidelity, format in chosen.items():
            self.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": practice, "fidelity": fidelity, "format": format, "is_chosen": True})

    def call_from_chat(self, tool: str, **arguments: str) -> dict:
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call."""
        answered = self.server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    def answered_while_being_answered(self, tool: str, **arguments: str) -> None:
        """tool called as call_from_chat calls it, the call being the one answered while it runs, as the cdd server's
        chat calls are (``MCPServer.answer_for_chat``), so an edit that meets a hand edit reads it in and is made again on
        it; the drawings it leaves for after its answer are drawn before this returns."""
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True))
        try:
            with CALLS_BEING_ANSWERED.answering(call):
                self.server.answer(tool, call)
        finally:
            WRITES_AFTER_ANSWER.of(ToolCall({}, self.root).session.graph.changes).write_waiting()

    def lines_changed(self, file: str, moved_to: str = "") -> list[tuple[str, str]]:
        """Each line of file that differs from what it was written with, as it was and as it is, read at moved_to once an
        edit moved it there."""
        now = (self.root / (moved_to or file)).read_text(encoding="utf-8").splitlines()
        return [(before, after) for before, after in zip(self.files[file].splitlines(), now) if before != after]

    def members_held(self, path: str) -> list[tuple]:
        """The name and lines of each member the session's knowledge graph holds on the class at path."""
        graph = ToolCall({}, self.root).session.graph
        nodes = graph.practices.opened["clean_engineering"].reading.in_graph
        held = [(edge.child.type, edge.child.name, edge.child.source.file, edge.child.source.start_line) for oclass in nodes.nodes_at_path(path) for edge in nodes.edge_index.leaving(oclass) if edge.child.type in ("Property", "Operation")]
        return sorted(held, key=str)

    def members_read_again(self, path: str) -> list[tuple]:
        """The members the graph holds on the class at path once it reads every file again (``members_held``)."""
        ToolCall({}, self.root).session.graph.reads.refresh([str(self.root / file) for file in self.files], checks=False)
        return self.members_held(path)

    def nodes_held_in(self, file: str) -> list[tuple]:
        """The kind, name, path, lines and children of each node the session's knowledge graph reads from file."""
        graph = ToolCall({}, self.root).session.graph
        held = []
        for practice in graph.practices.opened.values():
            nodes = practice.reading.in_graph
            held.extend((node.type, node.name, node.path, node.source.start_line, node.source.end_line, [child.name for child in nodes.edge_index.direct_children(node)]) for node in nodes.nodes() if node.source is not None and node.source.file == file)
        return sorted(held, key=str)

    def nodes_read_again_in(self, file: str) -> list[tuple]:
        """The nodes the graph reads from file once it reads the file again (``nodes_held_in``)."""
        ToolCall({}, self.root).session.graph.reads.refresh([str(self.root / file)], checks=False)
        return self.nodes_held_in(file)

    def nodes_placed_in(self, file: str) -> list[tuple]:
        """The kind, name, path, children and every place of each node the session's knowledge graph places in file,
        its own file's or another format's, as one node written in a realization and in code is placed in both."""
        graph = ToolCall({}, self.root).session.graph
        held = []
        for practice in graph.practices.opened.values():
            nodes = practice.reading.in_graph
            for node in nodes.nodes():
                places = sorted((at.file, at.line, at.end_line) for at in node.places.values()) if node.source is not None and node.type != "File" else []
                if any(at[0] == file for at in places):
                    held.append((node.type, node.name, node.path, places, [child.name for child in nodes.edge_index.direct_children(node)]))
        return sorted(held, key=str)

    def nodes_placed_read_again_in(self, file: str) -> list[tuple]:
        """The nodes the graph places in file once it reads every file again (``nodes_placed_in``)."""
        ToolCall({}, self.root).session.graph.reads.refresh([str(self.root / each) for each in self.files], checks=False)
        return self.nodes_placed_in(file)

    def passed(self, format: str) -> int:
        return ToolCall({}, self.root).session.graph.changes.lowest_position_of(format)

    @property
    def last_change(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.last_position


TS_STORY_TEST = "story_tests/sell-books/fill-cart/add-book/add_book_story.test.ts"
# Where each story test stands once its story Add Book is renamed Add Title: the folder gives its path.
STORY_TEST_RENAMED = STORY_TEST.replace("/add-book/", "/add-title/")
TS_STORY_TEST_RENAMED = TS_STORY_TEST.replace("/add-book/", "/add-title/")
# The TypeScript story test of Add Book, its two scenarios parted by a blank line.
TS_STORY_TEST_TEXT = '''import { scenario, story } from "../../../story-test";

/**
 * Story: Add Book
 * Actor: Shopper
 */
story("Add Book", () => {
  scenario("Add one book", ({ when, then }) => {
    when("the Shopper adds a book", () => {
      throw new Error("not implemented");
    });
    then("the cart holds the book", () => {
      throw new Error("not implemented");
    });
  });

  scenario("Add two books", ({ when, then }) => {
    when("the Shopper adds two books", () => {
      throw new Error("not implemented");
    });
    then("the cart holds both", () => {
      throw new Error("not implemented");
    });
  });
});
'''
TS_SCENARIOS = "story_tests/sell-books/fill-cart/add-book/add_book_story.test.md"
# The scenarios file beside the TypeScript story test, which names its story and its scenarios.
TS_SCENARIOS_TEXT = """# Sub-epic: Fill Cart

## Story: Add Book

#### Scenario: Add one book

*When* the Shopper adds a book
*Then* the cart holds the book

#### Scenario: Add two books

*When* the Shopper adds two books
*Then* the cart holds both
"""
TS_FILES = {STORY_MAP: STORY_MAP_TEXT, TS_SCENARIOS: TS_SCENARIOS_TEXT, TS_STORY_TEST: TS_STORY_TEST_TEXT}
TS_CHOSEN = {"story_map": "markdown", "scenarios": "markdown", "acceptance_tests": "typescript"}
TS_GIVEN_HELD = "story_tests/sell-books/fill-cart/add-book/add_book_story.test.ts holds the story Add Book and its scenarios Add one book and Add two books, a blank line between them, beside the scenarios file that names them"

# A factory the aggregate's code declares and the domain model draws no card of, as the tactics fidelity adds one.
# The change log whose ChangeLog extends Ledger, declared in the same file, as Ticket mixes in TicketMoveTools in
# space/kanban/ticket.py; LEDGER_FLUSHED is the file once someone gave Ledger flush by hand (card cfdeb2b4f07b).
LEDGER = """class Ledger:
    \"\"\"What a change log keeps.\"\"\"

    def kept(self) -> int:
        return 0
"""
LEDGER_CODE_TEXT = CLASS_CODE_TEXT.replace("class ChangeLog:", f"{LEDGER}\n\nclass ChangeLog(Ledger):")
LEDGER_FLUSHED_TEXT = LEDGER_CODE_TEXT.replace("        return 0\n", "        return 0\n\n    def flush(self) -> None:\n        pass\n", 1)
# The change log once someone gave NodeChange an append of its own by hand (card 34030b28e0a1).
NODE_CHANGE_APPENDED_TEXT = CLASS_CODE_TEXT.replace("        self.position = position\n", "        self.position = position\n\n    def append(self) -> None:\n        pass\n", 1)

# The change log whose Ledger extends ChangeLog and Journal extends Ledger, two levels below it; JOURNAL_FLUSHED is the file
# once someone gave Journal flush by hand (card adbdfb982e64).
JOURNAL_CODE_TEXT = CLASS_CODE_TEXT + """

class Ledger(ChangeLog):
    \"\"\"A change log that keeps its changes.\"\"\"


class Journal(Ledger):
    \"\"\"A ledger kept by day.\"\"\"

    def kept(self) -> int:
        return 0
"""
JOURNAL_FLUSHED_TEXT = JOURNAL_CODE_TEXT.replace("        return 0\n", "        return 0\n\n    def flush(self) -> None:\n        pass\n", 1)
# The change log once someone wrote KeptChange, extending NodeChange, with an append of its own by hand (card adbdfb982e64).
KEPT_CHANGE_TEXT = CLASS_CODE_TEXT + """

class KeptChange(NodeChange):
    \"\"\"A change the log has kept.\"\"\"

    def append(self) -> None:
        pass
"""

ORDER_FACTORY = '''

@factory
class OrderFactory:
    """Module: Ordering | custom · Order"""

    lines: OrderLine

    def __init__(self, lines: OrderLine) -> None:
        self.lines = lines

    def order_for(self, bookId: BookId) -> Order:
        raise NotImplementedError
'''
AGGREGATE_WITH_FACTORY_TEXT = AGGREGATE_CODE_TEXT.rstrip("\n") + "\n" + ORDER_FACTORY
FACTORY_PATH = "ordering/order/order-factory"


# The describe of the spec change log in its code, and its two contexts, as the graph reads their paths.
SPEC_DESCRIBE = "change-log-spec/the-change-log-a-graph-keeps-its-edits-in"
APPENDED = f"{SPEC_DESCRIBE}/that-an-edit-is-appended"
WITHDRAWN = f"{SPEC_DESCRIBE}/that-an-edit-is-withdrawn"
APPENDED_BLOCK = """    with describe("that an edit is appended"):
        with it("should give the change the next position"):
            expect(ChangeLog().append(1)).to(equal(1))
"""
WITHDRAWN_BLOCK = """    with describe("that an edit is withdrawn"):
        with it("should drop the change"):
            pass
"""
# The two contexts of the spec change log as its realization draws them, by their paths under the realization's title.
REALIZED_APPENDED = "change-log/the-change-log-a-graph-keeps-its-edits-in/that-an-edit-is-appended"
REALIZED_WITHDRAWN = "change-log/the-change-log-a-graph-keeps-its-edits-in/that-an-edit-is-withdrawn"
# The spec change log with both its contexts, the second after a blank line.
# It imports `context` already: a block added in code imports the mamba name it opens, which BDD's own specs show.
SPEC_TWO_CONTEXTS_TEXT = f"{BDD_SPEC_CODE_TEXT}\n{WITHDRAWN_BLOCK}".replace("from mamba import describe, it", "from mamba import context, describe, it")


# The story Place Order, its scenarios file and its page-tier story test, run by vitest on the page's own components: the
# story is the describe at its top, the scenario the describe inside it, and each of the scenario's steps one it.
PAGE_MAP_TEXT = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n"
PAGE_FOLDER = "story_tests/sell-books/take-orders/place-order"
PAGE_SCENARIOS = f"{PAGE_FOLDER}/place_order_story.test.md"
PAGE_SCENARIOS_TEXT = """## Story: Place Order

#### Scenario: Order one book

*Given* a basket with no book
*When* the Customer adds one book
*Then* the basket holds one book
"""
PAGE_TEST = f"{PAGE_FOLDER}/place-order.story.ui.test.tsx"
PAGE_TEST_TEXT = """import { describe, expect, it } from 'vitest'

describe('Place Order', () => {
  describe('Order one book', () => {
    it('Given a basket with no book', () => {
      basket = new Basket()
    })
    it('When the Customer adds one book', () => {
      basket.add(BOOK)
    })
    it('Then the basket holds one book', () => {
      expect(basket.count).toBe(1)
    })
  })
})
"""
PAGE_FILES = {STORY_MAP: PAGE_MAP_TEXT, PAGE_SCENARIOS: PAGE_SCENARIOS_TEXT, PAGE_TEST: PAGE_TEST_TEXT}
PAGE_SCENARIO = "sell-books/take-orders/place-order/order-one-book"
# Each example's node tool and its arguments, and where its page-tier story test stands after it: a story renamed takes
# its story tests to the folder of its new name.
PAGE_EDITS = {
    "example-1": ("story.rename", {"file": STORY_MAP, "read_path": "sell-books/take-orders/place-order", "name": "Place An Order"}, PAGE_TEST.replace("/place-order/", "/place-an-order/")),
    "example-2": ("scenario.rename", {"file": PAGE_SCENARIOS, "read_path": PAGE_SCENARIO, "name": "Order a book"}, PAGE_TEST),
    "example-3": ("step.rename", {"file": PAGE_SCENARIOS, "read_path": f"{PAGE_SCENARIO}/step-3", "name": "the basket holds a book"}, PAGE_TEST),
    "example-4": ("scenario.new_step", {"file": PAGE_SCENARIOS, "read_path": PAGE_SCENARIO, "step_type": "then", "text": "the basket shows its total"}, PAGE_TEST),
}
# What each example writes in the page-tier story test: each line changed, as it was and as it is; the step added, its
# lines put in after the scenario's last it.
PAGE_WRITTEN = {
    "example-1": [("describe('Place Order', () => {", "describe('Place An Order', () => {")],
    "example-2": [("  describe('Order one book', () => {", "  describe('Order a book', () => {")],
    "example-3": [("    it('Then the basket holds one book', () => {", "    it('Then the basket holds a book', () => {")],
    "example-4": ["    it('And the basket shows its total', async () => {", '      throw new Error("not implemented");', "    })"],
}


# The change log whose append takes a parameter `before` its body reads, beside a spec of the project that imports
# `before` from mamba, and the graph that imports ChangeLog alone from it (card 3558b4728417): the Python code writer
# imports what a base or a type names, joined to an import of its module the file has, wraps the doc comment it writes,
# and imports no parameter it took off.
CHANGE_LOG_BEFORE_TEXT = CLASS_CODE_TEXT.replace(
    "    def append(self, change: NodeChange) -> NodeChange:\n        return self._write(change)\n",
    "    def append(self, change: NodeChange, before: int = 0) -> NodeChange:\n        return self._write(change) if before >= 0 else change\n",
)
EDITED_GRAPH_TEXT = CLASS_USER_TEXT.replace("    def edited(self, change):\n", "    def edited(self, change) -> None:\n")
IMPORTS_SPEC = "harness/graph/change_log_spec.py"
IMPORTS_SPEC_TEXT = """from mamba import before, describe, it


with describe("the change log"):
    with before.each:
        self.kept = 0

    with it("should keep a change"):
        pass
"""
IMPORTS_FILES = {CLASS_CODE: CHANGE_LOG_BEFORE_TEXT, CLASS_USER: EDITED_GRAPH_TEXT, IMPORTS_SPEC: IMPORTS_SPEC_TEXT}
LONG_DESCRIPTION = (
    "The session's record of every edit, kept in the order the edits were made, so each format writes them in that order "
    "and a format that falls behind takes up the edits it has not written yet from the position it passed last."
)
# EditedGraph reading ChangeLog only in its annotations, imported under `if TYPE_CHECKING:`.
TYPE_CHECKED_GRAPH_TEXT = '''"""A graph that keeps its edits."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.graph.change_log import ChangeLog


class EditedGraph:
    """A graph whose edits a change log keeps."""

    def __init__(self, changes: ChangeLog) -> None:
        self.changes = changes

    def edited(self, change) -> None:
        return self.changes.append(change)
'''
# EditedGraph importing ChangeLog by a relative import.
RELATIVE_GRAPH_TEXT = EDITED_GRAPH_TEXT.replace("from harness.graph.change_log import ChangeLog\n", "from .change_log import ChangeLog\n")
# EditedGraph importing five names of the change log's module on one line, which one more name takes past 120 columns.
LONG_IMPORT = "from harness.graph.change_log import ChangeLog, ChangeLogPersistence, ChangeLogReplay, ChangeLogWriter, KeptChange\n"
LONG_IMPORT_GRAPH_TEXT = EDITED_GRAPH_TEXT.replace("from harness.graph.change_log import ChangeLog\n", LONG_IMPORT)
# The files of each example that edits files other than IMPORTS_FILES.
IMPORTS_FILES_OF = {
    "example-5": {**IMPORTS_FILES, CLASS_USER: TYPE_CHECKED_GRAPH_TEXT},
    "example-6": {**IMPORTS_FILES, CLASS_USER: RELATIVE_GRAPH_TEXT},
    "example-8": {**IMPORTS_FILES, CLASS_USER: LONG_IMPORT_GRAPH_TEXT},
}
# A description holding a list and a block of code, each line of which is a line of its own.
LISTED_DESCRIPTION = "The session's record of every edit.\n\nIt keeps:\n- each change, in the order made\n- the formats that passed it\n\n```\nlog.append(change)\nlog.synch()\n```"
# Each example's node tool and its arguments.
IMPORTS_EDITS = {
    "example-1": ("ooad-class.set_bases", {"file": CLASS_CODE, "read_path": "graph/change-log", "bases": ["TypedDict"]}),
    "example-2": ("ooad-class.edit_member", {"file": CLASS_USER, "read_path": "graph/edited-graph", "member": "graph/edited-graph/edited", "declaration": "edited(change: NodeChange): None"}),
    "example-3": ("ooad-class.edit_description", {"file": CLASS_CODE, "read_path": "graph/change-log", "description": LONG_DESCRIPTION}),
    "example-4": ("ooad-class.edit_member", {"file": CLASS_CODE, "read_path": "graph/change-log", "member": "graph/change-log/append", "declaration": "append(change: NodeChange): NodeChange"}),
    "example-5": ("ooad-class.edit_member", {"file": CLASS_USER, "read_path": "graph/edited-graph", "member": "graph/edited-graph/edited", "declaration": "edited(change: NodeChange): None"}),
    "example-6": ("ooad-class.edit_member", {"file": CLASS_USER, "read_path": "graph/edited-graph", "member": "graph/edited-graph/edited", "declaration": "edited(change: NodeChange): None"}),
    "example-7": ("ooad-class.edit_description", {"file": CLASS_CODE, "read_path": "graph/change-log", "description": LISTED_DESCRIPTION}),
    "example-8": ("ooad-class.edit_member", {"file": CLASS_USER, "read_path": "graph/edited-graph", "member": "graph/edited-graph/edited", "declaration": "edited(change: NodeChange): None"}),
}
# What each example leaves its file holding.
IMPORTS_WRITTEN = {
    "example-1": CHANGE_LOG_BEFORE_TEXT.replace('"""The change log."""\n', '"""The change log."""\n\nfrom typing import TypedDict\n', 1).replace("class ChangeLog:", "class ChangeLog(TypedDict):"),
    "example-2": EDITED_GRAPH_TEXT.replace("import ChangeLog\n", "import ChangeLog, NodeChange\n").replace("    def edited(self, change) -> None:", "    def edited(self, change: NodeChange) -> None:"),
    "example-3": CHANGE_LOG_BEFORE_TEXT.replace(
        '    """The session\'s record of every edit."""',
        '    """The session\'s record of every edit, kept in the order the edits were made, so each format writes them in that\n'
        '    order and a format that falls behind takes up the edits it has not written yet from the position it passed last."""',
    ),
    "example-4": CLASS_CODE_TEXT.replace("        return self._write(change)\n", "        return self._write(change) if before >= 0 else change\n", 1),
    "example-5": TYPE_CHECKED_GRAPH_TEXT.replace("    from harness.graph.change_log import ChangeLog\n", "    from harness.graph.change_log import ChangeLog, NodeChange\n").replace(
        "    def edited(self, change) -> None:", "    def edited(self, change: NodeChange) -> None:"
    ),
    "example-6": RELATIVE_GRAPH_TEXT.replace("import ChangeLog\n", "import ChangeLog, NodeChange\n").replace("    def edited(self, change) -> None:", "    def edited(self, change: NodeChange) -> None:"),
    "example-7": CHANGE_LOG_BEFORE_TEXT.replace(
        '    """The session\'s record of every edit."""',
        '    """The session\'s record of every edit.\n\n    It keeps:\n    - each change, in the order made\n    - the formats that passed it\n\n    ```\n    log.append(change)\n    log.synch()\n    ```"""',
    ),
    "example-8": LONG_IMPORT_GRAPH_TEXT.replace(
        LONG_IMPORT,
        "from harness.graph.change_log import (\n    ChangeLog,\n    ChangeLogPersistence,\n    ChangeLogReplay,\n    ChangeLogWriter,\n    KeptChange,\n    NodeChange,\n)\n",
    ).replace("    def edited(self, change) -> None:", "    def edited(self, change: NodeChange) -> None:"),
}
# What the graph reads back as the description of each example's class, where the example says it reads it back.
IMPORTS_READ_BACK = {"example-7": LISTED_DESCRIPTION}


def _class_read_back(text: str, name: str):
    """The class called name as the code text declares it, read as the graph reads Python code."""
    model = CleanEngineering().formats.adapter_class("python")().parse(text)
    return next(each for each in model.every_class() if each.name == name)


# Story: Write Node Edit To Code
# Actor: Agent
with story("Write Node Edit To Code"):
    with scenario("Each practice writes its node's edit on the node's own lines in its code file | Stories | story Add Book | story_tests/sell-books/fill-cart/add-book/add_book_story.test.py"):
        with given("the code format is active for the Stories practice"):
            self.project = CodeProject({STORY_MAP: STORY_MAP_TEXT, STORY_TEST: STORY_TEST_TEXT}, "stories", {"story_map": "markdown", "acceptance_tests": "python"})
        with and_("story_tests/sell-books/fill-cart/add-book/add_book_story.test.py holds the story Add Book on its own lines"):
            pass
        with when("the Agent renames the story Add Book through its node tool"):
            # Agent -> story.rename -> PersistentNode.persist(change) -> Story.code_edit_written("python", change)
            #   -> StoryNode.rendered_in_code -> PythonStory.span_edited -> StoryTestBlock.rendered_over -> ChangeLog.passed("python")
            self.project.call_from_chat("story.rename", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", name="Add Title")
        with then("story_tests/sell-books/fill-cart/add-book/add_book_story.test.py holds the new name on the story's own lines, in the folder of its new path"):
            expect(self.project.lines_changed(STORY_TEST, moved_to=STORY_TEST_RENAMED)).to(equal([("# Story: Add Book", "# Story: Add Title"), ('with story("Add Book"):', 'with story("Add Title"):')]))
        with and_("every other line of the story test is as it was"):
            expect(len((self.project.root / STORY_TEST_RENAMED).read_text(encoding="utf-8").splitlines())).to(equal(len(STORY_TEST_TEXT.splitlines())))
        with and_("the code format has passed the rename in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A story test in TypeScript writes its node's edit by rendering the block that holds it through the TypeScript adapter | renames to Add Title | story Add Book | Story: Add Title on its doc comment and story('Add Title', () => { in place of its call"):
        with given("the typescript format is active for the story tests of the Stories practice"):
            self.project = CodeProject(TS_FILES, "stories", TS_CHOSEN)
        with and_(TS_GIVEN_HELD):
            pass
        with when("the Agent renames to Add Title the story Add Book through its node tool"):
            # Agent -> story.rename -> PersistentNode.persist(change) -> Story.code_edit_written("typescript", change) -> StoryNode.rendered_in_code
            #   -> OpenedStoryMap.code_places_of -> BraceStory.span_edited -> StoryTestBlock.rendered_over -> ChangeLog.passed("typescript")
            self.project.call_from_chat("story.rename", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", name="Add Title")
        with then("the story test holds Story: Add Title on its doc comment and story('Add Title', () => { in place of its call"):
            expect(self.project.lines_changed(TS_STORY_TEST, moved_to=TS_STORY_TEST_RENAMED)).to(equal([(" * Story: Add Book", " * Story: Add Title"), ('story("Add Book", () => {', "story('Add Title', () => {")]))
        with and_("every other line of the story test is as it was"):
            expect(len((self.project.root / TS_STORY_TEST_RENAMED).read_text(encoding="utf-8").splitlines())).to(equal(len(TS_STORY_TEST_TEXT.splitlines())))
        with and_("the typescript format has passed the edit in the Change Log"):
            expect(self.project.passed("typescript")).to(equal(self.project.last_change))

    with scenario("A story test in TypeScript writes its node's edit by rendering the block that holds it through the TypeScript adapter | changes to the actor Buyer | story Add Book | Actor: Buyer on its doc comment"):
        with given("the typescript format is active for the story tests of the Stories practice"):
            self.project = CodeProject(TS_FILES, "stories", TS_CHOSEN)
        with and_(TS_GIVEN_HELD):
            pass
        with when("the Agent changes to the actor Buyer the story Add Book through its node tool"):
            # Agent -> story.change_actor -> PersistentNode.persist(change) -> Story.code_edit_written("typescript", change) -> StoryNode.rendered_in_code
            #   -> OpenedStoryMap.code_places_of -> BraceStory.span_edited -> StoryTestBlock.rendered_over -> ChangeLog.passed("typescript")
            self.project.call_from_chat("story.change_actor", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", actor="Buyer")
        with then("the story test holds Actor: Buyer on its doc comment"):
            expect(self.project.lines_changed(TS_STORY_TEST)).to(equal([(" * Actor: Shopper", " * Actor: Buyer")]))
        with and_("every other line of the story test is as it was"):
            expect(len((self.project.root / TS_STORY_TEST).read_text(encoding="utf-8").splitlines())).to(equal(len(TS_STORY_TEST_TEXT.splitlines())))
        with and_("the typescript format has passed the edit in the Change Log"):
            expect(self.project.passed("typescript")).to(equal(self.project.last_change))

    with scenario("A story test in TypeScript writes its node's edit by rendering the block that holds it through the TypeScript adapter | renames to Add a book | scenario Add one book | scenario('Add a book', ({ when, then }) => { in place of its call, its callback kept"):
        with given("the typescript format is active for the story tests of the Stories practice"):
            self.project = CodeProject(TS_FILES, "stories", TS_CHOSEN)
        with and_(TS_GIVEN_HELD):
            pass
        with when("the Agent renames to Add a book the scenario Add one book through its node tool"):
            # Agent -> scenario.rename -> PersistentNode.persist(change) -> Scenario.code_edit_written("typescript", change) -> StoryNode.rendered_in_code
            #   -> OpenedStoryMap.code_places_of -> BraceScenario.span_edited -> StoryTestBlock.rendered_over -> ChangeLog.passed("typescript")
            self.project.call_from_chat("scenario.rename", file=TS_SCENARIOS, read_path="sell-books/fill-cart/add-book/add-one-book", name="Add a book")
        with then("the story test holds scenario('Add a book', ({ when, then }) => { in place of its call, its callback kept"):
            expect(self.project.lines_changed(TS_STORY_TEST)).to(equal([('  scenario("Add one book", ({ when, then }) => {', "  scenario('Add a book', ({ when, then }) => {")]))
        with and_("every other line of the story test is as it was"):
            expect(len((self.project.root / TS_STORY_TEST).read_text(encoding="utf-8").splitlines())).to(equal(len(TS_STORY_TEST_TEXT.splitlines())))
        with and_("the typescript format has passed the edit in the Change Log"):
            expect(self.project.passed("typescript")).to(equal(self.project.last_change))

    with scenario("A story test in TypeScript writes its node's edit by rendering the block that holds it through the TypeScript adapter | adds the scenario Add no book to | story Add Book | scenario('Add no book', ({ given, when, then }) => { and its closing after its last scenario, a blank line above"):
        with given("the typescript format is active for the story tests of the Stories practice"):
            self.project = CodeProject(TS_FILES, "stories", TS_CHOSEN)
        with and_(TS_GIVEN_HELD):
            pass
        with when("the Agent adds the scenario Add no book to the story Add Book through its node tool"):
            # Agent -> story.new_scenario -> PersistentNode.persist(change) -> Story.code_edit_written("typescript", change) -> StoryNode.put_in_code
            #   -> OpenedStoryMap.code_places_of -> BraceStory.span_edited -> StoryTestBlock.rendered_over -> ChangeLog.passed("typescript")
            self.project.call_from_chat("story.new_scenario", file=TS_SCENARIOS, read_path="sell-books/fill-cart/add-book", name="Add no book")
        with then("the story test holds scenario('Add no book', ({ given, when, then }) => { and its closing after its last scenario, a blank line above"):
            written = (self.project.root / TS_STORY_TEST).read_text(encoding="utf-8").splitlines()
            expect(written[len(TS_STORY_TEST_TEXT.splitlines()) - 1:-1]).to(equal(["", "  scenario('Add no book', ({ given, when, then }) => {", "  });"]))
        with and_("every other line of the story test is as it was"):
            written = (self.project.root / TS_STORY_TEST).read_text(encoding="utf-8").splitlines()
            expect([*written[:len(TS_STORY_TEST_TEXT.splitlines()) - 1], written[-1]]).to(equal(TS_STORY_TEST_TEXT.splitlines()))
        with and_("the typescript format has passed the edit in the Change Log"):
            expect(self.project.passed("typescript")).to(equal(self.project.last_change))

    with scenario("A story test in TypeScript writes its node's edit by rendering the block that holds it through the TypeScript adapter | moves before the scenario Add one book | scenario Add two books | the block of Add two books above the block of Add one book, every line of each as it was and the blank line between them kept"):
        with given("the typescript format is active for the story tests of the Stories practice"):
            self.project = CodeProject(TS_FILES, "stories", TS_CHOSEN)
        with and_(TS_GIVEN_HELD):
            pass
        with when("the Agent moves before the scenario Add one book the scenario Add two books through its node tool"):
            # Agent -> scenario.move_before -> PersistentNode.persist(change) -> Scenario.code_edit_written("typescript", change) -> StoryNode.moved_in_code
            #   -> OpenedStoryMap.code_places_of -> BraceStory.span_edited(parts_moved) -> NodeLines.rendered_over -> ChangeLog.passed("typescript")
            self.project.call_from_chat("scenario.move_before", file=TS_SCENARIOS, read_path="sell-books/fill-cart/add-book/add-two-books", other={"file": TS_SCENARIOS, "read_path": "sell-books/fill-cart/add-book/add-one-book"})
        with then("the story test holds the block of Add two books above the block of Add one book, every line of each as it was and the blank line between them kept"):
            held = TS_STORY_TEST_TEXT.splitlines()
            expect((self.project.root / TS_STORY_TEST).read_text(encoding="utf-8").splitlines()).to(equal([*held[:7], *held[16:24], "", *held[7:15], *held[24:]]))
        with and_("every other line of the story test is as it was"):
            expect(len((self.project.root / TS_STORY_TEST).read_text(encoding="utf-8").splitlines())).to(equal(len(TS_STORY_TEST_TEXT.splitlines())))
        with and_("the typescript format has passed the edit in the Change Log"):
            expect(self.project.passed("typescript")).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its code file | Clean Engineering | class ChangeLog | harness/graph/change_log.py"):
        with given("the code format is active for the Clean Engineering practice"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MODEL_TEXT, CLASS_CODE: CLASS_CODE_TEXT, CLASS_USER: CLASS_USER_TEXT}, "clean_engineering", {"model": "markdown", "code": "python"})
        with and_("harness/graph/change_log.py holds the class ChangeLog on its own lines"):
            pass
        with when("the Agent renames the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename -> PersistentNode.persist(change) -> CodeClass.renamed_on_own_lines
            #   -> PersistentNode._span_rendered("python", place, "rename") -> CodeClass.span_read -> OoadClass.span_edited
            #   -> CodeClass.span_render -> NodeLines.rendered_over -> PersistentNode.references_renamed -> NamedLines.renamed_on
            #   -> PersistentNode.write_in("markdown", change) -> MarkdownOoadClass.renamed_on_own_lines -> ChangeLog.passed
            self.project.call_from_chat("ooad-class.rename", file=CLASS_CODE, read_path="graph/change-log", name="ChangeJournal")
        with then("harness/graph/change_log.py holds the new name on the class's own lines"):
            expect(self.project.lines_changed(CLASS_CODE)).to(equal([("class ChangeLog:", "class ChangeJournal:")]))
        with and_("every other line of harness/graph/change_log.py is as it was"):
            expect(len((self.project.root / CLASS_CODE).read_text(encoding="utf-8").splitlines())).to(equal(len(CLASS_CODE_TEXT.splitlines())))
        with and_("the code format has passed the rename in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))
        with and_("every line the graph links to the class in other code names the new name"):
            expect(self.project.lines_changed(CLASS_USER)).to(equal([("from harness.graph.change_log import ChangeLog", "from harness.graph.change_log import ChangeJournal"), ("        self.changes = ChangeLog()", "        self.changes = ChangeJournal()")]))
        with and_("the model document's card names the new name"):
            expect(self.project.lines_changed(CLASS_MODEL)).to(equal([("## ChangeLog", "## ChangeJournal"), ("The session's record of every edit, see [ChangeLog](#changelog).", "The session's record of every edit, see [ChangeJournal](#changejournal).")]))

    with scenario("A DDD class's stereotypes are written into its code as decorators by rendering the class through the code format's adapter | makes an entity of | value object OrderLine | .context/domain-model.md | @value_object | the decorator @entity, its identity orderLineId: OrderLineId first among its properties | #### OrderLine <<Entity>> as its heading and + orderLineId: OrderLineId as its first property"):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics"):
            self.project = CodeProject({DOMAIN_MODEL: DOMAIN_MODEL_TEXT, AGGREGATE_CODE: AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", {"model": "markdown", "tactics": "python"})
        with and_("ordering/order/order.py declares the value object OrderLine under the decorators @value_object, and .context/domain-model.md holds its card"):
            pass
        with when("the Agent makes an entity of the value object OrderLine through its node tool, naming it by .context/domain-model.md"):
            # Agent -> domain-class.set_stereotypes -> PersistentNode.rendered -> DomainClass.span_read / PythonClass.span_read
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> ChangeLog.passed("python")
            self.project.call_from_chat("domain-class.set_stereotypes", file=DOMAIN_MODEL, read_path="ordering/order/order-line", stereotypes=['Entity'])
        with then("ordering/order/order.py declares the value object OrderLine under the decorator @entity, its identity orderLineId: OrderLineId first among its properties, every other line as it was, as the python format's adapter renders the edited class"):
            code = (self.project.root / AGGREGATE_CODE).read_text(encoding="utf-8")
            expect(code).to(equal(AGGREGATE_CODE_TEXT.replace('@value_object\nclass OrderLine:', '@entity\nclass OrderLine:').replace('    title: Title\n', '    orderLineId: OrderLineId\n    title: Title\n')))
        with and_(".context/domain-model.md writes the value object OrderLine's card with #### OrderLine <<Entity>> as its heading and + orderLineId: OrderLineId as its first property"):
            card = (self.project.root / DOMAIN_MODEL).read_text(encoding="utf-8")
            expect(card).to(equal(DOMAIN_MODEL_TEXT.replace('#### OrderLine <<Value Object>>\n', '#### OrderLine <<Entity>>\n').replace('+ title: Title\n', '+ orderLineId: OrderLineId\n+ title: Title\n')))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))
        with and_("the knowledge graph holds the class, and the building block it is, as a fresh read of ordering/order/order.py does"):
            expect(self.project.nodes_held_in(AGGREGATE_CODE)).to(equal(self.project.nodes_read_again_in(AGGREGATE_CODE)))

    with scenario("A DDD class's stereotypes are written into its code as decorators by rendering the class through the code format's adapter | makes a domain service of | repository OrderRepository | .context/domain-model.md | @repository | the decorator @domain_service | #### OrderRepository <<Domain Service>> as its heading"):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics"):
            self.project = CodeProject({DOMAIN_MODEL: DOMAIN_MODEL_TEXT, AGGREGATE_CODE: AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", {"model": "markdown", "tactics": "python"})
        with and_("ordering/order/order.py declares the repository OrderRepository under the decorators @repository, and .context/domain-model.md holds its card"):
            pass
        with when("the Agent makes a domain service of the repository OrderRepository through its node tool, naming it by .context/domain-model.md"):
            # Agent -> domain-class.set_stereotypes -> PersistentNode.rendered -> DomainClass.span_read / PythonClass.span_read
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> ChangeLog.passed("python")
            self.project.call_from_chat("domain-class.set_stereotypes", file=DOMAIN_MODEL, read_path="ordering/order/order-repository", stereotypes=['Domain Service'])
        with then("ordering/order/order.py declares the repository OrderRepository under the decorator @domain_service, every other line as it was, as the python format's adapter renders the edited class"):
            code = (self.project.root / AGGREGATE_CODE).read_text(encoding="utf-8")
            expect(code).to(equal(AGGREGATE_CODE_TEXT.replace('@repository\nclass OrderRepository:', '@domain_service\nclass OrderRepository:')))
        with and_(".context/domain-model.md writes the repository OrderRepository's card with #### OrderRepository <<Domain Service>> as its heading"):
            expect(self.project.lines_changed(DOMAIN_MODEL)).to(equal([('#### OrderRepository <<Repository>>', '#### OrderRepository <<Domain Service>>')]))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))
        with and_("the knowledge graph holds the class, and the building block it is, as a fresh read of ordering/order/order.py does"):
            expect(self.project.nodes_held_in(AGGREGATE_CODE)).to(equal(self.project.nodes_read_again_in(AGGREGATE_CODE)))

    with scenario("A DDD class's stereotypes are written into its code as decorators by rendering the class through the code format's adapter | makes an entity of | value object OrderLine | ordering/order/order.py | @value_object | the decorator @entity, its identity orderLineId: OrderLineId first among its properties | #### OrderLine <<Entity>> as its heading and + orderLineId: OrderLineId as its first property"):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics"):
            self.project = CodeProject({DOMAIN_MODEL: DOMAIN_MODEL_TEXT, AGGREGATE_CODE: AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", {"model": "markdown", "tactics": "python"})
        with and_("ordering/order/order.py declares the value object OrderLine under the decorators @value_object, and .context/domain-model.md holds its card"):
            pass
        with when("the Agent makes an entity of the value object OrderLine through its node tool, naming it by ordering/order/order.py"):
            # Agent -> domain-class.set_stereotypes -> PersistentNode.rendered -> DomainClass.span_read / PythonClass.span_read
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> ChangeLog.passed("python")
            self.project.call_from_chat("domain-class.set_stereotypes", file=AGGREGATE_CODE, read_path="ordering/order/order-line", stereotypes=['Entity'])
        with then("ordering/order/order.py declares the value object OrderLine under the decorator @entity, its identity orderLineId: OrderLineId first among its properties, every other line as it was, as the python format's adapter renders the edited class"):
            code = (self.project.root / AGGREGATE_CODE).read_text(encoding="utf-8")
            expect(code).to(equal(AGGREGATE_CODE_TEXT.replace('@value_object\nclass OrderLine:', '@entity\nclass OrderLine:').replace('    title: Title\n', '    orderLineId: OrderLineId\n    title: Title\n')))
        with and_(".context/domain-model.md writes the value object OrderLine's card with #### OrderLine <<Entity>> as its heading and + orderLineId: OrderLineId as its first property"):
            card = (self.project.root / DOMAIN_MODEL).read_text(encoding="utf-8")
            expect(card).to(equal(DOMAIN_MODEL_TEXT.replace('#### OrderLine <<Value Object>>\n', '#### OrderLine <<Entity>>\n').replace('+ title: Title\n', '+ orderLineId: OrderLineId\n+ title: Title\n')))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))
        with and_("the knowledge graph holds the class, and the building block it is, as a fresh read of ordering/order/order.py does"):
            expect(self.project.nodes_held_in(AGGREGATE_CODE)).to(equal(self.project.nodes_read_again_in(AGGREGATE_CODE)))

    with scenario("A tactical building block code declares is edited by rendering its declaration through the code format's adapter | renames to OrderMaker | class OrderMaker: in place of class OrderFactory:"):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics"):
            self.project = CodeProject({DOMAIN_MODEL: DOMAIN_MODEL_TEXT, AGGREGATE_CODE: AGGREGATE_WITH_FACTORY_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", {"model": "markdown", "tactics": "python"})
        with and_("ordering/order/order.py declares the factory OrderFactory under @factory, and .context/domain-model.md holds no card of it"):
            pass
        with when('the Agent renames to OrderMaker the factory OrderFactory through its node tool, naming it by ordering/order/order.py'):
            # Agent -> domain-class.rename -> DomainClass.renamed_on_own_lines -> NodeNames.call(declared class)
            #   -> PythonClass.span_read -> DomainClass.span_edited -> NodeLines.rendered_over -> DomainClass.span_taken
            self.project.call_from_chat("domain-class.rename", file=AGGREGATE_CODE, read_path=FACTORY_PATH, name="OrderMaker")
        with then("ordering/order/order.py declares class OrderMaker: in place of class OrderFactory:, every other line as it was, as the python format's adapter renders the edited class"):
            code = (self.project.root / AGGREGATE_CODE).read_text(encoding="utf-8")
            expect(code).to(equal(AGGREGATE_WITH_FACTORY_TEXT.replace('class OrderFactory:', 'class OrderMaker:')))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))
        with and_("the knowledge graph holds the class, and the building block it is, as a fresh read of ordering/order/order.py does"):
            expect(self.project.nodes_held_in(AGGREGATE_CODE)).to(equal(self.project.nodes_read_again_in(AGGREGATE_CODE)))

    with scenario("A tactical building block code declares is edited by rendering its declaration through the code format's adapter | sets the base Maker of | class OrderFactory(Maker):"):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics"):
            self.project = CodeProject({DOMAIN_MODEL: DOMAIN_MODEL_TEXT, AGGREGATE_CODE: AGGREGATE_WITH_FACTORY_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", {"model": "markdown", "tactics": "python"})
        with and_("ordering/order/order.py declares the factory OrderFactory under @factory, and .context/domain-model.md holds no card of it"):
            pass
        with when('the Agent sets the base Maker of the factory OrderFactory through its node tool, naming it by ordering/order/order.py'):
            # Agent -> domain-class.set_bases -> PersistentNode.rendered
            #   -> PythonClass.span_read -> DomainClass.span_edited -> NodeLines.rendered_over -> DomainClass.span_taken
            self.project.call_from_chat("domain-class.set_bases", file=AGGREGATE_CODE, read_path=FACTORY_PATH, bases=["Maker"])
        with then("ordering/order/order.py declares class OrderFactory(Maker):, every other line as it was, as the python format's adapter renders the edited class"):
            code = (self.project.root / AGGREGATE_CODE).read_text(encoding="utf-8")
            expect(code).to(equal(AGGREGATE_WITH_FACTORY_TEXT.replace('class OrderFactory:', 'class OrderFactory(Maker):')))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))
        with and_("the knowledge graph holds the class, and the building block it is, as a fresh read of ordering/order/order.py does"):
            expect(self.project.nodes_held_in(AGGREGATE_CODE)).to(equal(self.project.nodes_read_again_in(AGGREGATE_CODE)))

    with scenario("A tactical building block code declares is edited by rendering its declaration through the code format's adapter | makes a domain service of | @domain_service in place of @factory"):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics"):
            self.project = CodeProject({DOMAIN_MODEL: DOMAIN_MODEL_TEXT, AGGREGATE_CODE: AGGREGATE_WITH_FACTORY_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", {"model": "markdown", "tactics": "python"})
        with and_("ordering/order/order.py declares the factory OrderFactory under @factory, and .context/domain-model.md holds no card of it"):
            pass
        with when('the Agent makes a domain service of the factory OrderFactory through its node tool, naming it by ordering/order/order.py'):
            # Agent -> domain-class.set_stereotypes -> PersistentNode.rendered -> DddReading.block_retyped
            #   -> PythonClass.span_read -> DomainClass.span_edited -> NodeLines.rendered_over -> DomainClass.span_taken
            self.project.call_from_chat("domain-class.set_stereotypes", file=AGGREGATE_CODE, read_path=FACTORY_PATH, stereotypes=["Domain Service"])
        with then("ordering/order/order.py declares @domain_service in place of @factory, every other line as it was, as the python format's adapter renders the edited class"):
            code = (self.project.root / AGGREGATE_CODE).read_text(encoding="utf-8")
            expect(code).to(equal(AGGREGATE_WITH_FACTORY_TEXT.replace('@factory\nclass OrderFactory:', '@domain_service\nclass OrderFactory:')))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))
        with and_("the knowledge graph holds the class, and the building block it is, as a fresh read of ordering/order/order.py does"):
            expect(self.project.nodes_held_in(AGGREGATE_CODE)).to(equal(self.project.nodes_read_again_in(AGGREGATE_CODE)))

    with scenario('A building block code declares refuses an edit its files cannot hold | writes a description of | factory OrderFactory | , and .context/domain-model.md holds no card of it, so no file holds its description'):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics"):
            self.project = CodeProject({DOMAIN_MODEL: DOMAIN_MODEL_TEXT, AGGREGATE_CODE: AGGREGATE_WITH_FACTORY_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", {"model": "markdown", "tactics": "python"})
        with and_('ordering/order/order.py declares the factory OrderFactory, and .context/domain-model.md holds no card of it, so no file holds its description'):
            pass
        with when('the Agent writes a description of the factory OrderFactory through its node tool, naming it by ordering/order/order.py'):
            # Agent -> domain-class.edit_description -> PersistentNode.rendered -> DomainClass.span_taken -> OwnLinesNotWritten
            try:
                self.project.call_from_chat("domain-class.edit_description", file=AGGREGATE_CODE, read_path=FACTORY_PATH, description="Makes an order for a book.")
                self.refused = ""
            except OwnLinesNotWritten as refusal:
                self.refused = str(refusal)
        with then('the node tool refuses the edit, naming the factory OrderFactory and the edit'):
            expect(self.refused).to(contain("cannot write the edit_description of DomainClass OrderFactory"))
        with and_("ordering/order/order.py and .context/domain-model.md are as they were"):
            expect((self.project.lines_changed(AGGREGATE_CODE), self.project.lines_changed(DOMAIN_MODEL))).to(equal(([], [])))

    with scenario('A building block code declares refuses an edit its files cannot hold | adds the member quantity: int to | value object OrderLine | , which the graph reads from its code and cannot read again from its card'):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics"):
            self.project = CodeProject({DOMAIN_MODEL: DOMAIN_MODEL_TEXT, AGGREGATE_CODE: AGGREGATE_WITH_FACTORY_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", {"model": "markdown", "tactics": "python"})
        with and_('ordering/order/order.py declares the value object OrderLine, which the graph reads from its code and cannot read again from its card'):
            pass
        with when('the Agent adds the member quantity: int to the value object OrderLine through its node tool, naming it by ordering/order/order.py'):
            # Agent -> domain-class.new_member -> PersistentNode.rendered -> DomainClass.span_taken -> OwnLinesNotWritten
            try:
                self.project.call_from_chat("domain-class.new_member", file=AGGREGATE_CODE, read_path="ordering/order/order-line", declaration="quantity: int")
                self.refused = ""
            except OwnLinesNotWritten as refusal:
                self.refused = str(refusal)
        with then('the node tool refuses the edit, naming the value object OrderLine and the edit'):
            expect(self.refused).to(contain("cannot write the add of DomainClass OrderLine"))
        with and_("ordering/order/order.py and .context/domain-model.md are as they were"):
            expect((self.project.lines_changed(AGGREGATE_CODE), self.project.lines_changed(DOMAIN_MODEL))).to(equal(([], [])))

    with scenario("Each practice writes its node's edit on the node's own lines in its code file | BDD | spec change log | harness/graph/change_log_spec.py"):
        with given("the code format is active for the BDD practice"):
            self.project = CodeProject({BDD_REALIZATION: BDD_REALIZATION_TEXT, BDD_SPEC_CODE: BDD_SPEC_CODE_TEXT}, "bdd", {"realization": "markdown", "development": "python"})
        with and_("harness/graph/change_log_spec.py holds the spec change log on its own lines"):
            pass
        with when("the Agent renames the spec change log through its node tool"):
            # Agent -> spec.rename -> PersistentNode.persist(change) -> BddModel.renamed_on_own_lines (the realization's title and top describe)
            #   -> PersistentNode.write_in("python", change) -> PersistentNode._place_renamed -> PythonBddModel.renamed_on_own_lines (its top describe)
            #   -> ChangeLog.passed("python")
            self.project.call_from_chat("spec.rename", file=BDD_REALIZATION, read_path="change-log", name="Change Journal")
        with then("harness/graph/change_log_spec.py holds the new name on its first top describe's line, which names the subject the spec describes"):
            expect(self.project.lines_changed(BDD_SPEC_CODE)).to(equal([('with describe("the change log a graph keeps its edits in"):', 'with describe("Change Journal"):')]))
        with and_("every other line of harness/graph/change_log_spec.py is as it was"):
            expect(len((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8").splitlines())).to(equal(len(BDD_SPEC_CODE_TEXT.splitlines())))
        with and_("the code format has passed the rename in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))
        with and_("the realization's title and its first top describe's heading name the new name"):
            expect(self.project.lines_changed(BDD_REALIZATION)).to(equal([("# BDD Realization — change log", "# BDD Realization — Change Journal"), ("### the change log a graph keeps its edits in", "### Change Journal")]))

    with scenario("Each practice writes its node's edit on the node's own lines in its code file | UX | screen Story Map | cdd_guidance/practices/stories/client/story_editor/story-map/story-map-views.tsx"):
        with given("the code format is active for the UX practice"):
            self.project = CodeProject({UX_MAP: UX_MAP_TEXT, BOUNDED_CONTEXT: "# Ordering\n", SCREEN_AGGREGATE: SCREEN_AGGREGATE_TEXT, SCREEN_VIEW: SCREEN_VIEW_TEXT}, "ux", {"front_end_code": "typescript"})
            # The pattern overlay in play names the code files a screen is made of; LERN makes it of its view.
            self.project.call_from_chat("graph.set_overlays", overlays=["lern_domain_driven"])
        with and_("`cdd_guidance/practices/stories/client/story_editor/story-map/story-map-views.tsx` holds the screen Story Map on its own lines"):
            pass
        with when("the Agent renames the screen Catalog through its node tool"):
            # Agent -> screen.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("typescript", change)
            #   -> Screen.code_files_in -> LernOverlay.code_files_of -> NamedLines.renamed(Screen.code_shapes) -> ChangeLog.passed
            self.project.call_from_chat("screen.rename", file=UX_MAP, read_path="ordering/catalog", name="Story Map")
        with then("`cdd_guidance/practices/stories/client/story_editor/story-map/story-map-views.tsx` holds the new name on the screen Story Map's own lines"):
            expect(self.project.lines_changed(SCREEN_VIEW)).to(equal([("export function CatalogView({ client }: { client: CatalogClient }) {", "export function StoryMapView({ client }: { client: CatalogClient }) {")]))
        with and_("every other line of `cdd_guidance/practices/stories/client/story_editor/story-map/story-map-views.tsx` is as it was"):
            expect(len((self.project.root / SCREEN_VIEW).read_text(encoding="utf-8").splitlines())).to(equal(len(SCREEN_VIEW_TEXT.splitlines())))
        with and_("the code format has passed the rename in the Change Log"):
            expect(self.project.passed("typescript")).to(equal(self.project.last_change))

    with scenario("A screen renamed with no pattern overlay in play changes no code file"):
        with given("the code format is active for the UX practice, and no pattern overlay is in play"):
            self.project = CodeProject({UX_MAP: UX_MAP_TEXT, SCREEN_VIEW: SCREEN_VIEW_TEXT}, "ux", {"front_end_code": "typescript"})
        with when("the Agent renames the screen Catalog through its node tool"):
            self.project.call_from_chat("screen.rename", file=UX_MAP, read_path="ordering/catalog", name="Story Map")
        with then("no code file changes, since UX writes no code of its own"):
            expect(self.project.lines_changed(SCREEN_VIEW)).to(equal([]))
        with and_("the code format has passed the rename in the Change Log, with nothing to write"):
            expect(self.project.passed("typescript")).to(equal(self.project.last_change))

    with scenario("A format on only for another fidelity passes a node none of its files shows"):
        with given("the code format is active for the UX practice, and html is on for its mockups, none of which shows the screen Catalog"):
            self.project = CodeProject({UX_MAP: UX_MAP_TEXT, SCREEN_VIEW: SCREEN_VIEW_TEXT}, "ux", {"front_end_code": "typescript"})
        with when("the Agent renames the screen Catalog through its node tool"):
            # Agent -> screen.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("html", change)
            #   -> PersistentNode._place_renamed: no html place, html not on for the information architecture that writes
            #   ux.json -> ChangeLog.passed("html")
            self.project.call_from_chat("screen.rename", file=UX_MAP, read_path="ordering/catalog", name="Story Map")
        with then("the html format has passed the rename in the Change Log, with nothing to write"):
            expect(self.project.passed("html")).to(equal(self.project.last_change))

    with scenario("A scenario added to a story whose story test holds scenarios no scenarios file names"):
        with given("the code format is active for the Stories practice"):
            self.project = CodeProject({STORY_MAP: STORY_MAP_TEXT, STORY_TEST: STORY_TEST_TEXT}, "stories", {"story_map": "markdown", "acceptance_tests": "python"})
        with and_("the story test of Add Book holds its scenario Add one book, which no scenarios file names"):
            pass
        with when("the Agent adds the scenario Add two books to the story Add Book through its node tool"):
            # Agent -> story.new_scenario -> PersistentNode.persist(change) -> PersistentNode.write_in("python", change)
            #   -> Story.code_edit_written -> StoryTestBlock.scenario_put_inside(scenario) -> ChangeLog.passed(python)
            self.project.call_from_chat("story.new_scenario", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", name="Add two books")
        with then("the story test holds the new scenario's block as the last of the story's block"):
            written = (self.project.root / STORY_TEST).read_text(encoding="utf-8").splitlines()
            expect(written[len(STORY_TEST_TEXT.splitlines()):][:1]).to(equal(['    with scenario("Add two books"):']))
        with and_("every line the story test held is as it was"):
            expect(self.project.lines_changed(STORY_TEST)).to(equal([]))
        with and_("the code format has passed the scenario in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A class's member edit is written into its code by rendering the class through the code format's adapter | python | harness/graph/change_log.py | takes off | operation | append(change: NodeChange): NodeChange | no method append"):
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_CODE: CLASS_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "python"})
        with and_("harness/graph/change_log.py declares the class ChangeLog with its operation append(change: NodeChange): NodeChange, and harness/graph/.context/change-log-persistence-model.md holds its card"):
            pass
        with when("the Agent takes off the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool, naming it by its card"):
            # Agent -> ooad-class.remove_member -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown) -> OoadClass.read_again_from_span
            #   -> PersistentNode.write_in("python", change) -> CodeClass.span_lines -> CodeClass.span_read -> CodeClass.span_render
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> ChangeLog.passed("python")
            self.project.call_from_chat("ooad-class.remove_member", file=CLASS_MODEL, read_path="graph/change-log", member="graph/change-log/append")
        with then("harness/graph/change_log.py holds no method append, every other line as it was, as the python format's adapter renders the edited class"):
            expect((self.project.root / CLASS_CODE).read_text(encoding="utf-8")).to(equal(CLASS_CODE_TEXT.replace('    def append(self, change: NodeChange) -> NodeChange:\n        return self._write(change)\n\n', '')))
        with and_("the knowledge graph holds the class's members as a read of the files does now"):
            held = self.project.members_held("graph/change-log")
            expect(held).to(equal(self.project.members_read_again("graph/change-log")))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A class's member edit is written into its code by rendering the class through the code format's adapter | python | harness/graph/change_log.py | renames to add | operation | append(change: NodeChange): NodeChange | def add(self, change: NodeChange) -> NodeChange: in place of def append(...)"):
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_CODE: CLASS_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "python"})
        with and_("harness/graph/change_log.py declares the class ChangeLog with its operation append(change: NodeChange): NodeChange, and harness/graph/.context/change-log-persistence-model.md holds its card"):
            pass
        with when("the Agent renames to add the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool, naming it by its card"):
            # Agent -> ooad-class.rename_member -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown) -> OoadClass.read_again_from_span
            #   -> PersistentNode.write_in("python", change) -> CodeClass.span_lines -> CodeClass.span_read -> CodeClass.span_render
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> ChangeLog.passed("python")
            self.project.call_from_chat("ooad-class.rename_member", file=CLASS_MODEL, read_path="graph/change-log", member="graph/change-log/append", name="add")
        with then("harness/graph/change_log.py holds def add(self, change: NodeChange) -> NodeChange: in place of def append(...), every other line as it was, as the python format's adapter renders the edited class"):
            expect((self.project.root / CLASS_CODE).read_text(encoding="utf-8")).to(equal(CLASS_CODE_TEXT.replace('def append(', 'def add(')))
        with and_("the knowledge graph holds the class's members as a read of the files does now"):
            held = self.project.members_held("graph/change-log")
            expect(held).to(equal(self.project.members_read_again("graph/change-log")))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A class's member edit is written into its code by rendering the class through the code format's adapter | typescript | harness/graph/change-log.ts | takes off | operation | append(change: NodeChange): NodeChange | no method append"):
        with given("the markdown format is active for the Clean Engineering practice's model, and typescript for its code"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_TS_CODE: CLASS_TS_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "typescript"})
        with and_("graph/change-log.ts declares the class ChangeLog with its operation append(change: NodeChange): NodeChange, and harness/graph/.context/change-log-persistence-model.md holds its card"):
            pass
        with when("the Agent takes off the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool, naming it by its card"):
            # Agent -> ooad-class.remove_member -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown) -> OoadClass.read_again_from_span
            #   -> PersistentNode.write_in("typescript", change) -> CodeClass.span_lines -> CodeClass.span_read -> CodeClass.span_render
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> ChangeLog.passed("typescript")
            self.project.call_from_chat("ooad-class.remove_member", file=CLASS_MODEL, read_path="graph/change-log", member="graph/change-log/append")
        with then("graph/change-log.ts holds no method append, every other line as it was, as the typescript format's adapter renders the edited class"):
            expect((self.project.root / CLASS_TS_CODE).read_text(encoding="utf-8")).to(equal(CLASS_TS_CODE_TEXT.replace('  append(change: NodeChange): NodeChange {\n    return this.write(change)\n  }\n\n', '')))
        with and_("the knowledge graph holds the class's members as a read of the files does now"):
            held = self.project.members_held("graph/change-log")
            expect(held).to(equal(self.project.members_read_again("graph/change-log")))
        with and_("the typescript format has passed the edit in the Change Log"):
            expect(self.project.passed("typescript")).to(equal(self.project.last_change))

    with scenario("A class's member edit is written into its code by rendering the class through the code format's adapter | typescript | harness/graph/change-log.ts | renames to add | operation | append(change: NodeChange): NodeChange | add(change: NodeChange): NodeChange { in place of append(...) {"):
        with given("the markdown format is active for the Clean Engineering practice's model, and typescript for its code"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_TS_CODE: CLASS_TS_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "typescript"})
        with and_("graph/change-log.ts declares the class ChangeLog with its operation append(change: NodeChange): NodeChange, and harness/graph/.context/change-log-persistence-model.md holds its card"):
            pass
        with when("the Agent renames to add the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool, naming it by its card"):
            # Agent -> ooad-class.rename_member -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown) -> OoadClass.read_again_from_span
            #   -> PersistentNode.write_in("typescript", change) -> CodeClass.span_lines -> CodeClass.span_read -> CodeClass.span_render
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> ChangeLog.passed("typescript")
            self.project.call_from_chat("ooad-class.rename_member", file=CLASS_MODEL, read_path="graph/change-log", member="graph/change-log/append", name="add")
        with then("graph/change-log.ts holds add(change: NodeChange): NodeChange { in place of append(...) {, every other line as it was, as the typescript format's adapter renders the edited class"):
            expect((self.project.root / CLASS_TS_CODE).read_text(encoding="utf-8")).to(equal(CLASS_TS_CODE_TEXT.replace('  append(', '  add(')))
        with and_("the knowledge graph holds the class's members as a read of the files does now"):
            held = self.project.members_held("graph/change-log")
            expect(held).to(equal(self.project.members_read_again("graph/change-log")))
        with and_("the typescript format has passed the edit in the Change Log"):
            expect(self.project.passed("typescript")).to(equal(self.project.last_change))

    with scenario("A spec's block edit is written into its code by rendering the block that holds the change through the code format's adapter | renames to that an edit is added | context that an edit is appended | with describe(\"that an edit is added\"): in place of its heading"):
        with given("the python format is active for the BDD practice's behavior"):
            self.project = CodeProject({BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"behavior": "python"})
        with and_("harness/graph/change_log_spec.py holds the describe the change log a graph keeps its edits in with its contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent renames to that an edit is added the context that an edit is appended through its node tool"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered(operation, arguments)
            #   -> BehaviorNode.span_lines -> PythonBddModel.block_read -> PythonBddModel.block_rendered
            #   -> HoldsBlocks.span_edited -> NodeLines.rendered_over -> HoldsBlocks.span_taken -> ChangeLog.passed("python")
            self.project.call_from_chat("context.rename", file=BDD_SPEC_CODE, read_path=APPENDED, name="that an edit is added")
        with then("harness/graph/change_log_spec.py holds with describe('that an edit is added'): in place of its heading, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace('with describe("that an edit is appended"):', 'with describe("that an edit is added"):')))
        with and_("the knowledge graph holds the nodes of harness/graph/change_log_spec.py as a read of the file does now"):
            held = self.project.nodes_held_in(BDD_SPEC_CODE)
            expect(held).to(equal(self.project.nodes_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A spec's block edit is written into its code by rendering the block that holds the change through the code format's adapter | renames to should number the change | it should give the change the next position | with it(\"should number the change\"): in place of its heading, its body as it was"):
        with given("the python format is active for the BDD practice's behavior"):
            self.project = CodeProject({BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"behavior": "python"})
        with and_("harness/graph/change_log_spec.py holds the describe the change log a graph keeps its edits in with its contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent renames to should number the change the it should give the change the next position through its node tool"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered(operation, arguments)
            #   -> BehaviorNode.span_lines -> PythonBddModel.block_read -> PythonBddModel.block_rendered
            #   -> HoldsBlocks.span_edited -> NodeLines.rendered_over -> HoldsBlocks.span_taken -> ChangeLog.passed("python")
            self.project.call_from_chat("observation.rename", file=BDD_SPEC_CODE, read_path=f"{APPENDED}/should-give-the-change-the-next-position", name="should number the change")
        with then("harness/graph/change_log_spec.py holds with it('should number the change'): in place of its heading, its body as it was, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace('with it("should give the change the next position"):', 'with it("should number the change"):')))
        with and_("the knowledge graph holds the nodes of harness/graph/change_log_spec.py as a read of the file does now"):
            held = self.project.nodes_held_in(BDD_SPEC_CODE)
            expect(held).to(equal(self.project.nodes_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A spec's block edit is written into its code by rendering the block that holds the change through the code format's adapter | moves before the context that an edit is appended | context that an edit is withdrawn | the context that an edit is withdrawn first, the blank line between the two kept between them"):
        with given("the python format is active for the BDD practice's behavior"):
            self.project = CodeProject({BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"behavior": "python"})
        with and_("harness/graph/change_log_spec.py holds the describe the change log a graph keeps its edits in with its contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent moves the context that an edit is withdrawn before the context that an edit is appended through its node tool"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered(operation, arguments)
            #   -> BehaviorNode.span_lines -> PythonBddModel.block_read -> PythonBddModel.block_rendered
            #   -> HoldsBlocks.span_edited -> NodeLines.rendered_over -> HoldsBlocks.span_taken -> ChangeLog.passed("python")
            self.project.call_from_chat("context.move_before", file=BDD_SPEC_CODE, read_path=WITHDRAWN, other={"file": BDD_SPEC_CODE, "read_path": APPENDED})
        with then("harness/graph/change_log_spec.py holds the context that an edit is withdrawn first, the blank line between the two kept between them, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace(f"{APPENDED_BLOCK}\n{WITHDRAWN_BLOCK}", f"{WITHDRAWN_BLOCK}\n{APPENDED_BLOCK}")))
        with and_("the knowledge graph holds the nodes of harness/graph/change_log_spec.py as a read of the file does now"):
            held = self.project.nodes_held_in(BDD_SPEC_CODE)
            expect(held).to(equal(self.project.nodes_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A spec's block edit is written into its code by rendering the block that holds the change through the code format's adapter | removes | context that an edit is withdrawn | no context that an edit is withdrawn"):
        with given("the python format is active for the BDD practice's behavior"):
            self.project = CodeProject({BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"behavior": "python"})
        with and_("harness/graph/change_log_spec.py holds the describe the change log a graph keeps its edits in with its contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent removes the context that an edit is withdrawn through its node tool"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered(operation, arguments)
            #   -> BehaviorNode.span_lines -> PythonBddModel.block_read -> PythonBddModel.block_rendered
            #   -> HoldsBlocks.span_edited -> NodeLines.rendered_over -> HoldsBlocks.span_taken -> ChangeLog.passed("python")
            self.project.call_from_chat("context.remove", file=BDD_SPEC_CODE, read_path=WITHDRAWN)
        with then("harness/graph/change_log_spec.py holds no context that an edit is withdrawn, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace(f"\n{WITHDRAWN_BLOCK}", "")))
        with and_("the knowledge graph holds the nodes of harness/graph/change_log_spec.py as a read of the file does now"):
            held = self.project.nodes_held_in(BDD_SPEC_CODE)
            expect(held).to(equal(self.project.nodes_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A spec's block edit is written into its code by rendering the block that holds the change through the code format's adapter | adds the context that the log is full to | context that an edit is appended | with context(\"that the log is full\"): and pass after its it, a blank line above"):
        with given("the python format is active for the BDD practice's behavior"):
            self.project = CodeProject({BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"behavior": "python"})
        with and_("harness/graph/change_log_spec.py holds the describe the change log a graph keeps its edits in with its contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent adds the context that the log is full to the context that an edit is appended through its node tool"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered(operation, arguments)
            #   -> BehaviorNode.span_lines -> PythonBddModel.block_read -> PythonBddModel.block_rendered
            #   -> HoldsBlocks.span_edited -> NodeLines.rendered_over -> HoldsBlocks.span_taken -> ChangeLog.passed("python")
            self.project.call_from_chat("context.new_context", file=BDD_SPEC_CODE, read_path=APPENDED, name="that the log is full")
        with then("harness/graph/change_log_spec.py holds with context('that the log is full'): and pass after its it, a blank line above, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace(APPENDED_BLOCK, APPENDED_BLOCK + '\n        with context("that the log is full"):\n            pass\n')))
        with and_("the knowledge graph holds the nodes of harness/graph/change_log_spec.py as a read of the file does now"):
            held = self.project.nodes_held_in(BDD_SPEC_CODE)
            expect(held).to(equal(self.project.nodes_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A spec's block edit is written into its code by rendering the block that holds the change through the code format's adapter | adds the it should flush the change to | context that an edit is appended | with it(\"should flush the change\"): and its signature marker after its it, a blank line above"):
        with given("the python format is active for the BDD practice's behavior"):
            self.project = CodeProject({BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"behavior": "python"})
        with and_("harness/graph/change_log_spec.py holds the describe the change log a graph keeps its edits in with its contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent adds the it should flush the change to the context that an edit is appended through its node tool"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered(operation, arguments)
            #   -> BehaviorNode.span_lines -> PythonBddModel.block_read -> PythonBddModel.block_rendered
            #   -> HoldsBlocks.span_edited -> NodeLines.rendered_over -> HoldsBlocks.span_taken -> ChangeLog.passed("python")
            self.project.call_from_chat("context.new_observation", file=BDD_SPEC_CODE, read_path=APPENDED, name="should flush the change")
        with then("harness/graph/change_log_spec.py holds with it('should flush the change'): and its signature marker after its it, a blank line above, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace(APPENDED_BLOCK, APPENDED_BLOCK + '\n        with it("should flush the change"):\n            pass  # BDD: SIGNATURE\n')))
        with and_("the knowledge graph holds the nodes of harness/graph/change_log_spec.py as a read of the file does now"):
            held = self.project.nodes_held_in(BDD_SPEC_CODE)
            expect(held).to(equal(self.project.nodes_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A block edit of a realization is written into the code spec it draws by rendering the block that holds the change through the code format's adapter | renames to that an edit is added | context that an edit is appended | with describe(\"that an edit is added\"): in place of its heading"):
        with given("the markdown format is active for the BDD practice's realization, and python for its development"):
            self.project = CodeProject({BDD_REALIZATION: BDD_REALIZATION_TWO_CONTEXTS_TEXT, BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"realization": "markdown", "development": "python"})
        with and_(".context/change-log-bdd-realization.md draws the spec of harness/graph/change_log_spec.py, both holding the contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent renames to that an edit is added the context that an edit is appended through its node tool, naming it by the realization"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown)
            #   -> PersistentNode.write_in("python", change) -> BehaviorNode.lines_written_in -> HoldsBlocks.written_in
            #   -> PersistentNode._span_rendered -> HoldsBlocks.lines_read_again -> ChangeLog.passed("python")
            self.project.call_from_chat("context.rename", file=BDD_REALIZATION, read_path=REALIZED_APPENDED, name="that an edit is added")
        with then("harness/graph/change_log_spec.py holds with describe(\"that an edit is added\"): in place of its heading, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace('with describe("that an edit is appended"):', 'with describe("that an edit is added"):')))
        with and_("the knowledge graph places each node of both files as a read of both files does now"):
            placed = self.project.nodes_placed_in(BDD_SPEC_CODE)
            expect(placed).to(equal(self.project.nodes_placed_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A block edit of a realization is written into the code spec it draws by rendering the block that holds the change through the code format's adapter | moves before the context that an edit is appended | context that an edit is withdrawn | the context that an edit is withdrawn first"):
        with given("the markdown format is active for the BDD practice's realization, and python for its development"):
            self.project = CodeProject({BDD_REALIZATION: BDD_REALIZATION_TWO_CONTEXTS_TEXT, BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"realization": "markdown", "development": "python"})
        with and_(".context/change-log-bdd-realization.md draws the spec of harness/graph/change_log_spec.py, both holding the contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent moves the context that an edit is withdrawn before the context that an edit is appended through its node tool, naming it by the realization"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown)
            #   -> PersistentNode.write_in("python", change) -> BehaviorNode.lines_written_in -> HoldsBlocks.written_in
            #   -> PersistentNode._span_rendered -> HoldsBlocks.lines_read_again -> ChangeLog.passed("python")
            self.project.call_from_chat("context.move_before", file=BDD_REALIZATION, read_path=REALIZED_WITHDRAWN, other={"file": BDD_REALIZATION, "read_path": REALIZED_APPENDED})
        with then("harness/graph/change_log_spec.py holds the context that an edit is withdrawn first, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace(f"{APPENDED_BLOCK}\n{WITHDRAWN_BLOCK}", f"{WITHDRAWN_BLOCK}\n{APPENDED_BLOCK}")))
        with and_("the knowledge graph places each node of both files as a read of both files does now"):
            placed = self.project.nodes_placed_in(BDD_SPEC_CODE)
            expect(placed).to(equal(self.project.nodes_placed_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A block edit of a realization is written into the code spec it draws by rendering the block that holds the change through the code format's adapter | removes | context that an edit is withdrawn | no context that an edit is withdrawn"):
        with given("the markdown format is active for the BDD practice's realization, and python for its development"):
            self.project = CodeProject({BDD_REALIZATION: BDD_REALIZATION_TWO_CONTEXTS_TEXT, BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"realization": "markdown", "development": "python"})
        with and_(".context/change-log-bdd-realization.md draws the spec of harness/graph/change_log_spec.py, both holding the contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent removes the context that an edit is withdrawn through its node tool, naming it by the realization"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown)
            #   -> PersistentNode.write_in("python", change) -> BehaviorNode.lines_written_in -> HoldsBlocks.written_in
            #   -> PersistentNode._span_rendered -> HoldsBlocks.lines_read_again -> ChangeLog.passed("python")
            self.project.call_from_chat("context.remove", file=BDD_REALIZATION, read_path=REALIZED_WITHDRAWN)
        with then("harness/graph/change_log_spec.py holds no context that an edit is withdrawn, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace(f"\n{WITHDRAWN_BLOCK}", "")))
        with and_("the knowledge graph places each node of both files as a read of both files does now"):
            placed = self.project.nodes_placed_in(BDD_SPEC_CODE)
            expect(placed).to(equal(self.project.nodes_placed_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A block edit of a realization is written into the code spec it draws by rendering the block that holds the change through the code format's adapter | adds the context that the log is full to | context that an edit is appended | with context(\"that the log is full\"): and pass after its it"):
        with given("the markdown format is active for the BDD practice's realization, and python for its development"):
            self.project = CodeProject({BDD_REALIZATION: BDD_REALIZATION_TWO_CONTEXTS_TEXT, BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"realization": "markdown", "development": "python"})
        with and_(".context/change-log-bdd-realization.md draws the spec of harness/graph/change_log_spec.py, both holding the contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent adds the context that the log is full to the context that an edit is appended through its node tool, naming it by the realization"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown)
            #   -> PersistentNode.write_in("python", change) -> BehaviorNode.lines_written_in -> HoldsBlocks.written_in
            #   -> PersistentNode._span_rendered -> HoldsBlocks.lines_read_again -> ChangeLog.passed("python")
            self.project.call_from_chat("context.new_context", file=BDD_REALIZATION, read_path=REALIZED_APPENDED, name="that the log is full")
        with then("harness/graph/change_log_spec.py holds with context(\"that the log is full\"): and pass after its it, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace(APPENDED_BLOCK, APPENDED_BLOCK + '\n        with context("that the log is full"):\n            pass\n')))
        with and_("the knowledge graph places each node of both files as a read of both files does now"):
            placed = self.project.nodes_placed_in(BDD_SPEC_CODE)
            expect(placed).to(equal(self.project.nodes_placed_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A block edit of a realization is written into the code spec it draws by rendering the block that holds the change through the code format's adapter | adds the it should flush the change to | context that an edit is appended | with it(\"should flush the change\"): and its signature marker after its it"):
        with given("the markdown format is active for the BDD practice's realization, and python for its development"):
            self.project = CodeProject({BDD_REALIZATION: BDD_REALIZATION_TWO_CONTEXTS_TEXT, BDD_SPEC_CODE: SPEC_TWO_CONTEXTS_TEXT}, "bdd", {"realization": "markdown", "development": "python"})
        with and_(".context/change-log-bdd-realization.md draws the spec of harness/graph/change_log_spec.py, both holding the contexts that an edit is appended and that an edit is withdrawn"):
            pass
        with when("the Agent adds the it should flush the change to the context that an edit is appended through its node tool, naming it by the realization"):
            # Agent -> node tool -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown)
            #   -> PersistentNode.write_in("python", change) -> BehaviorNode.lines_written_in -> HoldsBlocks.written_in
            #   -> PersistentNode._span_rendered -> HoldsBlocks.lines_read_again -> ChangeLog.passed("python")
            self.project.call_from_chat("context.new_observation", file=BDD_REALIZATION, read_path=REALIZED_APPENDED, name="should flush the change")
        with then("harness/graph/change_log_spec.py holds with it(\"should flush the change\"): and its signature marker after its it, every other line as it was, as the python format's adapter renders the edited block"):
            expect((self.project.root / BDD_SPEC_CODE).read_text(encoding="utf-8")).to(equal(SPEC_TWO_CONTEXTS_TEXT.replace(APPENDED_BLOCK, APPENDED_BLOCK + '\n        with it("should flush the change"):\n            pass  # BDD: SIGNATURE\n')))
        with and_("the knowledge graph places each node of both files as a read of both files does now"):
            placed = self.project.nodes_placed_in(BDD_SPEC_CODE)
            expect(placed).to(equal(self.project.nodes_placed_read_again_in(BDD_SPEC_CODE)))
        with and_("the python format has passed the edit in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))

    with scenario("A practice that cannot write code yet fails loudly and keeps the change"):
        with given("the code format is active for a practice whose nodes cannot yet write their code lines"):
            # BDD: the realization draws a context its code spec does not hold yet, so python cannot write its move.
            self.project = CodeProject({BDD_REALIZATION: BDD_REALIZATION_TWO_CONTEXTS_TEXT, BDD_SPEC_CODE: BDD_SPEC_CODE_TEXT}, "bdd", {"realization": "markdown", "development": "python"})
            self.failures = FailuresTold()
        with when("the Agent moves one of its nodes"):
            # Agent -> context.move_before -> PersistentNode.persist(change) -> PersistentNode.write_in("python", change)
            #   -> BehaviorNode.lines_written_in -> HoldsBlocks.written_in -> OwnLinesNotWritten -> WriteFailuresTold.failed(FailedWrite)
            self.project.call_from_chat("context.move_before", file=BDD_REALIZATION, read_path=REALIZED_WITHDRAWN, other={"file": BDD_REALIZATION, "read_path": REALIZED_APPENDED})
        with then("the chat is sent a Failed Write naming the move, the code format and the file"):
            expect([told for told in self.failures.told if told.startswith(f"python could not write change 1 (move_before on {REALIZED_WITHDRAWN}) to .context/change-log-bdd-realization.md")]).not_to(be_empty)
        with and_("the Change Log keeps the move until the code format passes it"):
            expect((self.project.passed("python"), self.project.last_change)).to(equal((0, 1)))
            logging.getLogger("harness.graph.write_failures").removeHandler(self.failures)

    with scenario("An aggregate renamed takes the folder of its code along"):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics, and ordering/order/order.py declares the classes of the aggregate Order that .context/domain-model.md heads"):
            self.project = CodeProject({DOMAIN_MODEL: DOMAIN_MODEL_TEXT, AGGREGATE_CODE: AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", {"model": "markdown", "tactics": "python"})
        with when("the Agent renames the aggregate Order to Purchase through its node tool"):
            # Agent -> aggregate.rename -> SectionNode.rename -> Aggregate._folder_move_to_name -> AggregateFolderMove.checked
            #   -> DomainNode.files_together -> Aggregate.renamed_on_own_lines (markdown) -> CodeOfSection.followed
            #   -> AggregateCode.place_written -> AggregateFolderMove.made -> GraphReads.refresh -> ChangeLog.passed("python")
            self.project.call_from_chat("aggregate.rename", file=DOMAIN_MODEL, read_path="ordering/order", name="Purchase")
        with then("ordering/purchase/order.py holds the code with Purchase on each line that names the aggregate, every other line as it was, and the folder ordering/order is gone"):
            renamed = AGGREGATE_CODE_TEXT.replace("# === Ordering | custom · Order ===", "# === Ordering | custom · Purchase ===").replace('"""Module: Ordering | custom · Order"""', '"""Module: Ordering | custom · Purchase"""')
            expect((self.project.root / "ordering/purchase/order.py").read_text(encoding="utf-8")).to(equal(renamed))
            expect((self.project.root / "ordering/order").exists()).to(equal(False))
        with and_(".context/domain-model.md heads the aggregate ### Purchase, every other line as it was"):
            expect(self.project.lines_changed(DOMAIN_MODEL)).to(equal([("### Order", "### Purchase")]))
        with and_("the code format has passed the rename in the Change Log"):
            expect(self.project.passed("python")).to(equal(self.project.last_change))
    with scenario("A page-tier story test writes a node edit on its describe and it lines"):
        # examples: example-1, example-2, example-3, example-4, example-5, example-6, example-7, example-8
        # outline-examples: {"example-1": {"edit": "renames to Place An Order", "node": "story Place Order", "result": "describe('Place An Order', () => { in place of its top describe"}, "example-2": {"edit": "renames to Order a book", "node": "scenario Order one book", "result": "describe('Order a book', () => { in place of the scenario's describe"}, "example-3": {"edit": "says anew as the basket holds a book", "node": "step Then the basket holds one book", "result": "it('Then the basket holds a book', () => { in place of its it, its body kept"}, "example-4": {"edit": "adds the step Then the basket shows its total to", "node": "scenario Order one book", "result": "an it called And the basket shows its total after the scenario's last it, the step chained onto its last Then, throwing until it is written"}, "example-5": {"edit": "gives `edited(change: NodeChange)`, whose type comes from the module the file imports *ChangeLog* from under `if TYPE_CHECKING:`, to the operation `edited` of", "class": "EditedGraph", "file": "harness/graph/edited_graph.py", "result": "`from harness.graph.change_log import ChangeLog, NodeChange` under `if TYPE_CHECKING:` as its one import of that module"}, "example-6": {"edit": "gives `edited(change: NodeChange)`, whose type comes from the module the file imports *ChangeLog* from as `.change_log`, to the operation `edited` of", "class": "EditedGraph", "file": "harness/graph/edited_graph.py", "result": "`from .change_log import ChangeLog, NodeChange` as its one import of that module"}, "example-7": {"edit": "writes a description holding a list and a block of code of", "class": "ChangeLog", "file": "harness/graph/change_log.py", "result": "the doc comment of *ChangeLog* with each list item and each line of the block of code on a line of its own, as given, and the graph reads the same description back"}, "example-8": {"edit": "gives `edited(change: NodeChange)`, whose type comes from the module the file imports five other names from on one line, to the operation `edited` of", "class": "EditedGraph", "file": "harness/graph/edited_graph.py", "result": "the import of that module written in parentheses, one name a line in the order isort gives them, since one line would pass 120 columns"}}
        with given("the typescript format is active for the story tests of the Stories practice"):
            self.projects = {row: CodeProject(PAGE_FILES, "stories", TS_CHOSEN) for row in PAGE_EDITS}
        with and_("place-order.story.ui.test.tsx in the folder of the story Place Order holds its describe Place Order, the describe Order one book inside it and an it for each of that scenario's steps, beside the scenarios file that names them"):
            pass
        with when("the Agent {edit} the {node} through its node tool"):
            # Agent -> story.rename | scenario.rename | step.rename | scenario.new_step -> PersistentNode.persist(change)
            #   -> StoryNode.rendered_in_code("typescript") -> OpenedStoryMap.code_places_of -> ScreenSpecSpans -> ChangeLog.passed("typescript")
            for row, (tool, arguments, _) in PAGE_EDITS.items():
                self.projects[row].call_from_chat(tool, **arguments)
        with then("the page-tier story test holds {result}"):
            for row in ("example-1", "example-2", "example-3"):
                expect((row, self.projects[row].lines_changed(PAGE_TEST, moved_to=PAGE_EDITS[row][2]))).to(equal((row, PAGE_WRITTEN[row])))
            added = (self.projects["example-4"].root / PAGE_TEST).read_text(encoding="utf-8").splitlines()
            last_it_ends = len(PAGE_TEST_TEXT.splitlines()) - 2
            expect(added[last_it_ends:last_it_ends + 3]).to(equal(PAGE_WRITTEN["example-4"]))
        with and_("every other line of the page-tier story test is as it was"):
            for row, (_, _, at) in PAGE_EDITS.items():
                written = (self.projects[row].root / at).read_text(encoding="utf-8").splitlines()
                expect((row, len(written))).to(equal((row, len(PAGE_TEST_TEXT.splitlines()) + (3 if row == "example-4" else 0))))

    with scenario("A class's bases given in its TypeScript code are written on its declaration line alone"):
        pending("Waits for Board's deferred card 997752a83274: BoardClient composes its generated client in the one refactor of the board, ticket and chat bar")
        with given("the typescript format is active for the Clean Engineering practice's model, and `space/kanban/app/src/kanban/board/board-client.tsx` declares the class *BoardClient* `extends BoardClientGenerated`, with a field given a value and a getter, which TypeScript's adapter does not render as the file writes them"):
            raise NotImplementedError
        with when("the Agent gives the class *BoardClient* no bases through its node tool, naming it by its code"):
            raise NotImplementedError
        with then("`board-client.tsx` declares `export class BoardClient {`, every other line as it was"):
            raise NotImplementedError
        with then("the typescript format has passed the edit in the Change Log, so no later edit of the file waits behind it"):
            raise NotImplementedError
    with scenario("An edit the code file its tool names cannot take is refused and undone"):
        pending("Waits for Board's deferred card 997752a83274: BoardClient composes its generated client in the one refactor of the board, ticket and chat bar")
        with given("the typescript format is active for the Clean Engineering practice's model, and `board-client.tsx` declares the class *BoardClient* with `extends BoardClientGenerated {` on the line after its name"):
            raise NotImplementedError
        with when("the Agent gives the class *BoardClient* no bases through its node tool, naming it by its code"):
            raise NotImplementedError
        with then("the edit is refused, naming typescript, the class and the file, and never answered as made"):
            raise NotImplementedError
        with then("`board-client.tsx` is as it was, and the Change Log keeps no change of it waiting"):
            raise NotImplementedError
    with scenario("A member a class it extends was given by hand since the graph read it is refused"):
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code, and harness/graph/change_log.py declares the class ChangeLog extending Ledger, declared in the same file, and harness/graph/.context/change-log-persistence-model.md holds the card of ChangeLog"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_CODE: LEDGER_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "python"})
            # The cdd server's graph reads the files before the hand edit, as it had when Board made the call.
            self.project.call_from_chat("ooad-class.show", file=CLASS_MODEL, read_path="graph/change-log")
        with given("someone then wrote the operation flush(self) -> None on Ledger by hand in harness/graph/change_log.py, a Hand Edit"):
            (self.project.root / CLASS_CODE).write_text(LEDGER_FLUSHED_TEXT, encoding="utf-8")
        with when("the Agent adds the operation flush(): None to the class ChangeLog through its node tool, naming it by its card"):
            # Agent -> ooad-class.new_member -> PersistentNode.persist(change) -> OoadClass.new_member -> MemberEdits.refused_if_inherited
            #   -> FileTexts.of(change_log.py) -> FileChangedOutside -> PersistentNode._after_hand_edit -> GraphReads.refresh
            #   -> OoadClass.new_member (again) -> MemberEdits.refused_if_inherited -> MemberInherited
            try:
                self.project.answered_while_being_answered("ooad-class.new_member", file=CLASS_MODEL, read_path="graph/change-log", declaration="flush(): None")
                self.refused = ""
            except MemberInherited as refusal:
                self.refused = str(refusal)
        with then("the edit is refused, naming Ledger as the class ChangeLog inherits flush from and the line of harness/graph/change_log.py that declares it"):
            line = LEDGER_FLUSHED_TEXT.splitlines().index("    def flush(self) -> None:") + 1
            expect(self.refused).to(contain(f"ChangeLog inherits flush from Ledger, at {CLASS_CODE}:{line}"))
        with then("harness/graph/change_log.py holds the hand edit and no flush on ChangeLog, and the card of ChangeLog is as it was"):
            files = {file: (self.project.root / file).read_text(encoding="utf-8") for file in (CLASS_CODE, CLASS_MODEL)}
            expect(files).to(equal({CLASS_CODE: LEDGER_FLUSHED_TEXT, CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT}))
    with scenario("A member renamed to a name a class it extends was given by hand since the graph read it is refused"):
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code, and `harness/graph/change_log.py` declares the class *ChangeLog* extending *Ledger*, declared in the same file, and `harness/graph/.context/change-log-persistence-model.md` holds the card of *ChangeLog* with its operation `append`"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_CODE: LEDGER_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "python"})
            # The cdd server's graph reads the files before the hand edit, as it had when the Agent made the call.
            self.project.call_from_chat("ooad-class.show", file=CLASS_MODEL, read_path="graph/change-log")
        with given("someone then wrote the operation `flush(self) -> None` on *Ledger* by hand in `harness/graph/change_log.py`, a Hand Edit"):
            (self.project.root / CLASS_CODE).write_text(LEDGER_FLUSHED_TEXT, encoding="utf-8")
        with when("the Agent renames the operation `append` of the class *ChangeLog* to `flush` through its node tool, naming it by its card"):
            # Agent -> ooad-class.rename_member -> PersistentNode.persist(change) -> OoadClass.rename_member -> MemberEdits.refused_if_bases_changed
            #   -> FileTexts.refused_if_changed_outside(change_log.py) -> FileChangedOutside -> PersistentNode._after_hand_edit -> GraphReads.refresh
            #   -> OoadClass.rename_member (again) -> MemberEdits.refused_if_overrides_taken -> MemberNotRenamable
            try:
                self.project.answered_while_being_answered("ooad-class.rename_member", file=CLASS_MODEL, read_path="graph/change-log", member="graph/change-log/append", name="flush")
                self.refused = ""
            except MemberNotRenamable as refusal:
                self.refused = str(refusal)
        with then("the edit is refused, naming *Ledger* as the class that holds `flush` already and the line of `harness/graph/change_log.py` that declares it"):
            line = LEDGER_FLUSHED_TEXT.splitlines().index("    def flush(self) -> None:") + 1
            expect(self.refused).to(contain(f"Ledger, which ChangeLog extends, holds flush already, at {CLASS_CODE}:{line}"))
        with then("`harness/graph/change_log.py` holds the hand edit and *ChangeLog*'s `append` as it was, and the card of *ChangeLog* is as it was"):
            files = {file: (self.project.root / file).read_text(encoding="utf-8") for file in (CLASS_CODE, CLASS_MODEL)}
            expect(files).to(equal({CLASS_CODE: LEDGER_FLUSHED_TEXT, CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT}))
    with scenario("A member moved to a class given a member of its name by hand since the graph read it is refused"):
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code, and `harness/graph/change_log.py` declares the classes *NodeChange* and *ChangeLog*, and `harness/graph/.context/change-log-persistence-model.md` holds the card of each"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_CODE: CLASS_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "python"})
            # The cdd server's graph reads the files before the hand edit, as it had when the Agent made the call.
            self.project.call_from_chat("ooad-class.show", file=CLASS_MODEL, read_path="graph/change-log")
        with given("someone then wrote the operation `append(self) -> None` on *NodeChange* by hand in `harness/graph/change_log.py`, a Hand Edit"):
            (self.project.root / CLASS_CODE).write_text(NODE_CHANGE_APPENDED_TEXT, encoding="utf-8")
        with when("the Agent moves the operation `append` of the class *ChangeLog* to the class *NodeChange* through its node tool, naming it by its card"):
            # Agent -> ooad-class.move_member_to -> PersistentNode.persist(change) -> OoadClass.move_member_to -> MemberEdits.refused_if_bases_changed
            #   -> FileTexts.refused_if_changed_outside(change_log.py) -> FileChangedOutside -> PersistentNode._after_hand_edit -> GraphReads.refresh
            #   -> OoadClass.move_member_to (again) -> MemberEdits.moved_to -> MemberNotMovable
            try:
                self.project.answered_while_being_answered("ooad-class.move_member_to", file=CLASS_MODEL, read_path="graph/change-log", member="graph/change-log/append", to="graph/node-change")
                self.refused = ""
            except MemberNotMovable as refusal:
                self.refused = str(refusal)
        with then("the edit is refused, saying *NodeChange* holds a member of that name already"):
            expect(self.refused).to(contain("graph/node-change already holds a member of that name"))
        with then("`harness/graph/change_log.py` holds the hand edit and *ChangeLog*'s `append` as it was, and the card of *ChangeLog* is as it was"):
            files = {file: (self.project.root / file).read_text(encoding="utf-8") for file in (CLASS_CODE, CLASS_MODEL)}
            expect(files).to(equal({CLASS_CODE: NODE_CHANGE_APPENDED_TEXT, CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT}))
    with scenario("A member renamed to a name a class two levels below it was given by hand since the graph read it is refused"):
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code, and `harness/graph/change_log.py` declares the class *ChangeLog*, *Ledger* extending it and *Journal* extending *Ledger*, and `harness/graph/.context/change-log-persistence-model.md` holds the card of *ChangeLog* with its operation `append`"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_CODE: JOURNAL_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "python"})
            # The cdd server's graph reads the files before the hand edit, as it had when the Agent made the call.
            self.project.call_from_chat("ooad-class.show", file=CLASS_MODEL, read_path="graph/change-log")
        with and_("someone then wrote the operation `flush(self) -> None` on *Journal* by hand in `harness/graph/change_log.py`"):
            (self.project.root / CLASS_CODE).write_text(JOURNAL_FLUSHED_TEXT, encoding="utf-8")
        with when("the Agent renames the operation `append` of the class *ChangeLog* to `flush` through its node tool, naming it by its card"):
            # Agent -> ooad-class.rename_member -> PersistentNode.persist(change) -> OoadClass.rename_member -> MemberEdits.refused_if_related_changed
            #   -> ClassReferences.classes_extending (Ledger, then Journal) -> FileTexts.refused_if_changed_outside(change_log.py) -> FileChangedOutside
            #   -> PersistentNode._after_hand_edit -> OoadClass.rename_member (again) -> MemberEdits.refused_if_overrides_taken -> MemberNotRenamable
            try:
                self.project.answered_while_being_answered("ooad-class.rename_member", file=CLASS_MODEL, read_path="graph/change-log", member="graph/change-log/append", name="flush")
                self.refused = ""
            except MemberNotRenamable as refusal:
                self.refused = str(refusal)
        with then("the edit is refused, naming *Journal* as a class that extends *ChangeLog* and holds `flush` already, and the line of `harness/graph/change_log.py` that declares it"):
            line = JOURNAL_FLUSHED_TEXT.splitlines().index("    def flush(self) -> None:") + 1
            expect(self.refused).to(contain(f"Journal, which extends ChangeLog, holds flush already, at {CLASS_CODE}:{line}"))
        with and_("`harness/graph/change_log.py` holds the hand edit and *ChangeLog*'s `append` as it was, and the card of *ChangeLog* is as it was"):
            files = {file: (self.project.root / file).read_text(encoding="utf-8") for file in (CLASS_CODE, CLASS_MODEL)}
            expect(files).to(equal({CLASS_CODE: JOURNAL_FLUSHED_TEXT, CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT}))
    with scenario("A member moved to a class whose subclass was given a member of its name by hand since the graph read it is refused"):
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code, and `harness/graph/change_log.py` declares the classes *NodeChange* and *ChangeLog*, and `harness/graph/.context/change-log-persistence-model.md` holds the card of each"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_CODE: CLASS_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "python"})
            # The cdd server's graph reads the files before the hand edit, as it had when the Agent made the call.
            self.project.call_from_chat("ooad-class.show", file=CLASS_MODEL, read_path="graph/change-log")
        with and_("someone then wrote the class *KeptChange* extending *NodeChange*, with the operation `append(self) -> None`, by hand in `harness/graph/change_log.py`"):
            (self.project.root / CLASS_CODE).write_text(KEPT_CHANGE_TEXT, encoding="utf-8")
        with when("the Agent moves the operation `append` of the class *ChangeLog* to the class *NodeChange* through its node tool, naming it by its card"):
            # Agent -> ooad-class.move_member_to -> PersistentNode.persist(change) -> OoadClass.move_member_to -> MemberEdits.moved_to
            #   -> MemberEdits.refused_if_related_changed(NodeChange) -> FileChangedOutside -> PersistentNode._after_hand_edit
            #   -> OoadClass.move_member_to (again) -> MemberEdits.moved_to -> ClassReferences.classes_extending(NodeChange) -> MemberNotMovable
            try:
                self.project.answered_while_being_answered("ooad-class.move_member_to", file=CLASS_MODEL, read_path="graph/change-log", member="graph/change-log/append", to="graph/node-change")
                self.refused = ""
            except MemberNotMovable as refusal:
                self.refused = str(refusal)
        with then("the edit is refused, naming *KeptChange* as a class that extends *NodeChange* and holds `append` already"):
            expect(self.refused).to(contain("KeptChange, which extends NodeChange, holds a member of that name already"))
        with and_("`harness/graph/change_log.py` holds the hand edit and *ChangeLog*'s `append` as it was, and the card of *ChangeLog* is as it was"):
            files = {file: (self.project.root / file).read_text(encoding="utf-8") for file in (CLASS_CODE, CLASS_MODEL)}
            expect(files).to(equal({CLASS_CODE: KEPT_CHANGE_TEXT, CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT}))
    with scenario("A Python class edit writes the imports its code needs to load, joined to those it has, and wraps its doc comment"):
        # examples: example-1, example-2, example-3, example-4
        # outline-examples: {"example-1": {"edit": "gives the base `TypedDict`, which no file of the project declares, to", "class": "ChangeLog", "file": "harness/graph/change_log.py", "result": "from typing import TypedDict` after its doc comment, and `class ChangeLog(TypedDict):"}, "example-2": {"edit": "gives `edited(change: NodeChange)`, whose type comes from the module it imports *ChangeLog* from, to the operation `edited` of", "class": "EditedGraph", "file": "harness/graph/edited_graph.py", "result": "`from harness.graph.change_log import ChangeLog, NodeChange` as its one import of that module"}, "example-3": {"edit": "writes a description longer than a line of code, given on one line, of", "class": "ChangeLog", "file": "harness/graph/change_log.py", "result": "the doc comment of *ChangeLog* wrapped at 120 columns, its words as given"}, "example-4": {"edit": "takes the parameter `before`, which the body still reads, off the operation `append` of", "class": "ChangeLog", "file": "harness/graph/change_log.py", "result": "def append(self, change: NodeChange) -> NodeChange:` and no import of `before"}}
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code, and `{file}` declares the class *{class}*, beside a spec of the project that imports `before` from mamba"):
            self.projects = {row: CodeProject(IMPORTS_FILES_OF.get(row, IMPORTS_FILES), "clean_engineering", {"model": "markdown", "code": "python"}) for row in IMPORTS_EDITS}
        with when("the Agent {edit} the class *{class}* through its node tool, naming it by its code"):
            # Agent -> ooad-class.set_bases | edit_member | edit_description -> PersistentNode.persist(change)
            #   -> OoadClass.span_edited -> BaseImports.modules_of | TypeImports.told -> PythonImports.with_lines
            #   -> PythonClass.opening | PythonMemberHead (doc comment wrapped) -> NodeLines.rendered_over -> ChangeLog.passed("python")
            for row, (tool, arguments) in IMPORTS_EDITS.items():
                self.projects[row].call_from_chat(tool, **arguments)
        with then("`{file}` holds {result}, every other line as it was, and Python loads it"):
            written = {row: (self.projects[row].root / arguments["file"]).read_text(encoding="utf-8") for row, (_, arguments) in IMPORTS_EDITS.items()}
            expect(written).to(equal(IMPORTS_WRITTEN))
            for row, text in written.items():
                compile(text, IMPORTS_EDITS[row][1]["file"], "exec")
            read_back = {row: _class_read_back(written[row], "ChangeLog").intent for row in IMPORTS_READ_BACK}
            expect(read_back).to(equal(IMPORTS_READ_BACK))
        with and_("the python format has passed the edit in the Change Log"):
            for row, project in self.projects.items():
                expect((row, project.passed("python"))).to(equal((row, project.last_change)))
    with scenario("A member's description edited on its card is written under the member there and as its doc comment"):
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code"):
            self.project = CodeProject({CLASS_MODEL: CLASS_MEMBERS_MODEL_TEXT, CLASS_CODE: CLASS_CODE_TEXT}, "clean_engineering", {"model": "markdown", "code": "python"})
        with and_("`harness/graph/change_log.py` declares the class *ChangeLog* with its operation `append(change: NodeChange): NodeChange`, and `harness/graph/.context/change-log-persistence-model.md` holds its card"):
            pass
        with when("the Agent declares the operation `append(change: NodeChange): NodeChange` of the class *ChangeLog* again with the description *Keep the change at the end of the log* through its node tool, naming the class by its card"):
            # Agent -> ooad-class.edit_member -> PersistentNode.persist(change) -> PersistentNode.rendered (markdown) -> MemberEdits.made_on
            #   -> CardMember.declared -> PersistentNode.write_in("python", change) -> MemberLines.redeclared
            self.project.call_from_chat("ooad-class.edit_member", file=CLASS_MODEL, read_path="graph/change-log", member="graph/change-log/append", declaration="append(change: NodeChange): NodeChange", description="Keep the change at the end of the log")
        with then("the card holds `// Keep the change at the end of the log` under `+ append(change: NodeChange): NodeChange`, in place of the notes it had there"):
            expect((self.project.root / CLASS_MODEL).read_text(encoding="utf-8")).to(contain("+ append(change: NodeChange): NodeChange\n\t// Keep the change at the end of the log\n"))
        with and_("`harness/graph/change_log.py` holds *Keep the change at the end of the log* as the doc comment of `append`"):
            expect((self.project.root / CLASS_CODE).read_text(encoding="utf-8")).to(contain('    def append(self, change: NodeChange) -> NodeChange:\n        """Keep the change at the end of the log"""\n'))
    with scenario("A tier spec file names each scenario it replays or leaves out by the scenario path"):
        with given("Open Boards' shared story file holds a scenario called *Open a board* under Open Any Board and another under Close Any Board"):
            self.files = {**BOARD_FILES, BOARD_SHARED: f'{BOARD_FILES[BOARD_SHARED]}\n\n@shared_stories.scenario("Close Any Board", "Open a board")\ndef _(s):\n    pass\n'}
        with and_("the server tier's spec file runs *open-any-board/open-a-board* and leaves out *close-any-board/open-a-board*, because no tool closes a board"):
            self.project = BoardsProject({**self.files, BOARD_SERVER: server_tier("    'open-any-board/open-a-board',\n", '    "close-any-board/open-a-board": "no tool closes a board",\n')})
        with when("Open Any Board's scenario *Open a board* is renamed *Open every board*"):
            self.project.call_from_chat("scenario.rename", file=BOARD_SCENARIOS, read_path=BOARD_SCENARIO, name="Open every board")
        with then("the server tier's spec file runs *open-any-board/open-every-board*"):
            expect(self.project.text_of(BOARD_SERVER)).to(contain("    'open-any-board/open-every-board',\n"))
        with and_("it still leaves out *close-any-board/open-a-board*, the scenario of the same name under the other story"):
            expect(self.project.text_of(BOARD_SERVER)).to(contain('    "close-any-board/open-a-board": "no tool closes a board",\n'))
    with scenario("A story renamed is written in the scenario paths each tier spec file names"):
        with given("the server tier's spec file runs *open-any-board/open-a-board*"):
            self.project = BoardsProject({**BOARD_FILES, BOARD_SERVER: server_tier("    'open-any-board/open-a-board',\n")})
        with when("the story Open Any Board is renamed Open Every Board"):
            self.project.call_from_chat("story.rename", file=BOARD_MAP, read_path=BOARD_STORY, name="Open Every Board")
        with then("the server tier's spec file runs *open-every-board/open-a-board*, and loads"):
            expect((self.project.text_of(BOARD_SERVER), self.project.python_failure)).to(equal((server_tier("    'open-every-board/open-a-board',\n"), "")))
    with scenario("A scenario the page tier alone runs is left out of a Python tier through its node tool, its steps kept"):
        with given("Open Boards' domain tier spec file replays every scenario of the shared story file"):
            self.project = BoardsProject({**BOARD_FILES, BOARD_DOMAIN: BOARD_DOMAIN_TEXT})
        with when("the Person leaves Open Any Board's scenario *Open a board* out of the domain tier, because the page tier runs it"):
            self.project.call_from_chat("scenario.leave_out_of_tier", file=BOARD_SCENARIOS, read_path=BOARD_SCENARIO, tier="domain", reason="the page tier runs it")
        with then("the domain tier's spec file leaves out *open-any-board/open-a-board*, because the page tier runs it"):
            expect(self.project.text_of(BOARD_DOMAIN)).to(contain('LEFT_OUT = {\n    "open-any-board/open-a-board": "the page tier runs it",\n}\n\nglobals().update(replay(load_shared(__file__, "open-boards"), DomainTier(), left_out=LEFT_OUT))\n'))
        with and_("the shared story file still holds the scenario's steps, so no story test is told it lost them"):
            expect(self.project.text_of(BOARD_SHARED)).to(equal(BOARD_FILES[BOARD_SHARED]))
