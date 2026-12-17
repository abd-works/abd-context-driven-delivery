from __future__ import annotations

import json
from pathlib import Path

from expects import contain, equal, expect

from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.bdd.model.bdd_model import BddModel  # noqa: E402
from cdd_guidance.practices.bdd.model.specs_on_graph import SpecsOnGraph  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import DESK_CARD, FILES as CLASS_FILES, LEDGER  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES as BOARD_FILES, MAP_FILE, SCENARIOS_FILE, BoardsProject  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import COPIES, FILES as BOOKSHOP_FILES, SCENARIOS as BOOKSHOP_SCENARIOS, Shop  # noqa: E402
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap  # noqa: E402
from cdd_guidance.practices.ux.ux import Ux  # noqa: E402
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
        self._before = self._texts()
        self.refused: dict[str, str] = {}
        self._after: dict[str, dict[str, str]] = {}

    def _texts(self) -> dict[str, dict[str, str]]:
        """The text of every file of each project."""
        projects = {"boards": self.boards.root, "bookshop": self.bookshop.root, "classes": self.classes.root, "maps": self.maps.root, "specs": self.specs.root, "moved specs": self.moved_specs.root}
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
        }
        self.refused = {example: refusal_of(edit) for example, edit in edits.items()}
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
}


# The project each row's edit is made on.
_PROJECT_OF = {"scenario renamed": "boards", "sub-epic moved": "boards", "column renamed": "bookshop", "concept renamed": "classes", "class moved": "classes", "UX map renamed": "maps", "spec renamed": "specs", "spec moved": "moved specs"}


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
        # examples: scenario renamed, sub-epic moved, column renamed, concept renamed, class moved, UX map renamed, spec renamed, spec moved
        # outline-examples: {"scenario renamed": {"example": "scenario renamed", "edit": "a rename to Open a board", "tool": "scenario.rename", "node": "the scenario Shut a board", "held": "the scenario Open a board of the same story"}, "sub-epic moved": {"example": "sub-epic moved", "edit": "a move under the epic Show Boards", "tool": "epic.move_under", "node": "the sub-epic Keep Boards > List Boards", "held": "the story Show Boards > List Boards"}, "column renamed": {"example": "column renamed", "edit": "a rename to total", "tool": "scenario.rename_column", "node": "the column copies of an Examples table", "held": "the column total of the same table"}, "concept renamed": {"example": "concept renamed", "edit": "a rename to Holding the Lines", "tool": "ooad-class.rename_concept", "node": "the concept Emptying of the class Tray", "held": "the concept Holding the Lines of the same class"}, "class moved": {"example": "class moved", "edit": "a move to the module desk", "tool": "ooad-class.move_to", "node": "the class shop > Shelf", "held": "the class desk > Shelf another file of desk declares"}, "UX map renamed": {"example": "UX map renamed", "edit": "a rename to Shipping", "tool": "ux-map.rename", "node": "the UX map ordering", "held": "the UX map shipping"}, "spec renamed": {"example": "spec renamed", "edit": "a rename to Cart", "tool": "spec.rename", "node": "the spec shelf spec", "held": "the spec cart"}, "spec moved": {"example": "spec moved", "edit": "a move to the file shop/ui/basket_spec.py", "tool": "spec.move_to", "node": "the spec shelf spec", "held": "the spec basket spec of shop/basket.spec.ts"}}
        with given("<held> stands at the path <edit> would give <node>"):
            self.held = PathsHeld()
        with when("the Agent makes <edit> through <tool>"):
            self.held.made()
        with then("the Agent receives a refusal naming <held>, before any line is written"):
            expect({example: (HELD_AT[example] in said, self.held.is_as_it_was(example)) for example, said in self.held.refused.items()}).to(equal({example: (True, True) for example in HELD_AT}))
