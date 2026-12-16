"""The values of a node a person can change (``graph.editable_facts``), on one small shop opened by names: what each is
now, whether it was read, what it can be, and the node tool that writes another."""

import json
from pathlib import Path
from unittest.mock import patch

from expects import be_empty, be_none, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.story_map import Epic
from harness.graph.editable_facts import EditableFacts
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.installation.data_class import data_of
from space.session.spec_support.spec_folders import SPEC_FOLDERS

MAP = ".context/story-map.md"
SCENARIOS = "story_tests/sell-books/fill-cart/add_book_to_cart_story.test.md"
CARD = "shop/.context/module-context.md"
STORY = "sell-books/fill-cart/add-book-to-cart"
FILES = {
    MAP: "# Story Map\n\n# (E) Sell Books\n\nA shopper buys a book.\n\n* approx 2 more stories\n\n## (E) Fill Cart\n\n### (S:system) Shopper, Clerk --> Add Book To Cart\n### (S) Empty Cart\n",
    ".context/thin-slice.md": "# Thin slice\n\n### Increment 1: First Sale\n\nA shopper pays.\n\n**Stories in this increment:**\n\n- *Add Book To Cart*\n",
    SCENARIOS: (
        "# Sub-epic: Fill Cart\n\n## Story: Add Book To Cart\n\nOne book at a time.\n\n### Domain terms\n\n- Cart - the books to buy\n\n"
        "#### Scenario Outline: Add some books\n\n*Given* a **Shopper**  \n*When* the Shopper adds <copies> books  \n*Then* the cart holds <copies>  \n  *And* the total is shown\n\n"
        "##### Examples\n\n| example | copies |\n| --- | --- |\n| two books | 2 |\n"
    ),
    ".context/domain-model.md": "# Bookshop\n\n## Ordering\n\nTakes orders.\n\n### Cart\n\nKeeps what a shopper buys.\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n- `+total: Number` - what its lines add up to\n",
    CARD: "# Shop\n\nAll in Python.\n\n- **Purpose:** Sells books.\n- **Seam (terms):** `Cart`, `Ledger`\n",
    "shop/cart.py": "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    "till/till.py": "class Till:\n    pass\n",
    ".context/ux/ux.json": json.dumps({"name": "Bookshop", "screens": [{"name": "Cart Page", "regions": [{"name": "Books", "controls": [{"name": "Pay", "control_type": "button"}]}]}]}),
}


class OpenedShop:
    """The shop in a folder of its own, and a graph of every practice opened on it by names."""

    def __init__(self) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self._root = root = Path(self._folder.name).resolve()
        for file, text in FILES.items():
            (root / file).parent.mkdir(parents=True, exist_ok=True)
            (root / file).write_text(text, encoding="utf-8")
        self.graph = Graph(PRACTICE_CATALOGUE.create_all())
        self.graph.reads.open_names(root)

    def open_every_file(self) -> None:
        self.graph.reads.open_files([self._root / file for file in FILES])

    def node(self, practice: str, node_type: str, name: str = ""):
        nodes = self.graph.practices.named(practice).reading.in_graph.nodes(node_type)
        return next(node for node in nodes if name in ("", node.name))

    def facts(self, practice: str, node_type: str, name: str = "") -> dict[str, dict]:
        """Each value the graph answers of the node, by its name, as the page is sent it."""
        answered = data_of(self.graph.editable_facts(self.node(practice, node_type, name).node_id))
        return {fact["name"]: fact for fact in answered}

    def values(self, practice: str, node_type: str, name: str = "") -> dict:
        return {name: fact["value"] for name, fact in self.facts(practice, node_type, name).items()}

    def removed(self) -> None:
        self._folder.cleanup()


with description("the values of a node a person can change") as self:
    with before.all:
        self.shop = OpenedShop()
        unread = EditableFacts(self.shop.node("stories", "Story", "Add Book To Cart"))
        self.before_read = {fact.name: (fact.is_read, fact.value) for fact in unread}
        self.story = self.shop.facts("stories", "Story", "Add Book To Cart")
        self.shop.open_every_file()

    with after.all:
        self.shop.removed()

    with context("of a story"):
        with it("should name each value the story holds"):
            expect(list(self.story)).to(equal(["name", "description_text", "story_type", "actors", "domain_terms", "evidence", "notes", "front_matter"]))

        with it("should say its kind, every kind a story can have, and the tool that changes it"):
            expect(self.story["story_type"]).to(equal({
                "name": "story_type", "label": "Kind", "value": "system", "is_read": True, "value_type": "string", "choices": ["user", "system", "technical"],
                "tool": "story.change_kind", "arguments": {"file": MAP, "read_path": STORY}, "value_argument": "kind", "is_sent_as_json": False,
            }))

        with it("should say its actors as the one text the tool takes"):
            actor = self.story["actors"]
            expect((actor["label"], actor["value"], actor["tool"], actor["value_argument"])).to(equal(("Actor", "Shopper, Clerk", "story.change_actor", "actor")))

        with it("should say the list its scenarios file holds, with the field its tool writes"):
            terms = self.story["domain_terms"]
            expect((terms["value"], terms["value_type"], terms["is_sent_as_json"], terms["arguments"]["field"])).to(equal((["Cart - the books to buy"], "list", True, "domain_terms")))

        with it("should tell an empty value from one nobody read yet"):
            expect((self.story["evidence"]["is_read"], self.story["evidence"]["value"])).to(equal((True, [])))
            expect(self.before_read["front_matter"]).to(equal((False, None)))

        with it("should say what stands on the story map before the scenarios file is read"):
            expect(self.before_read["story_type"]).to(equal((True, "system")))

    with context("of the other kinds of a story map"):
        with it("should say an epic's description and estimate"):
            expect(self.shop.values("stories", "Epic")).to(equal({"name": "Sell Books", "description_text": "A shopper buys a book.", "estimate": "approx 2 more stories"}))

        with it("should offer a step's words, keyword and actor, and no name, since its place names it"):
            expect(self.shop.values("stories", "Given")).to(equal({"keyword": "Given", "text": "a **Shopper**", "actor": "Shopper"}))

        with it("should offer the keywords the step can have where it stands"):
            then = self.shop.node("stories", "Then")
            chained = next(node for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes() if node.path == f"{then.path}/step-1")
            offered = [next(fact.choices for fact in EditableFacts(step) if fact.name == "keyword") for step in (then, chained)]
            expect(offered).to(equal([["Given", "When", "Then"], ["And", "But"]]))

        with it("should offer each cell of an example's row but the one that names it"):
            copies = self.shop.facts("stories", "Example")["copies"]
            expect((list(self.shop.values("stories", "Example")), copies["value"], copies["tool"], copies["arguments"]["field"])).to(equal((["name", "copies"], "2", "example.edit_field", "copies")))

        with it("should name the story map an increment's tools open, not the thin slice it is written in"):
            named = self.shop.facts("stories", "Increment")["description_text"]
            expect((named["value"], named["arguments"])).to(equal(("A shopper pays.", {"file": MAP, "read_path": "increments/first-sale"})))

    with context("of the other practices' kinds"):
        with it("should say what a module's card says, its stereotypes among them, which module.set_stereotypes writes"):
            expect(self.shop.values("clean_engineering", "Module", "shop")).to(equal({
                "name": "shop", "description": "Sells books.", "stereotypes": [], "language": "All in Python.", "seam": "`Cart`, `Ledger`", "seam_terms": ["Cart", "Ledger"], "constraint": "",
            }))

        with it("should offer a package its own tools, though the graph holds it as a module"):
            expect([fact["tool"] for fact in self.shop.facts("clean_engineering", "Package", "till").values()]).to(equal(["package.rename"]))

        with it("should say an aggregate's description and the stereotypes it shares with a module, and nothing of a module card it has none of"):
            expect(self.shop.values("ddd", "Aggregate")).to(equal({"name": "Cart", "description": "Keeps what a shopper buys.", "stereotypes": []}))

        with it("should offer a class of the domain model the tools of a domain class"):
            root = self.shop.facts("ddd", "EntityRoot")
            expect((root["stereotypes"]["value"], root["description"]["tool"])).to(equal((["Aggregate Root", "Entity"], "domain-class.edit_description")))

        with it("should offer a plain control no field of a Story Demo control"):
            expect(list(self.shop.values("ux", "Control"))).to(equal(["name", "control_type", "label", "bound_field", "states"]))

        with it("should offer no link as a field, which its link tools change with their checks"):
            screen = self.shop.values("ux", "Screen")
            expect(("name" in screen, "domain_terms" in screen)).to(equal((True, False)))

    with context("of a kind given another field"):
        with it("should offer the field with no list changed"):
            with patch.object(Epic, "editable_fields", {**Epic.editable_fields, "owner": str}):
                offered = self.shop.facts("stories", "Epic")
            expect((offered["owner"]["tool"], offered["owner"]["value"], offered["owner"]["is_read"])).to(equal(("epic.edit_field", "", True)))

    with context("of a node no tool edits"):
        with it("should be empty for a file"):
            expect(self.shop.values("stories", "File")).to(be_empty)

        with it("should be empty for an operation, which its class's tools write"):
            expect(self.shop.values("clean_engineering", "Operation")).to(be_empty)

        with it("should be none for an id the graph does not hold"):
            expect(self.shop.graph.editable_facts("no such id")).to(be_none)
