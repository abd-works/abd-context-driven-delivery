"""Each fact of a story map's nodes edited through its node tool, once, on one Bookshop that holds every fact: one table
of cases, each naming the tool's call and what each file that holds the node says after it. A new fact is one more case
in ``CASES``."""

import json
import time
from pathlib import Path
from typing import NamedTuple

from expects import be_empty, equal, expect
from mamba import after, before, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.graph import Graph  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

_NODES = "cdd_guidance.practices.stories.model.story_map"
TOOLSETS = (
    *(f"{_NODES}:{kind}" for kind in ("StoryMap", "Epic", "Story", "Scenario", "Step", "Background", "Example", "Increment")),
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "space.session.sessions:Sessions",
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
CART = "../../../.context/domain-model.md#cart-aggregate-root-entity"
BOOK = "../../../.context/domain-model.md#book-aggregate-root-entity"

# The time one node edit may take, end to end, as the scenarios of Keep Node Edit In Change Log set it.
EDIT_TARGET_SECONDS = 5
# What opens a text a file says no more once its case is made.
GONE = "~"
CART_CLASS = "ordering/cart/cart"
BOOK_CLASS = "ordering/book/book"
FIRST = "increments/walking-skeleton"
SECOND = "increments/quantities"

# What the cases edit, as the knowledge graph holds it.
FACTS = ("estimate", "notes", "front_matter", "term_targets", "actors", "story_type", "note", "is_outline", "keyword", "written_text", "actor", "linked_terms", "row", "headed_in")
RELATIONS = ("background", "given", "steps", "ands", "examples", "names", "stories", "retires")


class Case(NamedTuple):
    """One edit of one fact: what it changes, the call, and the text each file says after it; text that opens with
    ``~`` is text the file says no more."""

    fact: str
    tool: str
    file: str
    path: str
    arguments: dict
    says: dict


def _said(text: str) -> dict:
    """text in each format a scenario, a step and a background are written in."""
    return {SCENARIOS: text, PYTHON: text, TYPESCRIPT: text, JAVASCRIPT: text}


def _in_code(python: str, brace: str) -> dict:
    """What a story test says, as a Python one writes it and as a TypeScript and a JavaScript one write it."""
    return {PYTHON: python, TYPESCRIPT: brace, JAVASCRIPT: brace}


CASES = (
    Case("an epic's estimate", "epic.edit_field", MAP, EPIC, {"field": "estimate", "text": "approx 4 more stories"}, {MAP: "\n* approx 4 more stories\n"}),
    Case("a story's notes", "story.edit_field", MAP, OTHER_STORY, {"field": "notes", "text": "Never below one."}, {SCENARIOS: "## Story: Change Quantity\n\nNever below one.\n\n### Behaviors"}),
    Case("a story's domain terms", "story.edit_field", MAP, STORY, {"field": "domain_terms", "text": '["Cart", "Book - what is sold"]'}, {
        SCENARIOS: f"- ++[Cart]({CART})++ - the Books a Customer means to buy\n- Book - what is sold\n", **_in_code("# | - Book - what is sold", " * | - Book - what is sold"),
    }),
    Case("a story's domain term changed", "story.edit_field", MAP, STORY, {"field": "domain_terms", "text": '["Cart", "Book - what a Customer buys"]'}, {
        SCENARIOS: f"- ++[Cart]({CART})++ - the Books a Customer means to buy\n- Book - what a Customer buys\n", **_in_code("# | - Book - what a Customer buys", " * | - Book - what a Customer buys"),
    }),
    Case("a story's domain term taken out", "story.edit_field", MAP, STORY, {"field": "domain_terms", "text": '["Book - what a Customer buys"]'}, {
        SCENARIOS: "### Domain terms\n\n- Book - what a Customer buys\n", **_in_code("~[Cart]", "~[Cart]"),
    }),
    Case("a story's last domain term taken out", "story.edit_field", MAP, STORY, {"field": "domain_terms", "text": "[]"}, {**_said("~Domain terms"), SCENARIOS: "~### Domain terms"}),
    Case("a story's domain term added where it has none", "story.edit_field", MAP, STORY, {"field": "domain_terms", "text": '["Cart - the Books a Customer means to buy"]'}, {
        SCENARIOS: "A Customer may buy several.\n\n### Domain terms\n\n- Cart - the Books a Customer means to buy\n", **_in_code("# | - Cart - the Books a Customer means to buy", " * | - Cart - the Books a Customer means to buy"),
    }),
    Case("a story's evidence", "story.edit_field", MAP, STORY, {"field": "evidence", "text": '["Shop interview, page 3"]'}, _said("- Shop interview, page 3")),
    Case("a story's evidence changed", "story.edit_field", MAP, STORY, {"field": "evidence", "text": '["Shop interview, page 4"]'}, {**_said("- Shop interview, page 4"), **_in_code("~page 3", "~page 3")}),
    Case("a story's evidence taken out", "story.edit_field", MAP, STORY, {"field": "evidence", "text": "[]"}, {**_said("~Evidence"), SCENARIOS: "~### Evidence"}),
    Case("a story's notes changed", "story.edit_field", MAP, STORY, {"field": "notes", "text": "A Customer may buy many."}, {
        SCENARIOS: "## Story: Add Book To Cart\n\nA Customer may buy many.\n\n### Domain terms\n\n- Cart", **_in_code("# | A Customer may buy many.", " * | A Customer may buy many."),
    }),
    Case("a story's notes taken out", "story.edit_field", MAP, STORY, {"field": "notes", "text": ""}, {
        **_said("~A Customer may buy"), SCENARIOS: "## Story: Add Book To Cart\n\n### Domain terms\n\n- Cart", **_in_code("# | - Cart - the Books", " * | - Cart - the Books"),
    }),
    Case("a story's front matter", "story.edit_field", MAP, STORY, {"field": "front_matter", "text": "artifact: [story-scenarios, shop]"}, {
        SCENARIOS: "---\nartifact: [story-scenarios, shop]\n---\n\n# Sub-epic", **_in_code("# ^ artifact: [story-scenarios, shop]", " * ^ artifact: [story-scenarios, shop]"),
    }),
    Case("a story's front matter taken out", "story.edit_field", MAP, STORY, {"field": "front_matter", "text": ""}, {**_said("~artifact:"), SCENARIOS: "~---\nartifact"}),
    Case("a story's front matter added where it has none", "story.edit_field", MAP, STORY, {"field": "front_matter", "text": "artifact: [story-scenarios]"}, {
        SCENARIOS: "---\nartifact: [story-scenarios]\n---\n\n# Sub-epic", **_in_code("# ^ artifact: [story-scenarios]", " * ^ artifact: [story-scenarios]"),
    }),
    Case("a story's several actors", "story.change_actor", MAP, STORY, {"actor": "Customer, Clerk"}, {
        MAP: "### (S) Customer, Clerk --> Add Book To Cart", **_in_code("# Actor: Customer, Clerk", " * Actor: Customer, Clerk"), DRAWIO: "Customer, Clerk", WHITEBOARD: "Customer, Clerk",
    }),
    Case("one of a story's actors taken out", "story.change_actor", MAP, STORY, {"actor": "Clerk"}, {
        MAP: "### (S) Clerk --> Add Book To Cart", **_in_code("# Actor: Clerk\n", " * Actor: Clerk\n"), DRAWIO: 'value="Clerk"', WHITEBOARD: "*Clerk*",
    }),
    Case("every actor of a story taken out", "story.change_actor", MAP, STORY, {"actor": ""}, {MAP: "### (S) --> Add Book To Cart", **_in_code("~Actor:", "~Actor:"), DRAWIO: "~Clerk", WHITEBOARD: "~Clerk"}),
    Case("actors added to a story that has none", "story.change_actor", MAP, STORY, {"actor": "Customer, Clerk"}, {
        MAP: "### (S) Customer, Clerk --> Add Book To Cart", **_in_code("# Actor: Customer, Clerk", " * Actor: Customer, Clerk"), DRAWIO: "Customer, Clerk", WHITEBOARD: "Customer, Clerk",
    }),
    Case("a story's kind", "story.change_kind", MAP, STORY, {"kind": "system"}, {MAP: "### (S:system)", **_in_code("# Kind: system", " * Kind: system")}),
    Case("a background a story's scenarios share", "story.new_background", MAP, STORY, {"name": "background", "givens": ["Given a stocked Shop", "And an open till"]}, {
        **_said("a stocked Shop"), SCENARIOS: "### Background\n\n*Given* a stocked Shop  \n  *And* an open till\n\n### Behaviors",
    }),
    Case("a given of that background", "step.rename", SCENARIOS, f"{STORY}/background/step-1", {"name": "a Shop full of Books"}, _said("a Shop full of Books")),
    Case("the actor of a background's given", "step.change_actor", SCENARIOS, f"{STORY}/background/step-1", {"actor": "Shop"}, _said("a **Shop** full of Books")),
    Case("a background one scenario starts from", "scenario.new_background", SCENARIOS, ONE_BOOK, {"name": "background", "givens": ["Given a quiet morning"]}, {
        **_said("a quiet morning"), SCENARIOS: "#### Scenario: Add one book\n\n##### Background\n\n*Given* a quiet morning\n\n*Given*",
    }),
    Case("a given of a scenario's own background", "step.rename", SCENARIOS, f"{ONE_BOOK}/background/step-1", {"name": "a busy morning"}, _said("a busy morning")),
    Case("a scenario's own background taken out", "background.remove", SCENARIOS, f"{ONE_BOOK}/background", {}, _said("~a busy morning")),
    Case("a story's background taken out", "background.remove", SCENARIOS, f"{STORY}/background", {}, _said("~full of Books")),
    Case("a scenario's note", "scenario.edit_field", SCENARIOS, ONE_BOOK, {"field": "note", "text": "Built 2026-12-14."}, {SCENARIOS: "total is 5\n\n> Built 2026-12-14.\n\n#### Scenario Outline"}),
    Case("a scenario's note taken out", "scenario.edit_field", SCENARIOS, ONE_BOOK, {"field": "note", "text": ""}, {SCENARIOS: "total is 5\n\n#### Scenario Outline"}),
    Case("the actor of a step of an outline", "step.change_actor", SCENARIOS, f"{COPIES}/step-2", {"actor": "Customer"}, _said("the **Customer** adds <copies> copies of Tiny Tales")),
    Case("an outline's last example taken out", "example.remove", SCENARIOS, f"{COPIES}/two-copies", {}, {**_said("~two copies"), SCENARIOS: "~| two copies"}),
    Case("a scenario back from an outline", "scenario.make_plain", SCENARIOS, COPIES, {}, {SCENARIOS: "#### Scenario: Add some copies"}),
    Case("a step's actor", "step.change_actor", SCENARIOS, f"{ONE_BOOK}/step-1", {"actor": "Clerk"}, _said("the **Clerk** has an empty Cart")),
    Case("an actor a step did not mark", "step.change_actor", SCENARIOS, f"{ONE_BOOK}/step-2", {"actor": "Customer"}, _said("the **Customer** adds Tiny Tales")),
    Case("a step's actor taken out", "step.change_actor", SCENARIOS, f"{ONE_BOOK}/step-1", {"actor": ""}, _said("the Clerk has an empty Cart")),
    Case("a step that goes on from another", "step.new_continuation", SCENARIOS, f"{ONE_BOOK}/step-3", {"keyword": "And", "text": "the Clerk packs it"}, _said("the Clerk packs it")),
    Case("the actor of a step that goes on from another", "step.change_actor", SCENARIOS, f"{ONE_BOOK}/step-3/step-1", {"actor": "Clerk"}, _said("the **Clerk** packs it")),
    Case("a step of a kind its scenario had none of", "scenario.new_step", SCENARIOS, OPENED, {"step_type": "then", "text": "the Cart is empty"}, {
        **_said("the Cart is empty"), **_in_code('with then("the Cart is empty"):', 'scenario("Open the Cart", ({ when, then }) => {'),
    }),
    Case("a step's domain term", "step.link", SCENARIOS, f"{ONE_BOOK}/step-1", {"relation": "names", "target": CART_CLASS}, {SCENARIOS: f"an empty ++[Cart]({CART})++"}),
    Case("a step's domain term led elsewhere", "step.relink", SCENARIOS, f"{ONE_BOOK}/step-1", {"relation": "names", "old": CART_CLASS, "new": BOOK_CLASS}, {SCENARIOS: f"an empty ++[Cart]({BOOK})++"}),
    Case("a step's domain term taken out", "step.unlink", SCENARIOS, f"{ONE_BOOK}/step-1", {"relation": "names", "target": BOOK_CLASS}, {SCENARIOS: "has an empty Cart  \n"}),
    Case("a story an increment retires", "increment.link", MAP, SECOND, {"relation": "retires", "target": STORY}, {SLICE: "- *Change Quantity*\n\n**Stories this increment retires:**\n\n- *Add Book To Cart*\n"}),
    Case("another story it retires", "increment.relink", MAP, SECOND, {"relation": "retires", "old": STORY, "new": PAYING}, {SLICE: "retires:**\n\n- *Pay For Cart*\n"}),
    Case("a story it retires no more", "increment.unlink", MAP, SECOND, {"relation": "retires", "target": PAYING}, {SLICE: "~**Stories this increment retires:**"}),
    Case("the order of an increment's stories", "increment.move_story", MAP, FIRST, {"story": {"file": MAP, "read_path": PAYING}, "before": STORY}, {SLICE: "- *Pay For Cart*\n- *Add Book To Cart*\n"}),
    Case("a story an increment delivers in place of another", "increment.change_story", MAP, SECOND, {"story": {"file": MAP, "read_path": OTHER_STORY}, "other": {"file": MAP, "read_path": BARE_STORY}}, {SLICE: "- *Empty Cart*\n"}),
)


class Shop:
    """The Bookshop, every format of its story map, scenarios and story tests chosen, on a server of its own."""

    def __init__(self, files: dict = FILES) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        for file, text in {SESSION: json.dumps({"name": "shop"}), **files}.items():
            target = self.root / file
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        # How long each case's call took, in seconds, by its fact.
        self.took: dict = {}
        self.call("sessions.switch", name="shop", create=True)
        for fidelity, format in (("story_map", "drawio"), ("story_map", "claude_artifact"), ("acceptance_tests", "python"), ("acceptance_tests", "typescript"), ("acceptance_tests", "javascript")):
            self.call("fidelity-session-output.choose_format", session=SESSION, practice="stories", fidelity=fidelity, format=format, is_chosen=True)

    def call(self, tool: str, **arguments):
        return json.loads(json.dumps(self._server.invoke(tool, arguments), default=data_of))

    def text(self, file: str) -> str:
        path = self.root / file
        return path.read_text(encoding="utf-8") if path.is_file() else ""

    @property
    def graph(self) -> Graph:
        from harness.agent_tools.tool_call import ToolCall

        return ToolCall({}, self.root).session.graph

    def said_by_the_graph(self) -> list[str]:
        """Every Stories node the graph holds, by its path and line, with each fact the cases edit and the nodes each
        relation they write leads it to, once it has read every file of the shop: a session's graph opens by names, and
        reads a story's files when the story is opened (card baf9af6cecfc)."""
        self.call("story-map.show", file=MAP)
        self.graph.reads.open_files([self.root / file for file in FILES])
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
        return cls({file: shop.text(file) for file in FILES})

    def missed(self, case: Case) -> list[str]:
        """What case's call did not write: the failure that stopped it, or each file that does not say what it should."""
        started = time.perf_counter()
        try:
            self.call(case.tool, file=case.file, read_path=case.path, **case.arguments)
        except Exception as failure:  # noqa: BLE001 - the case's example shows it
            return [f"{type(failure).__name__}: {failure}"]
        finally:
            self.took[case.fact] = time.perf_counter() - started
        wrong = [f"{format} failed: {failed}" for format in ("drawio", "claude_artifact", "python", "typescript", "javascript") if (failed := self.graph.changes.failure_of(format))]
        for file, text in case.says.items():
            held, gone = self.text(file), text.startswith(GONE)
            if (text.removeprefix(GONE) in held) is gone:
                wrong.append(f"{file} {'still says' if gone else 'does not say'} {text.removeprefix(GONE)!r}")
        return wrong


with description("A story map's facts, each edited through its node tool") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        shop = Shop()
        self.missed = {case.fact: shop.missed(case) for case in CASES}
        self.took = shop.took
        self.story_tests = {file: shop.text(file) for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)}
        self.held, self.read_anew = shop.said_by_the_graph(), Shop.read_again_from(shop).said_by_the_graph()

    with after.all:
        self.made.remove()

    with it("should write an epic's estimate"):
        expect(self.missed["an epic's estimate"]).to(be_empty)

    with it("should write a story's notes"):
        expect(self.missed["a story's notes"]).to(be_empty)

    with it("should write a story's domain terms"):
        expect(self.missed["a story's domain terms"]).to(be_empty)

    with it("should write a story's domain term changed"):
        expect(self.missed["a story's domain term changed"]).to(be_empty)

    with it("should write a story's domain term taken out"):
        expect(self.missed["a story's domain term taken out"]).to(be_empty)

    with it("should write a story's last domain term taken out"):
        expect(self.missed["a story's last domain term taken out"]).to(be_empty)

    with it("should write a story's domain term added where it has none"):
        expect(self.missed["a story's domain term added where it has none"]).to(be_empty)

    with it("should write a story's evidence"):
        expect(self.missed["a story's evidence"]).to(be_empty)

    with it("should write a story's evidence changed"):
        expect(self.missed["a story's evidence changed"]).to(be_empty)

    with it("should write a story's evidence taken out"):
        expect(self.missed["a story's evidence taken out"]).to(be_empty)

    with it("should write a story's notes changed"):
        expect(self.missed["a story's notes changed"]).to(be_empty)

    with it("should write a story's notes taken out"):
        expect(self.missed["a story's notes taken out"]).to(be_empty)

    with it("should write a story's front matter"):
        expect(self.missed["a story's front matter"]).to(be_empty)

    with it("should write a story's front matter taken out"):
        expect(self.missed["a story's front matter taken out"]).to(be_empty)

    with it("should write a story's front matter added where it has none"):
        expect(self.missed["a story's front matter added where it has none"]).to(be_empty)

    with it("should write a story's several actors"):
        expect(self.missed["a story's several actors"]).to(be_empty)

    with it("should write one of a story's actors taken out"):
        expect(self.missed["one of a story's actors taken out"]).to(be_empty)

    with it("should write every actor of a story taken out"):
        expect(self.missed["every actor of a story taken out"]).to(be_empty)

    with it("should write actors added to a story that has none"):
        expect(self.missed["actors added to a story that has none"]).to(be_empty)

    with it("should write a story's kind"):
        expect(self.missed["a story's kind"]).to(be_empty)

    with it("should write a background a story's scenarios share"):
        expect(self.missed["a background a story's scenarios share"]).to(be_empty)

    with it("should write a given of that background"):
        expect(self.missed["a given of that background"]).to(be_empty)

    with it("should write the actor of a background's given"):
        expect(self.missed["the actor of a background's given"]).to(be_empty)

    with it("should write a background one scenario starts from"):
        expect(self.missed["a background one scenario starts from"]).to(be_empty)

    with it("should write a given of a scenario's own background"):
        expect(self.missed["a given of a scenario's own background"]).to(be_empty)

    with it("should write a scenario's own background taken out"):
        expect(self.missed["a scenario's own background taken out"]).to(be_empty)

    with it("should write a story's background taken out"):
        expect(self.missed["a story's background taken out"]).to(be_empty)

    with it("should write a scenario's note"):
        expect(self.missed["a scenario's note"]).to(be_empty)

    with it("should write a scenario's note taken out"):
        expect(self.missed["a scenario's note taken out"]).to(be_empty)

    with it("should write an outline's last example taken out"):
        expect(self.missed["an outline's last example taken out"]).to(be_empty)

    with it("should write a scenario back from an outline"):
        expect(self.missed["a scenario back from an outline"]).to(be_empty)

    with it("should write a step's actor"):
        expect(self.missed["a step's actor"]).to(be_empty)

    with it("should write an actor a step did not mark"):
        expect(self.missed["an actor a step did not mark"]).to(be_empty)

    with it("should write a step's actor taken out"):
        expect(self.missed["a step's actor taken out"]).to(be_empty)

    with it("should write the actor of a step of an outline"):
        expect(self.missed["the actor of a step of an outline"]).to(be_empty)

    with it("should write the actor of a step that goes on from another"):
        expect(self.missed["a step that goes on from another"] + self.missed["the actor of a step that goes on from another"]).to(be_empty)

    with it("should write a step of a kind its scenario had none of"):
        expect(self.missed["a step of a kind its scenario had none of"]).to(be_empty)

    with it("should write a step's domain term"):
        expect(self.missed["a step's domain term"]).to(be_empty)

    with it("should write a step's domain term led elsewhere"):
        expect(self.missed["a step's domain term led elsewhere"]).to(be_empty)

    with it("should write a step's domain term taken out"):
        expect(self.missed["a step's domain term taken out"]).to(be_empty)

    with it("should write a story an increment retires"):
        expect(self.missed["a story an increment retires"]).to(be_empty)

    with it("should write another story it retires"):
        expect(self.missed["another story it retires"]).to(be_empty)

    with it("should write a story it retires no more"):
        expect(self.missed["a story it retires no more"]).to(be_empty)

    with it("should write the order of an increment's stories"):
        expect(self.missed["the order of an increment's stories"]).to(be_empty)

    with it("should write a story an increment delivers in place of another"):
        expect(self.missed["a story an increment delivers in place of another"]).to(be_empty)

    with it("should import in each story test every name the edits call"):
        imported = [next(line for line in self.story_tests[file].splitlines() if "story_test" in line or "story-test" in line) for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]
        expect(imported).to(equal([
            "from story_test import and_, background, given, scenario, story, then, when",
            'import { background, scenario, story } from "../../../story-test";',
            'import { background, scenario, story } from "../../../story-test.js";',
        ]))

    with it("should make each edit of a fact within its 5 s target"):
        expect({fact: round(seconds, 2) for fact, seconds in self.took.items() if seconds > EDIT_TARGET_SECONDS}).to(equal({}))

    with it("should leave the knowledge graph holding what a read of the files anew gives"):
        expect([said for said in self.held if said not in self.read_anew] + [f"missing {said}" for said in self.read_anew if said not in self.held]).to(be_empty)
