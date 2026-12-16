"""The Bookshop the specs of a story map's edits work on: a story map, its thin slice, its scenarios and its story tests
in three languages, each format chosen, on a server of its own, and what the knowledge graph says of them."""

import json
from pathlib import Path
from types import SimpleNamespace

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.graph import Graph  # noqa: E402
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.repo.mock_repo import MockGit  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

_NODES = "cdd_guidance.practices.stories.model.story_map"
TOOLSETS = (
    *(f"{_NODES}:{kind}" for kind in ("StoryMap", "Epic", "Story", "Scenario", "Step", "Background", "Example", "Increment")),
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "space.session.sessions:Sessions",
    "harness.graph.graph:Graph",
)
SESSION = ".sessions/shop/session.json"
MAP = ".context/story-map.md"
SLICE = ".context/thin-slice.md"
MODEL = ".context/domain-model.md"
FOLDER = "story_tests/sell-books/fill-cart"
SCENARIOS = f"{FOLDER}/fill_cart_story.test.md"
PYTHON = f"{FOLDER}/add-book-to-cart/add_book_to_cart_story.test.py"
TYPESCRIPT = f"{FOLDER}/add-book-to-cart/add_book_to_cart_story.test.ts"
JAVASCRIPT = f"{FOLDER}/add-book-to-cart/add_book_to_cart_story.test.js"
DRAWIO = ".context/story-map.drawio"
WHITEBOARD = ".context/story-map.whiteboard"

FILES = {
    MAP: """# Story Map

# (E) Sell Books

A Customer buys a Book.

* approx 2 more stories (gift cards)

## (E) Fill Cart

### (S) Customer --> Add Book To Cart
### (S) Customer --> Change Quantity
### (S) Customer --> Empty Cart

## (E) Check Out

### (S) Customer --> Pay For Cart

## (E) Return Books
""",
    SLICE: """# Thin slicing

## Increments

### Increment 1: Walking Skeleton

**Outcome:** a customer pays.

**Stories in this increment:**

- *Add Book To Cart*
- *Pay For Cart*

### Increment 2: Quantities

**Stories in this increment:**

- *Change Quantity*
""",
    MODEL: """# Domain Model

## Ordering

### Cart

#### Cart <<Aggregate Root>> <<Entity>>

- `+total: Number` - what its lines add up to

#### CartLine <<Value Object>>

- `+quantity: Number` - how many copies

### Book

#### Book <<Aggregate Root>> <<Entity>>

- `+price: Number` - what it costs
""",
    SCENARIOS: """---
artifact: [story-scenarios]
---

# Sub-epic: Fill Cart

## Story: Add Book To Cart

A Customer may buy several.

### Domain terms

- ++[Cart](../../../.context/domain-model.md#cart-aggregate-root-entity)++ - the Books a Customer means to buy

### Examples

#### books

| title | price | gift |
| --- | --- | --- |
| Tiny Tales | 5 | a card |
| Grand Atlas | 20 | a ribbon |

### Behaviors

#### Scenario: Add one book

*Given* the **Customer** has an empty Cart  
*When* the Customer adds Tiny Tales  
*Then* the Cart total is 5

> Requested 2026-12-14, not built yet: the gift.

#### Scenario Outline: Add some copies

*Given* the Customer has an empty Cart  
*When* the Customer adds <copies> copies of Tiny Tales  
*Then* the Cart total is <total>

##### Examples

| example | copies | total |
| --- | --- | --- |
| two copies | 2 | 10 |

#### Scenario: Open the Cart

*When* the Customer opens the Cart

## Story: Change Quantity

### Behaviors

#### Scenario: Change to two copies

*Given* the Customer has Tiny Tales in the Cart  
*When* the Customer changes its quantity to 2  
*Then* the Cart total is 10
""",
    PYTHON: '''from story_test import given, scenario, story, then, when

# Epic: Sell Books
# Sub-epic: Fill Cart

# Story: Add Book To Cart
# Actor: Customer
with story("Add Book To Cart"):
    with scenario("Add one book"):
        with given("the **Customer** has an empty Cart"):
            cart = Cart()
        with when("the Customer adds Tiny Tales"):
            cart.add(tiny_tales())
        with then("the Cart total is 5"):
            assert cart.total == 5
    with scenario("Add some copies"):
        # examples: two copies
        # outline-examples: {"two copies": {"example": "two copies", "copies": "2", "total": "10"}}
        with given("the Customer has an empty Cart"):
            cart = Cart()
        with when("the Customer adds <copies> copies of Tiny Tales"):
            cart.add(tiny_tales(), copies)
        with then("the Cart total is <total>"):
            assert cart.total == total
    with scenario("Open the Cart"):
        with when("the Customer opens the Cart"):
            cart = Cart()
''',
    TYPESCRIPT: '''/**
 * Epic: Sell Books
 * Sub-epic: Fill Cart
 */

import { scenario, story } from "../../../story-test";

/**
 * Story: Add Book To Cart
 * Actor: Customer
 */
story("Add Book To Cart", () => {
  scenario("Add one book", ({ given, when, then }) => {
    given("the **Customer** has an empty Cart", () => {
      cart = new Cart();
    });
    when("the Customer adds Tiny Tales", () => {
      cart.add(tinyTales());
    });
    then("the Cart total is 5", () => {
      expect(cart.total).toBe(5);
    });
  });

  scenario("Add some copies", ({ given, when, then }) => {
    // examples: two copies
    // outline-examples: {"two copies": {"example": "two copies", "copies": "2", "total": "10"}}
    given("the Customer has an empty Cart", () => {
      cart = new Cart();
    });
    when("the Customer adds <copies> copies of Tiny Tales", () => {
      cart.add(tinyTales(), copies);
    });
    then("the Cart total is <total>", () => {
      expect(cart.total).toBe(total);
    });
  });

  scenario("Open the Cart", ({ when }) => {
    when("the Customer opens the Cart", () => {
      cart = new Cart();
    });
  });
});
''',
}
FILES[JAVASCRIPT] = FILES[TYPESCRIPT].replace('"../../../story-test"', '"../../../story-test.js"')
EPIC = "sell-books"
STORY = f"{EPIC}/fill-cart/add-book-to-cart"
OTHER_STORY = f"{EPIC}/fill-cart/change-quantity"
BARE_STORY = f"{EPIC}/fill-cart/empty-cart"
PAYING = f"{EPIC}/check-out/pay-for-cart"
ONE_BOOK = f"{STORY}/add-one-book"
COPIES = f"{STORY}/add-some-copies"
OPENED = f"{STORY}/open-the-cart"
FIRST = "increments/walking-skeleton"
SECOND = "increments/quantities"

# The time one node edit may take, end to end, as the scenarios of Keep Node Edit In Change Log set it.
EDIT_TARGET_SECONDS = 5

# What the cases edit, as the knowledge graph holds it.
FACTS = ("estimate", "notes", "front_matter", "term_targets", "actors", "story_type", "note", "is_outline", "keyword", "written_text", "actor", "linked_terms", "row", "headed_in", "body_text")
RELATIONS = ("background", "given", "steps", "ands", "examples", "names", "stories", "retires", "demonstrates", "demonstratedThrough", "refersTo", "observes", "invokes")


# The formats chosen for the shop's fidelities beside the one each starts with.
CHOSEN = (("story_map", "drawio"), ("story_map", "claude_artifact"), ("acceptance_tests", "python"), ("acceptance_tests", "typescript"), ("acceptance_tests", "javascript"))


class Shop:
    """The Bookshop, every format of its story map, scenarios and story tests chosen, or the ones chosen names, on a
    server of its own. One in_a_worktree works as a ticket with a worktree does: the server and the session's record are in the main clone, and
    every file an edit names in the worktree (``root``)."""

    def __init__(self, files: dict = FILES, in_a_worktree: bool = False, chosen: tuple = CHOSEN) -> None:
        self.project = ThrowawayProject().root
        (self.project / ".git").mkdir()
        self.root = self._worktree() if in_a_worktree else self.project
        session = {"name": "shop", **({"branch": "shop", "worktree": str(self.root)} if in_a_worktree else {})}
        for target, text in {self.project / SESSION: json.dumps(session), **{self.root / file: text for file, text in files.items()}}.items():
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        self._server = ProjectToolsets(project=self.project)
        self._server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        self.call("sessions.switch", name="shop", create=True)
        for fidelity, format in chosen:
            self.choose(fidelity, format)

    def choose(self, fidelity: str, format: str, is_chosen: bool = True) -> None:
        """Choose format for a fidelity of Stories, or leave it out, as a page's toggle does."""
        self.call("fidelity-session-output.choose_format", session=SESSION, practice="stories", fidelity=fidelity, format=format, is_chosen=is_chosen)

    def _worktree(self) -> Path:
        """A worktree beside the main clone with the session's branch checked out, as a git held in memory lists it."""
        folder, held = ThrowawayProject().root, MockGit(self.project)
        held.make_clone()
        held.add_worktree("shop", folder)
        return folder

    def call(self, tool: str, **arguments):
        return json.loads(json.dumps(self._server.invoke(tool, arguments), default=data_of))

    def answer(self, tool: str, **arguments) -> dict:
        """What tool sends a chat that calls it, the writes it leaves for after its answer made before this returns."""
        call = ToolCall(arguments, self.project, ToolRequest(tool=tool, mcp_host=SimpleNamespace(checkout_toolsets=self._server), answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            answer = self._server.answer(tool, call)
            # What the cdd server sends the chat in the answer's place (``McpHost.answer_for_chat``).
            answered = json.loads(json.dumps(answer.for_chat(call) if hasattr(answer, "for_chat") else answer, default=data_of))
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return answered

    def batch(self, *edits: tuple):
        """Make edits, each a node tool, the path of a node of the story map and what the tool takes beside it, in one
        graph.batch, as a chat asks for them; answer what each edit answered, every one made."""
        arguments = {"edits": [{"tool": tool, "arguments": {"file": MAP, "read_path": path, **given}} for tool, path, given in edits]}
        answered = self.answer("graph.batch", **arguments)
        assert not answered["failed"], answered["edits"]
        return answered

    def text(self, file: str) -> str:
        path = self.root / file
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    @property
    def files(self) -> list[str]:
        """Each file the shop holds now of its map, its model and its story tests, as a move leaves them, the drawings left out."""
        held = [path for folder in (".context", "story_tests") for path in (self.root / folder).rglob("*") if path.is_file()]
        return sorted({file for path in held if (file := path.relative_to(self.root).as_posix()).endswith((".md", ".py", ".ts", ".js"))})

    @property
    def graph(self) -> Graph:
        return ToolCall({}, self.project).session.graph

    def said_by_the_graph(self) -> list[str]:
        """Every Stories node the graph holds, by its path and line, with each fact the cases edit and the nodes each
        relation they write leads it to, once it has read every file of the shop: a session's graph opens by names, and
        reads a story's files when the story is opened (card baf9af6cecfc)."""
        self.call("story-map.show", file=MAP)
        self.graph.reads.open_files([self.root / file for file in self.files])
        stories = self.graph.practices.named("stories").reading.in_graph
        said = []
        for node in stories.nodes():
            facts = {key: node.facts[key] for key in FACTS if node.facts.get(key)}
            links = {kind: [edge.child.path for edge in self.graph.edges.from_parent(kind, node)] for kind in RELATIONS}
            said.append(f"{node.type} {node.path} line {node.source.start_line if node.source else 0} {facts} { {kind: led for kind, led in links.items() if led} }")
        return sorted(said)

    @classmethod
    def read_again_from(cls, shop: "Shop") -> "Shop":
        """A shop of the files shop left, read whole by a server of its own."""
        return cls({file: shop.text(file) for file in shop.files})
