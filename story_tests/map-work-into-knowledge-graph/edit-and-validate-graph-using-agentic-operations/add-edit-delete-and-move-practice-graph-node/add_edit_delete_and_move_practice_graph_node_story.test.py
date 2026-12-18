from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

from expects import contain, equal, expect

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.bdd.model.bdd_model import BddModel  # noqa: E402
from cdd_guidance.practices.bdd.model.specs_on_graph import SpecsOnGraph  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import DESK_CARD, FILES as CLASS_FILES, LEDGER  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES as BOARD_FILES, MAP_FILE, SCENARIO as OPEN_A_BOARD, SCENARIOS_FILE, SHARED_FILE, TWO_STORIES, BoardsProject  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import COPIES, FILES as BOOKSHOP_FILES, SCENARIOS as BOOKSHOP_SCENARIOS, Shop  # noqa: E402
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap  # noqa: E402
from cdd_guidance.practices.ux.ux import Ux  # noqa: E402
from harness.graph.graph import PracticeNodes  # noqa: E402
from harness.graph.rule_fixture import RuleFixture  # noqa: E402
from story_test import and_, background, but_, given, scenario, story, then, when  # noqa: E402,F401

# Epic: Edit And Validate Graph Using Agentic Operations
# Orders: 0.11.1.2

# Story: Add Edit Delete And Move Practice Graph Node
# Actor: Guidance
# | ### Domain terms
# |
# | - ++story map++ — the Stories model the knowledge graph read from `.context/story-map.md`, each epic, sub-epic and story a node.
# | - ++node edit++ — one base edit on `ModelNode` (add under a parent, rename, move before a sibling, remove), which changes the node in the graph and its own lines in its file, and keeps the file as read.
# |
# | > Evidence: every scenario here is Intended (`.sessions/graph-fixes/model-editing-strategy.md`, section 1). `epic.new_story`, `story.rename`, `story.move_before` and `story.remove` exist on the Stories node toolsets.

# The checkout map of the story's Examples: the epic Sell Books, its sub-epic Fill Cart, and the stories Add Book To Cart
# and Remove Book From Cart under it.
CHECKOUT = "# (E) Sell Books\n## (E) Fill Cart\n### (S) Shopper --> Add Book To Cart\n### (S) Shopper --> Remove Book From Cart\n"
FILL_CART = "sell-books/fill-cart"
ADD_BOOK, REMOVE_BOOK = f"{FILL_CART}/add-book-to-cart", f"{FILL_CART}/remove-book-from-cart"


def checkout() -> BoardsProject:
    """The checkout map on a project of its own, its story map shown, as a chat's first call shows it."""
    return BoardsProject({MAP_FILE: CHECKOUT}, shown_first=MAP_FILE)


def shown(project: BoardsProject) -> dict:
    """The story map as story-map.show answers a chat."""
    return json.loads(json.dumps(project.server.invoke("story-map.show", {"file": MAP_FILE}), default=data_of))


def refusal_of(made) -> str:
    """What made's refusal says; empty when the edit was taken."""
    try:
        made()
    except Exception as refused:  # noqa: BLE001 - the step reads what the refusal says
        return str(refused)
    return ""


# The rows of the outline A node given the path another node holds is refused, each on the project its practice's own
# examples read: the boards of the Stories practice, the Bookshop's Examples table, the shop of Clean Engineering's class
# facts with a second Shelf in desk, the ordering and shipping UX maps, and the shop's specs, once for each spec edit.
_BOARDS = {
    **BOARD_FILES,
    MAP_FILE: f"{BOARD_FILES[MAP_FILE]}## (S) Person --> List Boards\n# (E) Keep Boards\n## (E) List Boards\n### (S) Person --> Keep A Board\n",
    SCENARIOS_FILE: f"{BOARD_FILES[SCENARIOS_FILE]}\n#### Scenario: Shut a board\n\n*When* the Person shuts the board\n",
}
_OPEN_ANY_BOARD = "show-boards/open-boards/open-any-board"
# Open Any Board with a story test of its own, in its story's folder, in place of the shared story file: a scenario added to
# the story is written there with nothing in it (card 21d0ecf4fc85).
_OPEN_ANY_BOARD_TEST = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.py"
_OWN_STORY_TEST = {
    MAP_FILE: BOARD_FILES[MAP_FILE],
    SCENARIOS_FILE: BOARD_FILES[SCENARIOS_FILE],
    _OPEN_ANY_BOARD_TEST: (
        'from story_test import given, scenario, story, then, when\n\n# Story: Open Any Board\nwith story("Open Any Board"):\n'
        '    with scenario("Open a board"):\n        with given("the session holds a board"):\n            pass\n'
        '        with when("the Person presses the board"):\n            pass\n        with then("the board opens"):\n            pass\n'
    ),
}
_UX_MAP = JsonUxMap().parse((Path(cdd_guidance.practices.__file__).parent / "ux" / "model" / "_examples" / "trip" / "ordering-ux-map.json").read_text(encoding="utf-8")).save()
_UX_FILES = {"ux/ux.json": _UX_MAP, "shipping/ux.json": _UX_MAP.replace('"name": "ordering"', '"name": "shipping"', 1)}


class PathsHeld:
    """Each row's project, the text of its files before its edit, and what its edit was refused with."""

    def __init__(self) -> None:
        self.boards = BoardsProject(_BOARDS)
        self.bookshop = Shop(BOOKSHOP_FILES)
        self.classes = EditedProject({**CLASS_FILES, "desk/rack.py": "class Shelf:\n    pass\n"})
        self.maps = RuleFixture(Ux, _UX_FILES)
        self.specs = SpecsOnGraph()
        self.moved_specs = SpecsOnGraph()
        self.headed_twice = BoardsProject(_HEADED_TWICE)
        self.left_under_keep_boards = BoardsProject(_LEFT_UNDER_KEEP_BOARDS)
        self._before = self._texts()
        self.refused: dict[str, str] = {}
        self._after: dict[str, dict[str, str]] = {}
        # The last position each row's change log gave, before its edit and after it.
        self.positions: dict[str, tuple[int, int]] = {}

    def _log_of(self, project: str) -> Any:
        """The change log of the graph project's edits are made on."""
        graphs = {
            "boards": lambda: ToolCall({}, self.boards.root).session.graph,
            "bookshop": lambda: self.bookshop.graph,
            "classes": lambda: self.classes.graph,
            "maps": lambda: self.maps.practice.reading.graph,
            "specs": lambda: self.specs.practice.reading.graph,
            "moved specs": lambda: self.moved_specs.practice.reading.graph,
            "headed twice": lambda: ToolCall({}, self.headed_twice.root).session.graph,
            "left under keep boards": lambda: ToolCall({}, self.left_under_keep_boards.root).session.graph,
        }
        return graphs[project]().changes

    def _texts(self) -> dict[str, dict[str, str]]:
        """The text of every file of each project."""
        projects = {"boards": self.boards.root, "bookshop": self.bookshop.root, "classes": self.classes.root, "maps": self.maps.root, "specs": self.specs.root, "moved specs": self.moved_specs.root, "headed twice": self.headed_twice.root, "left under keep boards": self.left_under_keep_boards.root}
        return {name: {path.relative_to(root).as_posix(): path.read_text(encoding="utf-8") for path in sorted(root.rglob("*")) if path.is_file() and not {".sessions", ".git"} & set(path.relative_to(root).parts)} for name, root in projects.items()}

    def is_as_it_was(self, example: str) -> bool:
        """Whether every file of the project example's edit was made on is as it was before."""
        project = _PROJECT_OF[example]
        return self._after[project] == self._before[project]

    def made(self) -> None:
        """Make each row's edit through its tool, as the Agent makes it."""
        boards, ordering = self.boards, next(node for node in self.maps.practice.reading.in_graph.nodes() if node.type == "UxMap" and node.name == "ordering")
        edits = {
            "scenario renamed": lambda: boards.call_from_chat("scenario.rename", file=SCENARIOS_FILE, read_path=f"{_OPEN_ANY_BOARD}/shut-a-board", name="Open a board"),
            "sub-epic moved": lambda: boards.call_from_chat("epic.move_under", file=MAP_FILE, read_path="keep-boards/list-boards", parent="show-boards"),
            "column renamed": lambda: self.bookshop.answer("scenario.rename_column", file=BOOKSHOP_SCENARIOS, read_path=COPIES, column="copies", name="total"),
            "concept renamed": lambda: self.classes.call("ooad-class.rename_concept", file=DESK_CARD, read_path="desk/tray", concept="desk/tray/emptying", name="Holding the Lines"),
            "class moved": lambda: self.classes.call("ooad-class.move_to", file=LEDGER, read_path="shop/shelf", to="desk"),
            "UX map renamed": lambda: ordering.rename("Shipping"),
            "spec renamed": lambda: self.specs.standing(BddModel, "shelf-spec").rename("Cart"),
            "spec moved": lambda: self.moved_specs.standing(BddModel, "shelf-spec").move_to("shop/ui/basket_spec.py"),
            "scenarios moved": lambda: self.headed_twice.call_from_chat("story.move_scenarios_to", file=_CLOSE_SCENARIOS, read_path=_CLOSE_ANY_BOARD, into=SCENARIOS_FILE),
            "story tests moved": lambda: self.left_under_keep_boards.call_from_chat("epic.move_story_tests", file=MAP_FILE, read_path="show-boards/open-boards", old_path="keep-boards"),
        }
        for example, edit in edits.items():
            log = self._log_of(_PROJECT_OF[example])
            before = log.last_position
            self.refused[example] = refusal_of(edit)
            self.positions[example] = (before, log.last_position)
        self._after = self._texts()


# The path each row's held node stands at, which its refusal names.
HELD_AT = {
    "scenario renamed": f"{_OPEN_ANY_BOARD}/open-a-board",
    "sub-epic moved": "show-boards/list-boards",
    "column renamed": "total",
    "concept renamed": "Holding the Lines",
    "class moved": "desk/shelf",
    "UX map renamed": "shipping",
    "spec renamed": "cart",
    "spec moved": "basket-spec",
    "scenarios moved": SCENARIOS_FILE,
    "story tests moved": "story_tests/show-boards/open-boards/close-any-board/close_any_board_story.test.md",
}


# The shop of the outline An edit answers its node at the path the graph holds it at: a class Ledger in the module shop,
# its model card beside its code, on the boards project that holds the scenario Open a board.
_SHOP_CARD, _LEDGER_CODE = "shop/.context/shop-model.md", "shop/ledger.py"
_SHOP = {
    "shop/.context/module-context.md": "# shop\n",
    _SHOP_CARD: "# shop\n\n## Ledger\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n",
    _LEDGER_CODE: "class Ledger:\n    balance: int\n\n    def record(self, entry: str) -> str:\n        return entry\n",
}
_OPEN_A_BOARD = f"{_OPEN_ANY_BOARD}/open-a-board"
# Ledger as code that reads its fields through read-only properties writes it, with no constructor yet, its card listing
# them as properties.
_READ_ONLY_SHOP = {
    "shop/.context/module-context.md": "# shop\n",
    _SHOP_CARD: "# shop\n\n## Ledger\n\n------\n+ owner: str {property}\n+ note: str {property}\n----\n",
    _LEDGER_CODE: "class Ledger:\n    @property\n    def owner(self) -> str:\n        return self._owner\n\n    @property\n    def note(self) -> str:\n        return self._note\n",
}

# Ledger's read-only property owner answering a field of another name, _held_by.
_HELD_BY_SHOP = {
    **_READ_ONLY_SHOP,
    _SHOP_CARD: "# shop\n\n## Ledger\n\n------\n+ owner: str {property}\n----\n",
    _LEDGER_CODE: "class Ledger:\n    @property\n    def owner(self) -> str:\n        return self._held_by\n",
}
# Ledger's read-only property label, which joins two fields and answers no one of them.
_JOINED_LABEL_SHOP = {
    **_READ_ONLY_SHOP,
    _SHOP_CARD: "# shop\n\n## Ledger\n\n------\n+ label: str {property}\n----\n",
    _LEDGER_CODE: "class Ledger:\n    @property\n    def label(self) -> str:\n        return f\"{self._owner}: {self._note}\"\n",
}
# Ledger extending Record, whose read-only property owner answers the field _owner.
_INHERITED_OWNER_SHOP = {
    **_READ_ONLY_SHOP,
    _SHOP_CARD: "# shop\n\n## Record\n\n------\n+ owner: str {property}\n----\n\n## Ledger : Record\n\n----\n",
    _LEDGER_CODE: "class Record:\n    @property\n    def owner(self) -> str:\n        return self._owner\n\n\nclass Ledger(Record):\n    pass\n",
}


def _brace_shop(code: str, fields: str) -> dict[str, str]:
    """The shop with Ledger written in code, a TypeScript or JavaScript file, declaring fields, its card listing owner
    and note."""
    return {
        "shop/.context/module-context.md": "# shop\n",
        _SHOP_CARD: "# shop\n\n## Ledger\n\n------\n+ owner\n+ note\n----\n",
        code: f"export class Ledger {{\n  {fields}\n}}\n",
    }

# The story Close Any Board beside Open Any Board, its scenario Close a board in a scenarios file of its own in its
# story's folder, which story.move_scenarios_to moves into the scenarios file of Open Boards.
_CLOSE_SCENARIOS = "story_tests/show-boards/open-boards/close-any-board/close_any_board_story.test.md"
_CLOSE_ANY_BOARD = "show-boards/open-boards/close-any-board"
_CLOSE_A_BOARD = f"{_CLOSE_ANY_BOARD}/close-a-board"
_CLOSE_FILES = {
    **BOARD_FILES,
    MAP_FILE: f"{BOARD_FILES[MAP_FILE]}### (S) Person --> Close Any Board\n",
    _CLOSE_SCENARIOS: "# Sub-epic: Open Boards\n\n## Story: Close Any Board\n\n#### Scenario: Close a board\n\n*When* the Person closes the board  \n*Then* the list of boards shows\n",
}
# Close Any Board headed in its own scenarios file and in the scenarios file of Open Boards, each with a scenario of its
# own: a move of its scenarios into the file of Open Boards would head it there twice.
_HEADED_TWICE = {
    **_CLOSE_FILES,
    SCENARIOS_FILE: f"{BOARD_FILES[SCENARIOS_FILE]}\n## Story: Close Any Board\n\n#### Scenario: Shut the board\n\n*When* the Person shuts the board\n",
}
# Close Any Board's scenarios file in its story's folder, and another with other text left under keep-boards, a folder an
# older move of Open Boards left: epic.move_story_tests would put the one left behind over the one in place.
_LEFT_UNDER_KEEP_BOARDS = {
    **_CLOSE_FILES,
    _CLOSE_SCENARIOS.replace("show-boards/open-boards/", "keep-boards/"): "# Sub-epic: Open Boards\n\n## Story: Close Any Board\n\n#### Scenario: Shut the board\n\n*When* the Person shuts the board\n",
}
# The browser story test of Open Boards, beside its shared story test: each scenario a describe inside its story's.
_BROWSER_TEST = "story_tests/show-boards/open-boards/open-boards.story.ui.spec.ts"


def _described(story: str, *scenarios: str) -> str:
    """story's describe, each of scenarios a describe inside it holding the one test its Then is."""
    inside = "\n".join(f"  test.describe('{name}', () => {{\n    test('Then {then}', async ({{ page }}) => {{\n      await page.check()\n    }})\n  }})\n" for name, then in scenarios)
    return f"test.describe('{story}', () => {{\n{inside}}})\n"


_OPEN, _CLOSE, _LOCK = ("Open a board", "the board opens"), ("Close a board", "the board closes"), ("Lock a board", "the board locks")
_BROWSER_HEAD = "import { test } from '@playwright/test'\n\n"
# Close Someone's Board as a browser story test writes it in a describe quoted with apostrophes.
_SOMEONES_DESCRIBED = "Close Someone\\'s Board"


def paths_in(answered: object) -> list[str]:
    """The path of each node an answer holds, at any depth, in the order it holds them."""
    if isinstance(answered, list):
        return [path for each in answered for path in paths_in(each)]
    if not isinstance(answered, dict):
        return []
    own = [answered["path"]] if isinstance(answered.get("path"), str) and "node_id" in answered else []
    return own + [path for key, value in answered.items() if key != "path" for path in paths_in(value)]


class AnswersSent:
    """Each row's edit made as a chat makes it, on a project of the boards and the shop, and what the chat was sent."""

    def __init__(self) -> None:
        self.project = BoardsProject({**BOARD_FILES, **_SHOP}, toolsets=("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",))
        self.sent: dict[str, dict] = {}

    def made(self) -> None:
        """Make each row's edit through its tool, keeping what the chat was sent."""
        edits = {
            "member added": ("ooad-class.new_member", {"file": _SHOP_CARD, "read_path": "shop/ledger", "declaration": "close(): None"}),
            "step added": ("scenario.new_step", {"file": SCENARIOS_FILE, "read_path": _OPEN_A_BOARD, "step_type": "When", "text": "the Person presses another board"}),
        }
        for example, (tool, arguments) in edits.items():
            self.project.call_from_chat(tool, **arguments)
            self.sent[example] = self.project.sent


class TenRenames:
    """Ten renames of the three steps of Open a board in one graph.batch, as a chat sends it and as the Knowledge Graph,
    a view, sends it, each on a project of the boards of its own, with what each was sent."""

    def __init__(self) -> None:
        self.chat, self.view = BoardsProject(), BoardsProject()
        self.edits = [{"tool": "step.rename", "arguments": {"file": SCENARIOS_FILE, "read_path": f"{_OPEN_A_BOARD}/step-{index % 3 + 1}", "name": f"the board number {index} opens"}} for index in range(10)]
        self.sent: dict = {}
        self.viewed: dict = {}

    def made(self) -> None:
        self.chat.call_from_chat("graph.batch", edits=self.edits)
        self.sent = self.chat.sent
        call = ToolCall({"edits": self.edits}, self.view.root, ToolRequest(tool="graph.batch", mcp_host=SimpleNamespace(checkout_toolsets=self.view.server), from_a_view=True))
        with CALLS_BEING_ANSWERED.answering(call):
            self.viewed = json.loads(json.dumps(self.view.server.answer("graph.batch", call), default=data_of))
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()

    @property
    def nodes_sent(self) -> list[list[dict]]:
        """Each node each edit answered the chat, made or changed, in the order made."""
        return [[*edit["made"], *edit["changed"]] for edit in self.sent["edits"]]


# The path each row's node stands at in the knowledge graph.
ANSWERED_AT ={"member added": "shop/ledger", "step added": _OPEN_A_BOARD}


# The project each row's edit is made on.
_PROJECT_OF = {"scenario renamed": "boards", "sub-epic moved": "boards", "column renamed": "bookshop", "concept renamed": "classes", "class moved": "classes", "UX map renamed": "maps", "spec renamed": "specs", "spec moved": "moved specs", "scenarios moved": "headed twice", "story tests moved": "left under keep boards"}


def story_names(shown: dict) -> list[str]:
    """The name of each story the story map shown holds, epic by epic."""
    names, pending = [], list(shown["epics"])
    while pending:
        epic = pending.pop(0)
        names += [held["name"] for held in epic.get("stories", [])]
        pending += epic.get("epics", []) + epic.get("sub_epics", [])
    return names


with story("Add Edit Delete And Move Practice Graph Node"):
    with scenario("A story is added under its sub-epic"):
        with given("the ++story map++ holds the epic ++Sell Books++ with the sub-epic ++Fill Cart++"):
            self.project = checkout()
        with and_("++Fill Cart++ holds the story ++Add Book To Cart++"):
            expect(story_names(shown(self.project))).to(contain('Add Book To Cart'))
        with when("the Agent adds the story Empty Cart under ++Fill Cart++ through epic.new_story"):
            self.project.call_from_chat('epic.new_story', file=MAP_FILE, read_path=FILL_CART, name='Empty Cart', actor='Shopper')
        with then("the ++story map++ holds Empty Cart after ++Add Book To Cart++ under ++Fill Cart++"):
            names = story_names(shown(self.project))
            expect(names.index('Empty Cart')).to(equal(names.index('Add Book To Cart') + 2))
        with and_("`.context/story-map.md` holds Empty Cart's heading under ++Fill Cart++'s heading, its other lines as they were"):
            expect(self.project.text_of(MAP_FILE)).to(equal(f'{CHECKOUT}### (S) Shopper --> Empty Cart\n'))
    with scenario("A story is renamed"):
        with given("++Fill Cart++ holds the story ++Add Book To Cart++"):
            self.project = checkout()
        with when("the Agent renames ++Add Book To Cart++ to Put Book In Cart through story.rename"):
            self.project.call_from_chat('story.rename', file=MAP_FILE, read_path=ADD_BOOK, name='Put Book In Cart')
        with then("the ++story map++ holds Put Book In Cart under ++Fill Cart++"):
            expect(story_names(shown(self.project))).to(equal(['Put Book In Cart', 'Remove Book From Cart']))
        with and_("`.context/story-map.md` holds Put Book In Cart on the line that held ++Add Book To Cart++"):
            expect(self.project.text_of(MAP_FILE)).to(equal(CHECKOUT.replace('Add Book To Cart', 'Put Book In Cart')))
    with scenario("A story is moved before its sibling"):
        with given("++Fill Cart++ holds ++Add Book To Cart++ and then ++Remove Book From Cart++"):
            self.project = checkout()
        with when("the Agent moves ++Remove Book From Cart++ before ++Add Book To Cart++ through story.move_before"):
            self.project.call_from_chat('story.move_before', file=MAP_FILE, read_path=REMOVE_BOOK, other=ADD_BOOK)
        with then("++Fill Cart++ holds ++Remove Book From Cart++ and then ++Add Book To Cart++"):
            expect(story_names(shown(self.project))).to(equal(['Remove Book From Cart', 'Add Book To Cart']))
        with and_("`.context/story-map.md` holds the two stories' headings in that order"):
            expect(self.project.text_of(MAP_FILE).splitlines()[2:]).to(equal(['### (S) Shopper --> Remove Book From Cart', '### (S) Shopper --> Add Book To Cart']))
    with scenario("A sub-epic is removed with the nodes under it"):
        with given("++Fill Cart++ holds ++Add Book To Cart++ and ++Remove Book From Cart++"):
            self.project = checkout()
        with when("the Agent removes ++Fill Cart++ through epic.remove"):
            self.project.call_from_chat('epic.remove', file=MAP_FILE, read_path=FILL_CART)
        with then("the ++story map++ holds ++Sell Books++ with no ++Fill Cart++"):
            expect([epic['name'] for epic in shown(self.project)['epics']]).to(equal(['Sell Books']))
        with and_("the ++story map++ holds neither ++Add Book To Cart++ nor ++Remove Book From Cart++"):
            expect(story_names(shown(self.project))).to(equal([]))
        with and_("`.context/story-map.md` holds none of their lines"):
            expect(self.project.text_of(MAP_FILE)).to(equal('# (E) Sell Books\n'))
    with scenario("A node of a type its parent cannot hold is refused"):
        with given("the ++story map++ holds the story ++Add Book To Cart++"):
            self.project = checkout()
        with when("the Agent adds an epic under ++Add Book To Cart++"):
            self.refused = refusal_of(lambda: self.project.call_from_chat('story.new_epic', file=MAP_FILE, read_path=ADD_BOOK, name='Gift Wrap'))
        with then("the Agent receives a refusal saying a story holds no epic"):
            expect(self.refused).to(contain('story.new_epic', 'not a tool'))
        with and_("`.context/story-map.md` holds the same lines it held before"):
            expect(self.project.text_of(MAP_FILE)).to(equal(CHECKOUT))
    with scenario("A node named as its sibling is refused"):
        with given("++Fill Cart++ holds the story ++Add Book To Cart++"):
            self.project = checkout()
        with when("the Agent adds a second story named Add Book To Cart under ++Fill Cart++ through epic.new_story"):
            self.refused = refusal_of(lambda: self.project.call_from_chat('epic.new_story', file=MAP_FILE, read_path=FILL_CART, name='Add Book To Cart', actor='Shopper'))
        with then("the Agent receives a refusal saying ++Fill Cart++ already holds Add Book To Cart"):
            expect(self.refused).to(contain('Add Book To Cart'))
        with and_("`.context/story-map.md` holds the same lines it held before"):
            expect(self.project.text_of(MAP_FILE)).to(equal(CHECKOUT))
    with scenario("A node given the path another node holds is refused"):
        # examples: scenario renamed, sub-epic moved, column renamed, concept renamed, class moved, UX map renamed, spec renamed, spec moved, scenarios moved, story tests moved
        # outline-examples: {"scenario renamed": {"example": "scenario renamed", "edit": "a rename to Open a board", "tool": "scenario.rename", "node": "the scenario Shut a board", "held": "the scenario Open a board of the same story"}, "sub-epic moved": {"example": "sub-epic moved", "edit": "a move under the epic Show Boards", "tool": "epic.move_under", "node": "the sub-epic Keep Boards > List Boards", "held": "the story Show Boards > List Boards"}, "column renamed": {"example": "column renamed", "edit": "a rename to total", "tool": "scenario.rename_column", "node": "the column copies of an Examples table", "held": "the column total of the same table"}, "concept renamed": {"example": "concept renamed", "edit": "a rename to Holding the Lines", "tool": "ooad-class.rename_concept", "node": "the concept Emptying of the class Tray", "held": "the concept Holding the Lines of the same class"}, "class moved": {"example": "class moved", "edit": "a move to the module desk", "tool": "ooad-class.move_to", "node": "the class shop > Shelf", "held": "the class desk > Shelf another file of desk declares"}, "UX map renamed": {"example": "UX map renamed", "edit": "a rename to Shipping", "tool": "ux-map.rename", "node": "the UX map ordering", "held": "the UX map shipping"}, "spec renamed": {"example": "spec renamed", "edit": "a rename to Cart", "tool": "spec.rename", "node": "the spec shelf spec", "held": "the spec cart"}, "spec moved": {"example": "spec moved", "edit": "a move to the file shop/ui/basket_spec.py", "tool": "spec.move_to", "node": "the spec shelf spec", "held": "the spec basket spec of shop/basket.spec.ts"}, "scenarios moved": {"example": "scenarios moved", "edit": "a move into the scenarios file of Open Boards", "tool": "story.move_scenarios_to", "node": "the story Close Any Board in its own scenarios file", "held": "the story Close Any Board the scenarios file of Open Boards heads already"}, "story tests moved": {"example": "story tests moved", "edit": "a move of the story tests left under keep-boards to the epic's folder", "tool": "epic.move_story_tests", "node": "the story test of Close Any Board left under keep-boards", "held": "the story test of Close Any Board under show-boards, with other text"}}
        with given("<held> stands at the path <edit> would give <node>"):
            self.held = PathsHeld()
        with when("the Agent makes <edit> through <tool>"):
            self.held.made()
        with then("the Agent receives a refusal naming <held>, before any line is written"):
            expect({example: (HELD_AT[example] in said, self.held.is_as_it_was(example)) for example, said in self.held.refused.items()}).to(equal({example: (True, True) for example in HELD_AT}))
        with and_("the change log is given no change for <edit>, so nothing waits on it or replays it"):
            expect({example: after - before for example, (before, after) in self.held.positions.items()}).to(equal({example: 0 for example in HELD_AT}))
    with scenario("An edit answers its node at the path the graph holds it at"):
        # examples: member added, step added
        # outline-examples: {"member added": {"example": "member added", "edit": "an operation close added to Ledger", "tool": "ooad-class.new_member", "node": "the class Ledger of the module shop", "path": "shop/ledger"}, "step added": {"example": "step added", "edit": "a When step added to Open a board", "tool": "scenario.new_step", "node": "the scenario Open a board of the story Open Any Board", "path": "show-boards/open-boards/open-any-board/open-a-board"}}
        with given("<node> stands at <path> in the knowledge graph"):
            self.answers = AnswersSent()
        with when("the Agent makes <edit> through <tool>"):
            self.answers.made()
        with then("the Agent's answer names <node> at <path>, as the next tool names it"):
            expect({example: sent["path"] for example, sent in self.answers.sent.items()}).to(equal(ANSWERED_AT))
        with and_("the answer names each node it holds under <node> at the path the graph holds that node at"):
            expect({example: [path for path in paths_in(sent)[1:] if not path.startswith(f"{ANSWERED_AT[example]}/")] for example, sent in self.answers.sent.items()}).to(equal({example: [] for example in ANSWERED_AT}))
    with scenario("Each node a batch made is answered at the path the graph holds it at once the batch is done"):
        with given("the first step of the scenario Open a board stands at show-boards/open-boards/open-any-board/open-a-board/step-1"):
            self.project = BoardsProject()
        with when("the Agent chains two And lines onto that step in one graph.batch through step.new_continuation"):
            chained = [{"tool": "step.new_continuation", "arguments": {"file": SCENARIOS_FILE, "read_path": f"{_OPEN_A_BOARD}/step-1", "keyword": "And", "text": text}} for text in ("the board is new", "the board is empty")]
            self.batch = self.project.call_from_chat("graph.batch", edits=chained)
            self.made = [[each["entry"]["node"]["path"] for each in edit["made"]] for edit in self.batch["edits"]]
        with then("the batch answers the first line it made at show-boards/open-boards/open-any-board/open-a-board/step-1/step-1"):
            expect(self.made[0]).to(equal([f"{_OPEN_A_BOARD}/step-1/step-1"]))
        with and_("the batch answers the second line it made at show-boards/open-boards/open-any-board/open-a-board/step-1/step-2"):
            expect(self.made[1]).to(equal([f"{_OPEN_A_BOARD}/step-1/step-2"]))
        with and_("the batch's answer, the step the lines were chained onto, names each line under it by the id and the path the graph holds that line at"):
            held = [(each["entry"]["node"]["node_id"], each["entry"]["node"]["path"]) for edit in self.batch["edits"] for each in edit["made"]]
            expect([(each["node_id"], each["read_path"]) for each in self.batch["answer"]["ands"]]).to(equal(held))
    with scenario("Each node under a node a batch made is answered at the path the graph holds it at once the batch is done"):
        with given("the story Close Any Board holds the scenario Close a board, with the steps the Person closes the board and the list of boards shows, in a scenarios file of its own"):
            self.project = BoardsProject(_CLOSE_FILES)
        with when("the Agent moves the scenarios of Close Any Board into the scenarios file of Open Boards and renames the first step of Close a board, in one graph.batch through story.move_scenarios_to and step.rename"):
            edits = [
                {"tool": "story.move_scenarios_to", "arguments": {"file": _CLOSE_SCENARIOS, "read_path": _CLOSE_ANY_BOARD, "into": SCENARIOS_FILE}},
                {"tool": "step.rename", "arguments": {"file": SCENARIOS_FILE, "read_path": f"{_CLOSE_A_BOARD}/step-1", "name": "the Person shuts the board"}},
            ]
            call = ToolCall({"edits": edits}, self.project.root, ToolRequest(tool="graph.batch", mcp_host=SimpleNamespace(checkout_toolsets=self.project.server), from_a_view=True))
            with CALLS_BEING_ANSWERED.answering(call):
                self.moved = json.loads(json.dumps(self.project.server.answer("graph.batch", call), default=data_of))["edits"][0]["made"]
            WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        with then("the batch answers the scenario it made, Close a board, at show-boards/open-boards/close-any-board/close-a-board"):
            expect([each["entry"]["node"]["path"] for each in self.moved]).to(equal([_CLOSE_A_BOARD]))
        with and_("it answers the two steps under Close a board at show-boards/open-boards/close-any-board/close-a-board/step-1 and show-boards/open-boards/close-any-board/close-a-board/step-2, the renamed one among them"):
            expect([step["node"]["path"] for each in self.moved for step in each["entry"]["children"]]).to(equal([f"{_CLOSE_A_BOARD}/step-1", f"{_CLOSE_A_BOARD}/step-2"]))
    with scenario("A node moved under the top of the map is refused, saying where to drop it"):
        with given("the story map holds the epic Sell Books with the sub-epic Fill Cart"):
            self.project = checkout()
        with when("the Agent moves Fill Cart under the Story Map, the top of the map, through epic.move_under"):
            self.refused = refusal_of(lambda: self.project.call_from_chat('epic.move_under', file=MAP_FILE, read_path=FILL_CART, parent={"file": MAP_FILE, "read_path": ""}))
        with then("the Agent receives a refusal saying the Story Map is the top of the map, not an epic, and to drop Fill Cart on an epic"):
            expect(self.refused).to(equal("move_under on Fill Cart refused: Story Map is the top of the map, not an epic: drop it on an epic"))
        with and_("`.context/story-map.md` holds the same lines it held before"):
            expect(self.project.text_of(MAP_FILE)).to(equal(CHECKOUT))
    with scenario("A batch of ten edits answers the Agent each node without the rules it runs"):
        with given("the scenario Open a board of the story Open Any Board holds three steps, each running every rule of its kind"):
            self.renames = TenRenames()
        with when("the Agent renames those steps ten times in one graph.batch through step.rename"):
            self.renames.made()
        with then("the Agent's answer names, for each of the ten edits, the step it made or changed by its id, path and file, and the scenario it sits under"):
            # Which step path each is answered at is card 9652703c6038's: a renamed step is answered at its name alone, "step-1".
            named = [[(each["node"]["node_id"].startswith("stories:"), bool(each["node"]["path"]), each["node"]["file_named_by_tools"], each["under"]) for each in nodes] for nodes in self.renames.nodes_sent]
            expect(named).to(equal([[(True, True, SCENARIOS_FILE, f"stories:Scenario:{SCENARIOS_FILE}:Open a board")]] * 10))
        with and_("the answer names no rule a step runs that found nothing on it, the Agent asking graph.return_nodes for them"):
            expect([[(sorted(each), each["findings"]) for each in nodes] for nodes in self.renames.nodes_sent]).to(equal([[(["after", "findings", "node", "under"], [])]] * 10))
        with and_("the whole answer holds fewer than 10,000 characters, where each edit took about 3,000 before"):
            expect(len(json.dumps(self.renames.sent)) < 10_000).to(equal(True))
        with and_("the Knowledge Graph, sending the same batch, is answered each step's tree entry with the rules it runs, as its tree draws it"):
            expect([[bool(each["entry"]["rules"]) for each in [*edit["made"], *edit["changed"]]] for edit in self.renames.viewed["edits"]]).to(equal([[True]] * 10))
    with scenario("A scenario added on its own is given its steps once its files are read again"):
        with given("the Agent added the scenario Close the board to the story Open Any Board through story.new_scenario, so its scenarios file holds its heading with no steps and its story test holds it with nothing in it"):
            self.project = BoardsProject(_OWN_STORY_TEST)
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=_OPEN_ANY_BOARD, name="Close the board")
        with when("the graph reads the scenarios file and the story test again"):
            self.project.call_from_chat("graph.refresh", paths=[SCENARIOS_FILE, _OPEN_ANY_BOARD_TEST])
        with and_("the Agent adds a Given to Close the board through scenario.new_step, naming it by its scenarios file"):
            self.refused = refusal_of(lambda: self.project.call_from_chat("scenario.new_step", file=SCENARIOS_FILE, read_path=f"{_OPEN_ANY_BOARD}/close-the-board", step_type="given", text="the board is open"))
        with then("the scenarios file holds that Given under the heading of Close the board"):
            expect((self.refused, self.project.text_of(SCENARIOS_FILE).endswith("#### Scenario: Close the board\n\n*Given* the board is open\n"))).to(equal(("", True)))
    with scenario("A scenario added again under a name its story holds is refused before anything is written"):
        with given("the scenarios file of the story Open Any Board holds the scenario Close the board with no steps, its story test holds it with nothing in it, and the graph has read both again"):
            self.project = BoardsProject(_OWN_STORY_TEST)
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=_OPEN_ANY_BOARD, name="Close the board")
            self.project.call_from_chat("graph.refresh", paths=[SCENARIOS_FILE, _OPEN_ANY_BOARD_TEST])
        with when("the Agent adds a scenario named Close the board to Open Any Board through story.new_scenario"):
            self.refused = refusal_of(lambda: self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=_OPEN_ANY_BOARD, name="Close the board"))
        with then("the Agent receives a refusal saying Open Any Board already holds Close the board"):
            expect(self.refused).to(contain("Open Any Board already holds a scenario called Close the board"))
        with and_("the scenarios file holds the heading of Close the board once"):
            expect(self.project.text_of(SCENARIOS_FILE).count("#### Scenario: Close the board")).to(equal(1))
    with scenario("A class added after a card whose class code declares is declared in that code too"):
        with given("the model card of the module shop holds the class Ledger, which shop/ledger.py declares, its model written in markdown and python"):
            self.shop = EditedProject(_SHOP)
        with when("the Agent adds the class Receipt after Ledger on that card through ooad-class.new_class_after"):
            self.answered = self.shop.call("ooad-class.new_class_after", file=_SHOP_CARD, read_path="shop/ledger", name="Receipt", description="What a sale gives the shopper.")
        with then("the model card holds Receipt's card just after Ledger's"):
            expect(self.shop.texts[_SHOP_CARD]).to(equal(f"{_SHOP[_SHOP_CARD]}\n## Receipt\n\nWhat a sale gives the shopper.\n"))
        with and_("shop/receipt.py, a file of its own in the folder of shop/ledger.py, declares Receipt, its description as its doc comment, and shop/ledger.py stays as it was"):
            texts = self.shop.texts
            expect((texts.get("shop/receipt.py"), texts[_LEDGER_CODE])).to(equal(('class Receipt:\n    """What a sale gives the shopper."""\n\n    pass\n', _SHOP[_LEDGER_CODE])))
        with and_("the Agent is answered Receipt at shop/receipt, the one path the graph holds it at"):
            held = [node.path for node in self.shop.graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass") if node.name == "Receipt"]
            expect((self.answered["path"], held)).to(equal(("shop/receipt", ["shop/receipt"])))
    with scenario("A step added after a step of its own type is written as an And of that step"):
        with given("the scenario Open a board of the story Open Any Board ends with the Then saying the board opens"):
            self.project = BoardsProject()
        with when("the Agent adds a Then saying the board shows its tickets to Open a board through scenario.new_step"):
            self.project.call_from_chat("scenario.new_step", file=SCENARIOS_FILE, read_path=_OPEN_A_BOARD, step_type="then", text="the board shows its tickets")
        with then("the scenarios file holds the board shows its tickets as an And line under the board opens"):
            expect(self.project.text_of(SCENARIOS_FILE)).to(equal(f"{BOARD_FILES[SCENARIOS_FILE][:-1]}  \n  *And* the board shows its tickets\n"))
        with and_("the story test of Open Any Board writes it as an And after the board opens"):
            expect(self.project.steps[-2:]).to(equal(['then("the board opens")', 'and_("the board shows its tickets")']))
        with and_("the knowledge graph holds it at show-boards/open-boards/open-any-board/open-a-board/step-3/step-1, chained onto the board opens, as step.new_continuation places it"):
            shown = self.project.call_from_chat("step.show", file=SCENARIOS_FILE, read_path=f"{_OPEN_A_BOARD}/step-3/step-1")
            expect((shown["keyword"], shown["text"])).to(equal(("And", "the board shows its tickets")))
    with scenario("A parameter a batch adds to an operation it made is answered at the path the graph holds it at"):
        with given("the class Ledger of the module shop stands at shop/ledger, declared in shop/ledger.py with its card in the model of shop"):
            self.project = BoardsProject({**BOARD_FILES, **_SHOP}, toolsets=("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",))
        with when("the Agent adds the operation close to Ledger, the parameter at to close, then edits Ledger's description in shop/ledger.py, in one graph.batch through ooad-class.new_member, ooad-class.new_parameter and ooad-class.edit_description"):
            self.batch = self.project.call_from_chat("graph.batch", edits=[
                {"tool": "ooad-class.new_member", "arguments": {"file": _SHOP_CARD, "read_path": "shop/ledger", "declaration": "close(reason: str): str"}},
                {"tool": "ooad-class.new_parameter", "arguments": {"file": _SHOP_CARD, "read_path": "shop/ledger", "member": "shop/ledger/close", "declaration": "at: int = 0"}},
                {"tool": "ooad-class.edit_description", "arguments": {"file": _LEDGER_CODE, "read_path": "shop/ledger", "description": "Keeps each entry."}},
            ])
        with then("the batch answers the parameter at by the id the graph holds it at once the batch is done and at shop/ledger/close/at, its operation's path then its name, though the last edit read shop/ledger.py again"):
            answered = [each["entry"]["node"] for each in self.batch["edits"][1]["made"]]
            in_graph = ToolCall({}, self.project.root).session.graph.practices.named("clean_engineering").reading.in_graph
            held = [in_graph.node(node["node_id"]) for node in answered]
            expect([(node["name"], node["path"], held[0].path if held[0] is not None else "no node of that id") for node in answered]).to(equal([("at", "shop/ledger/close/at", "shop/ledger/close/at")]))
    with scenario("A node an edit added that the graph holds at no path is told with its path and file, never answered with an empty id"):
        with given("the first step of the scenario Open a board stands at show-boards/open-boards/open-any-board/open-a-board/step-1"):
            self.project = BoardsProject()
        with when("the Agent chains an And line onto that step through step.new_continuation, and the graph holds no node at the path the line is given under the step"):
            unheld, reads = f"{_OPEN_A_BOARD}/step-1/step-1", PracticeNodes.nodes_at_path
            with patch.object(PracticeNodes, "nodes_at_path", lambda nodes, path: [] if path == unheld else reads(nodes, path)):
                self.sent = self.project.sent_to_chat("step.new_continuation", file=SCENARIOS_FILE, read_path=f"{_OPEN_A_BOARD}/step-1", keyword="And", text="the board is new")
        with then("the Agent's answer, which is no failure, tells that the line was kept at its change-log position, and that the graph holds no node at show-boards/open-boards/open-any-board/open-a-board/step-1/step-1 in the scenarios file of Open Boards"):
            told = self.sent.get("told", {}).get("not_held", [""])[0]
            said = (told.startswith(f"Change {self.sent.get('position')} is kept."), f"holds no node at {_OPEN_A_BOARD}/step-1/step-1 in {SCENARIOS_FILE}" in told, "*And* the board is new" in self.project.text_of(SCENARIOS_FILE))
            expect(said).to(equal((True, True, True)))
    with scenario("A batch whose last kept edit added a node the graph holds at no path answers every edit it made"):
        with given("the first step of the scenario Open a board stands at show-boards/open-boards/open-any-board/open-a-board/step-1"):
            self.project = BoardsProject()
        with when("the Agent, in one graph.batch, renames that step through step.rename, chains an And line onto it through step.new_continuation, which the graph holds at no path under the step, then renames a step no scenario holds"):
            unheld, reads = f"{_OPEN_A_BOARD}/step-1/step-1", PracticeNodes.nodes_at_path
            with patch.object(PracticeNodes, "nodes_at_path", lambda nodes, path: [] if path == unheld else reads(nodes, path)):
                self.sent = self.project.sent_to_chat("graph.batch", edits=[
                    {"tool": "step.rename", "arguments": {"file": SCENARIOS_FILE, "read_path": f"{_OPEN_A_BOARD}/step-1", "name": "a person has a board to open"}},
                    {"tool": "step.new_continuation", "arguments": {"file": SCENARIOS_FILE, "read_path": f"{_OPEN_A_BOARD}/step-1", "keyword": "And", "text": "the board is new"}},
                    {"tool": "step.rename", "arguments": {"file": SCENARIOS_FILE, "read_path": f"{_OPEN_A_BOARD}/step-9", "name": "nothing"}},
                ])
        with then("the batch answers the rename and the And line by the change-log positions they were kept at, and the third edit by its failure"):
            edits = self.sent["edits"]
            expect([(edit["tool"], edit["position"] > 0, bool(edit["failure"])) for edit in edits]).to(equal([("step.rename", True, False), ("step.new_continuation", True, False), ("step.rename", True, True)]))
        with and_("its answer tells that the graph holds no node at show-boards/open-boards/open-any-board/open-a-board/step-1/step-1 in the scenarios file of Open Boards"):
            told = self.sent["answer"]["told"]["not_held"][0]
            expect((told.startswith(f"Change {self.sent['edits'][1]['position']} is kept."), f"holds no node at {_OPEN_A_BOARD}/step-1/step-1 in {SCENARIOS_FILE}" in told)).to(equal((True, True)))
    with scenario("A scenario moved to another story whose story test already holds it there waits for nothing"):
        with given("the Agent moved the scenario Open a board of the story Open Any Board under the story Close Any Board through scenario.move_under, and the shared story test of Open Boards waits for that move"):
            moved = ("scenario.move_under", {"file": SCENARIOS_FILE, "read_path": OPEN_A_BOARD, "parent": {"file": MAP_FILE, "read_path": "show-boards/open-boards/close-any-board"}})
            self.project = BoardsProject(TWO_STORIES).started_again_after([moved])
        with and_("someone moved it there by hand, so the shared story test names Close Any Board in the call that declares Open a board"):
            self.by_hand = self.project.shared.replace('scenario("Open Any Board", "Open a board")', 'scenario("Close Any Board", "Open a board")')
            (self.project.root / SHARED_FILE).write_text(self.by_hand, encoding="utf-8")
        with when("the Agent synchs the formats through graph.synch"):
            self.waiting = self.project.synch()
        with then("the shared story test waits for nothing, as the hand left it, and no format is told it could not write the move"):
            expect((self.waiting, self.project.shared == self.by_hand)).to(equal(([], True)))
    with scenario("A scenario moved to another story of its sub-epic moves in its shared and browser story tests"):
        with given("the shared story test of Open Boards declares Open a board under Open Any Board and Close a board under Close Any Board, and its browser story test describes each scenario inside its story's describe"):
            browser = f"{_BROWSER_HEAD}{_described('Open Any Board', _OPEN)}\n{_described('Close Any Board', _CLOSE)}"
            self.project = BoardsProject({**TWO_STORIES, _BROWSER_TEST: browser})
            self.project.call_from_chat("story-map.activate_format", file=SCENARIOS_FILE, format="typescript")
        with when("the Agent moves Open a board under Close Any Board through scenario.move_under"):
            self.project.call_from_chat("scenario.move_under", file=SCENARIOS_FILE, read_path=OPEN_A_BOARD, parent={"file": MAP_FILE, "read_path": _CLOSE_ANY_BOARD})
        with then("the shared story test names Close Any Board in the call that declares Open a board, its block after Close a board's"):
            head, opened = BOARD_FILES[SHARED_FILE].split("@shared_stories", 1)
            closed = TWO_STORIES[SHARED_FILE].removeprefix(BOARD_FILES[SHARED_FILE]).strip("\n")
            moved = f"@shared_stories{opened}".replace('"Open Any Board"', '"Close Any Board"')
            expect(self.project.shared).to(equal(f"{head}{closed}\n\n\n{moved}"))
        with and_("the browser story test holds Open a board's describe inside Close Any Board's, after Close a board's"):
            expect(self.project.text_of(_BROWSER_TEST)).to(equal(f"{_BROWSER_HEAD}test.describe('Open Any Board', () => {{\n}})\n\n{_described('Close Any Board', _CLOSE, _OPEN)}"))
        with and_("no format waits for the move"):
            expect((self.project.synch(), self.project.failure_of("python"), self.project.failure_of("typescript"))).to(equal(([], "", "")))
    with scenario("A scenario moved to a story named with an apostrophe goes into the describe of that story in the browser story test"):
        with given("the shared story test of Open Boards declares Open a board under Open Any Board and Close a board under Close Someone's Board, and its browser story test describes Close Someone's Board with the apostrophe escaped"):
            someones = {file: text.replace("Close Any Board", "Close Someone's Board") for file, text in TWO_STORIES.items()}
            browser = f"{_BROWSER_HEAD}{_described('Open Any Board', _OPEN)}\n{_described(_SOMEONES_DESCRIBED, _CLOSE)}"
            self.project = BoardsProject({**someones, _BROWSER_TEST: browser})
            self.project.call_from_chat("story-map.activate_format", file=SCENARIOS_FILE, format="typescript")
        with when("the Agent moves Open a board under Close Someone's Board through scenario.move_under"):
            self.project.call_from_chat("scenario.move_under", file=SCENARIOS_FILE, read_path=OPEN_A_BOARD, parent={"file": MAP_FILE, "read_path": "show-boards/open-boards/close-someone-s-board"})
        with then("the browser story test holds one describe of Close Someone's Board, with Open a board's describe inside it after Close a board's"):
            expect(self.project.text_of(_BROWSER_TEST)).to(equal(f"{_BROWSER_HEAD}test.describe('Open Any Board', () => {{\n}})\n\n{_described(_SOMEONES_DESCRIBED, _CLOSE, _OPEN)}"))
        with and_("no format waits for the move"):
            expect((self.project.synch(), self.project.failure_of("python"), self.project.failure_of("typescript"))).to(equal(([], "", "")))
    with scenario("A scenario moved before one its browser story test does not write goes before the next one it writes"):
        with given("the story Close Any Board holds the scenarios Close a board, Shut a board and Lock a board, and the browser story test of Open Boards describes Close a board and Lock a board inside Close Any Board's describe, but not Shut a board"):
            three = {**TWO_STORIES, SCENARIOS_FILE: f"{TWO_STORIES[SCENARIOS_FILE]}\n#### Scenario: Shut a board\n\n*When* the Person shuts the board\n\n#### Scenario: Lock a board\n\n*When* the Person locks the board\n"}
            browser = f"{_BROWSER_HEAD}{_described('Open Any Board', _OPEN)}\n{_described('Close Any Board', _CLOSE, _LOCK)}"
            self.project = BoardsProject({**three, _BROWSER_TEST: browser})
            self.project.call_from_chat("story-map.activate_format", file=SCENARIOS_FILE, format="typescript")
        with when("the Agent moves Open a board just before Shut a board through scenario.move_before"):
            self.project.call_from_chat("scenario.move_before", file=SCENARIOS_FILE, read_path=OPEN_A_BOARD, other={"file": SCENARIOS_FILE, "read_path": f"{_CLOSE_ANY_BOARD}/shut-a-board"})
        with then("the browser story test holds Open a board's describe inside Close Any Board's, after Close a board's and before Lock a board's"):
            expect(self.project.text_of(_BROWSER_TEST)).to(equal(f"{_BROWSER_HEAD}test.describe('Open Any Board', () => {{\n}})\n\n{_described('Close Any Board', _CLOSE, _OPEN, _LOCK)}"))
    with scenario("A constructor added on the card of a class whose code reads its fields through read-only properties sets the field behind each property"):
        with given("the model card of the module shop holds the class Ledger, whose code in shop/ledger.py reads owner and note through read-only properties, each answering its private field"):
            self.shop = EditedProject(_READ_ONLY_SHOP)
        with when("the Agent adds the constructor Ledger(owner: str, note: str = \"\") on Ledger's card through ooad-class.new_member"):
            self.shop.call("ooad-class.new_member", file=_SHOP_CARD, read_path="shop/ledger", declaration='Ledger(owner: str, note: str = "")')
        with then("shop/ledger.py declares the constructor with note's default as the card writes it, setting the private fields _owner and _note"):
            expect(self.shop.texts[_LEDGER_CODE]).to(contain('    def __init__(self, owner: str, note: str = "") -> None:\n        self._owner = owner\n        self._note = note\n'))
        with and_("a Ledger made from that code with the owner Pat alone answers Pat as its owner and an empty note"):
            made: dict = {}
            exec(self.shop.texts[_LEDGER_CODE], made)
            ledger = made["Ledger"]("Pat")
            expect((ledger.owner, ledger.note)).to(equal(("Pat", "")))
    with scenario("A constructor added on the card of a class whose read-only property answers a field of another name sets that field"):
        with given("the model card of the module shop holds the class Ledger, whose code in shop/ledger.py reads owner through a read-only property answering the private field _held_by"):
            self.shop = EditedProject(_HELD_BY_SHOP)
        with when("the Agent adds the constructor Ledger(owner: str) on Ledger's card through ooad-class.new_member"):
            self.shop.call("ooad-class.new_member", file=_SHOP_CARD, read_path="shop/ledger", declaration="Ledger(owner: str)")
        with then("the constructor in shop/ledger.py sets the private field _held_by to owner"):
            expect(self.shop.texts[_LEDGER_CODE]).to(contain("    def __init__(self, owner: str) -> None:\n        self._held_by = owner\n"))
        with and_("a Ledger made from that code with the owner Pat answers Pat as its owner"):
            made: dict = {}
            exec(self.shop.texts[_LEDGER_CODE], made)
            expect(made["Ledger"]("Pat").owner).to(equal("Pat"))
    with scenario("A constructor added on the card of a class whose read-only property answers no one field is refused, naming the property"):
        with given("the model card of the module shop holds the class Ledger, whose code in shop/ledger.py reads label through a read-only property that joins the private fields _owner and _note"):
            self.shop = EditedProject(_JOINED_LABEL_SHOP)
        with when("the Agent adds the constructor Ledger(label: str) on Ledger's card through ooad-class.new_member"):
            self.refusal = self.shop.refusal("ooad-class.new_member", file=_SHOP_CARD, read_path="shop/ledger", declaration="Ledger(label: str)")
        with then("the Agent receives a refusal naming Ledger's read-only property label, which answers no one field the constructor could set"):
            expect(self.refusal).to(contain("FieldBehindPropertyUnknown", "Ledger", "label"))
        with and_("shop/ledger.py holds the same lines it held before"):
            expect(self.shop.texts[_LEDGER_CODE]).to(equal(_JOINED_LABEL_SHOP[_LEDGER_CODE]))
    with scenario("A constructor added on the card of a class sets the field behind a read-only property the class it extends declares"):
        with given("the model card of the module shop holds the classes Record and Ledger, and Ledger's code in shop/ledger.py extends Record, whose owner is a read-only property answering the private field _owner"):
            self.shop = EditedProject(_INHERITED_OWNER_SHOP)
        with when("the Agent adds the constructor Ledger(owner: str) on Ledger's card through ooad-class.new_member"):
            self.shop.call("ooad-class.new_member", file=_SHOP_CARD, read_path="shop/ledger", declaration="Ledger(owner: str)")
        with then("Ledger's constructor in shop/ledger.py sets the private field _owner to owner"):
            expect(self.shop.texts[_LEDGER_CODE]).to(contain("class Ledger(Record):\n    def __init__(self, owner: str) -> None:\n        self._owner = owner\n"))
        with and_("a Ledger made from that code with the owner Pat answers Pat as its owner"):
            made = {}
            exec(self.shop.texts[_LEDGER_CODE], made)
            expect(made["Ledger"]("Pat").owner).to(equal("Pat"))
    with scenario("A constructor added on the card of a TypeScript class writes each parameter's default"):
        with given("the model card of the module shop holds the class Ledger, whose code in shop/ledger.ts declares the fields owner and note"):
            self.shop = EditedProject(_brace_shop("shop/ledger.ts", "owner: string;\n  note: string;"), formats=("markdown", "typescript"))
        with when("the Agent adds the constructor Ledger(owner: string, note: string = \"\") on Ledger's card through ooad-class.new_member"):
            self.shop.call("ooad-class.new_member", file=_SHOP_CARD, read_path="shop/ledger", declaration='Ledger(owner: string, note: string = "")')
        with then("shop/ledger.ts declares the constructor with note's default as the card writes it"):
            expect(self.shop.texts["shop/ledger.ts"]).to(contain('  constructor(owner: string, note: string = "") {\n'))
    with scenario("A constructor added on the card of a JavaScript class writes each parameter's default"):
        with given("the model card of the module shop holds the class Ledger, whose code in shop/ledger.js declares the fields owner and note"):
            self.shop = EditedProject(_brace_shop("shop/ledger.js", "owner;\n  note;"), formats=("markdown", "javascript"))
        with when("the Agent adds the constructor Ledger(owner, note = \"\") on Ledger's card through ooad-class.new_member"):
            self.shop.call("ooad-class.new_member", file=_SHOP_CARD, read_path="shop/ledger", declaration='Ledger(owner, note = "")')
        with then("shop/ledger.js declares the constructor with note's default as the card writes it"):
            expect(self.shop.texts["shop/ledger.js"]).to(contain('  constructor(owner, note = "") {\n'))
    with scenario("A sub-epic is added under the epic chosen when another epic holds an empty sub-epic of its name"):
        with given("the story map holds the epic Sell Books with the sub-epic Fill Cart, and the epic Ship Books below it"):
            self.project = BoardsProject({MAP_FILE: f"{CHECKOUT}# (E) Ship Books\n"}, shown_first=MAP_FILE)
        with and_("the Agent added the sub-epic Pack Books under Sell Books through epic.new_epic, holding no story yet"):
            self.project.call_from_chat("epic.new_epic", file=MAP_FILE, read_path="sell-books", name="Pack Books")
        with when("the Agent adds the sub-epic Pack Books under Ship Books through epic.new_epic"):
            self.project.call_from_chat("epic.new_epic", file=MAP_FILE, read_path="ship-books", name="Pack Books")
        with then("the story map holds a sub-epic Pack Books under Ship Books and one under Sell Books, each at its own path"):
            held = {epic["name"]: [(sub["name"], sub["read_path"]) for sub in epic["epics"]] for epic in shown(self.project)["epics"]}
            expect(held).to(equal({"Sell Books": [("Fill Cart", FILL_CART), ("Pack Books", "sell-books/pack-books")], "Ship Books": [("Pack Books", "ship-books/pack-books")]}))
        with and_("`.context/story-map.md` holds the new Pack Books heading under Ship Books's heading, its other lines as they were"):
            expect(self.project.text_of(MAP_FILE)).to(equal(f"{CHECKOUT}\n## (E) Pack Books\n# (E) Ship Books\n## (E) Pack Books\n"))
