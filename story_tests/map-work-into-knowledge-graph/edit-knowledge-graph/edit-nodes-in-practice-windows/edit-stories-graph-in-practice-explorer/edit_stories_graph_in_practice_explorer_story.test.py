from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests").parent))
sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, SCENARIOS, STORY
from knowledge_graph_page import KnowledgeGraphPage
from story_test import and_, but_, given, scenario, story, then, when
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue, whose steps the board reads

# The Stories tree every practice explorer reads (session.graph_trees with the Stories practice), drawn of the
# Bookshop's story map and a scenarios file of this story's own: Add Book To Cart with the scenario Add One Book and
# the example one paperback. Each edit is the call the tree's entry makes through its node's generated client, as the
# Knowledge Graph app's server makes it (knowledge_graph_page.py); a refusal is kept as the page shows it.

ONE_BOOK = f"{STORY}/add-one-book"
PAPERBACK = f"{STORY}/one-paperback"
ONE_BOOK_HEADING = "#### Scenario: Add One Book\n"
ONE_BOOK_TEXT = """#### Scenario: Add One Book

*Given* the Customer has an empty Cart  
*When* the Customer adds one paperback  
*Then* the cart holds one book
"""
OWN_SCENARIOS = f"""---
artifact: [story-scenarios]
---

# Sub-epic: Fill Cart

## Story: Add Book To Cart

### Examples

#### books

| title | price |
| --- | --- |
| one paperback | 12.99 |

### Behaviors

{ONE_BOOK_TEXT}"""
# The last step of Add One Book as the tree draws it, after its keyword, and the step the Person adds after it.
LAST_STEP = "then the cart holds one book"
ADDED = "the cart total is the book's price"
CHAINED = f"and {ADDED}"


def _steps(names: list[str]) -> list[str]:
    """The steps among the entries the tree draws under a scenario, which draws the examples its steps name beside them."""
    return [name for name in names if name.split(" ")[0] in ("given", "when", "then", "and", "but")]


def _page(*steps_added: str) -> KnowledgeGraphPage:
    """The Knowledge Graph app's page on the Bookshop's story map and this story's own scenarios file, its tree read
    once, with each Then of steps_added already added to Add One Book."""
    page = KnowledgeGraphPage(files={MAP: FILES[MAP], SCENARIOS: OWN_SCENARIOS})
    for text in steps_added:
        page.edited("scenario.new_step", ONE_BOOK, file=SCENARIOS, step_type="then", text=text)
    page.shown = page.tree()
    return page


# Epic: Edit Nodes In Practice Windows
# Orders: 0.10.3.2

# Story: Edit Stories Graph In Practice Explorer
# Actor: Person
# | The Story Explorer's edits of a story's scenarios, steps and examples, each through the Stories node tool for that node.
# |
# | ### Domain terms
# |
# | - Story Explorer: the Stories pane that shows the story hierarchy, story, scenario, step and example (`stories/client/story_explorer/`, `.context/main-sketch.md`).
# | - [model node](../../../harness/graph/.context/graph-model.md#modelnode--node): the base edits the Story Explorer's entries share with every pane.
# | - Stories node tools: `scenario.rename`, `scenario.new_step`, `step.rename`, `step.edit_keyword`, `step.new_continuation`, `example.edit_field` (`cdd_guidance/practices/stories/model/story_map.py`).
# |
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | The person, 2026-12-09 | "all edit operations on UI need to use these operations, eg KG and Story Editor, Story Explorer should support add/remove/etc" |
# | | `.context/main-sketch.md`, NodeEditorView | the Story Editor and Story Explorer offer the same add, remove, rename and move on their own views of Stories nodes, through the same operations |
# | | `cdd_guidance/practices/stories/model/story_map.py` | the Stories node tools of scenarios, steps and examples |
# | | `.context/thin-slice.md`, Increment 1 | the story is in Decoupled And Synchronized UIs |
with story("Edit Stories Graph In Practice Explorer"):
    with scenario("A scenario renamed in the Story Explorer is renamed in its scenarios file"):
        with given("the Story Explorer shows the story *Add Book To Cart* with the scenario *Add One Book*"):
            self.page = _page()
            expect(self.page.under("Add Book To Cart")).to(contain("Add One Book"))
        with when("the Person renames *Add One Book* to *Add A Single Book*"):
            # scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
            # scenario.rename("Add A Single Book")
            self.page.edited("scenario.rename", ONE_BOOK, file=SCENARIOS, name="Add A Single Book")
        with then("the Story Explorer shows *Add A Single Book* under *Add Book To Cart*"):
            expect(("Add A Single Book" in self.page.under("Add Book To Cart"), "Add One Book" in self.page.names(), self.page.refused)).to(equal((True, False, "")))
        with and_("the scenarios file of *Add Book To Cart* heads the scenario *Add A Single Book*"):
            expect(("#### Scenario: Add A Single Book" in self.page.text(SCENARIOS), ONE_BOOK_HEADING in self.page.text(SCENARIOS))).to(equal((True, False)))
            self.page.leave()
    with scenario("A step added to a scenario is written after its last step"):
        with given("the scenario *Add One Book* ends with the Then *the cart holds one book*"):
            self.page = _page()
            expect(_steps(self.page.under("Add One Book"))[-1:]).to(equal([LAST_STEP]))
        with when("the Person adds the step *And the cart total is the book's price* to *Add One Book*"):
            # scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
            # scenario.new_step("And", "the cart total is the book's price")
            self.page.edited("scenario.new_step", ONE_BOOK, file=SCENARIOS, step_type="then", text=ADDED)
        with then("the Story Explorer shows the new step after *the cart holds one book*"):
            expect((self.page.under(LAST_STEP), self.page.refused)).to(equal(([CHAINED], "")))
        with and_("the scenarios file holds it as the scenario's last step"):
            expect(self.page.text(SCENARIOS)).to(contain(f"*Then* the cart holds one book  \n  *And* {ADDED}\n"))
            expect(self.page.text(SCENARIOS).rstrip().endswith(f"*And* {ADDED}")).to(equal(True))
            self.page.leave()
    with scenario("A step's keyword changed in the Story Explorer is changed in its file"):
        with given("the scenario *Add One Book* holds the step *And the cart total is the book's price*"):
            self.page = _page(ADDED)
            expect(self.page.under(LAST_STEP)).to(equal([CHAINED]))
        with when("the Person changes that step's keyword to *But*"):
            # step = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book, the cart total is the book's price))
            # step.edit_keyword("But")
            self.page.edited("step.edit_keyword", self.page.path_of(LAST_STEP, CHAINED), file=SCENARIOS, keyword="But")
        with then("the Story Explorer and the scenarios file show the step as *But the cart total is the book's price*"):
            expect((self.page.under(LAST_STEP), self.page.refused)).to(equal(([f"but {ADDED}"], "")))
            expect(self.page.text(SCENARIOS)).to(contain(f"*But* {ADDED}"))
            self.page.leave()
    with scenario("An example's field edited in the Story Explorer is changed in its table"):
        with given("the story *Add Book To Cart* has the example *one paperback* with the price *12.99*"):
            self.page = _page()
            expect(self.page.answered("example.show", file=SCENARIOS, read_path=PAPERBACK)["row"]["price"]).to(equal("12.99"))
        with when("the Person changes the price of *one paperback* to *14.99*"):
            # example = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, one paperback))
            # example.edit_field("price", "14.99")
            self.page.edited("example.edit_field", PAPERBACK, file=SCENARIOS, field="price", text="14.99")
        with then("the Story Explorer shows *one paperback* at *14.99*"):
            expect(("one paperback" in self.page.under("Add Book To Cart"), self.page.refused)).to(equal((True, "")))
            expect(self.page.answered("example.show", file=SCENARIOS, read_path=PAPERBACK)["row"]["price"]).to(equal("14.99"))
        with and_("the examples table of *Add Book To Cart* holds *14.99* for it"):
            expect(("| one paperback | 14.99 |" in self.page.text(SCENARIOS), "12.99" in self.page.text(SCENARIOS))).to(equal((True, False)))
            self.page.leave()
    with scenario("A keyword of the other kind is refused"):
        with given("the scenario *Add One Book* holds the chained line *And the cart total is the book's price*"):
            self.page = _page(ADDED)
            expect(self.page.under(LAST_STEP)).to(equal([CHAINED]))
        with when("the Person changes that line's keyword to *When*"):
            # step = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book, the cart total is the book's price))
            # step.edit_keyword("When")
            #   -> StoryMapEditRefused
            self.page.edited("step.edit_keyword", self.page.path_of(LAST_STEP, CHAINED), file=SCENARIOS, keyword="When")
        with then("the Story Explorer says the edit is refused because that line takes And or But, not When"):
            expect(self.page.refused).to(equal(f"StoryMapEditRefused: edit_keyword on {ADDED} refused: {ADDED} takes And or But, not When"))
        with but_("the scenarios file still holds *And the cart total is the book's price*"):
            expect((self.page.text(SCENARIOS).count(f"*And* {ADDED}"), self.page.under(LAST_STEP))).to(equal((1, [CHAINED])))
            self.page.leave()
    with scenario("An edit of a scenario gone since the Story Explorer read it is refused"):
        with given("the Story Explorer shows the scenario *Add One Book*"):
            self.page = _page()
            expect(self.page.under("Add Book To Cart")).to(contain("Add One Book"))
        with but_("*Add One Book* was removed from the scenarios file since the Story Explorer read it"):
            # A chat removed it and had the graph read the file again (graph.refresh); the tree drawn stays as it was.
            self.page.edited_by_hand(SCENARIOS, ONE_BOOK_TEXT, "")
            self.page.answered("graph.refresh", paths=[SCENARIOS])
        with when("the Person renames *Add One Book* to *Add A Single Book*"):
            # scenario = StoryNode.load(file, "sell-books/add-book-to-cart/add-one-book")
            #   -> StoryNodeNotFound
            self.page.edited("scenario.rename", ONE_BOOK, file=SCENARIOS, name="Add A Single Book")
        with then("the Story Explorer says no scenario is at the path of *Add One Book*"):
            expect(self.page.refused).to(contain("StoryNodeNotFound"))
            expect(self.page.refused).to(contain(ONE_BOOK))
        with but_("no scenario *Add A Single Book* is written"):
            expect(("Add A Single Book" in self.page.text(SCENARIOS), "Add A Single Book" in self.page.names())).to(equal((False, False)))
            self.page.leave()
