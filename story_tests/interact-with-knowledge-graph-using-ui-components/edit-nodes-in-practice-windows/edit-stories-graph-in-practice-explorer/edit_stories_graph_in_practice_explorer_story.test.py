from __future__ import annotations

from story_test import and_, background, but_, given, scenario, story, then, when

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
            raise NotImplementedError
        with when("the Person renames *Add One Book* to *Add A Single Book*"):
            # scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
            # scenario.rename("Add A Single Book")
            raise NotImplementedError
        with then("the Story Explorer shows *Add A Single Book* under *Add Book To Cart*"):
            raise NotImplementedError
        with and_("the scenarios file of *Add Book To Cart* heads the scenario *Add A Single Book*"):
            raise NotImplementedError
    with scenario("A step added to a scenario is written after its last step"):
        with given("the scenario *Add One Book* ends with the Then *the cart holds one book*"):
            raise NotImplementedError
        with when("the Person adds the step *And the cart total is the book's price* to *Add One Book*"):
            # scenario = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book))
            # scenario.new_step("And", "the cart total is the book's price")
            raise NotImplementedError
        with then("the Story Explorer shows the new step after *the cart holds one book*"):
            raise NotImplementedError
        with and_("the scenarios file holds it as the scenario's last step"):
            raise NotImplementedError
    with scenario("A step's keyword changed in the Story Explorer is changed in its file"):
        with given("the scenario *Add One Book* holds the step *And the cart total is the book's price*"):
            raise NotImplementedError
        with when("the Person changes that step's keyword to *But*"):
            # step = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book, the cart total is the book's price))
            # step.edit_keyword("But")
            raise NotImplementedError
        with then("the Story Explorer and the scenarios file show the step as *But the cart total is the book's price*"):
            raise NotImplementedError
    with scenario("An example's field edited in the Story Explorer is changed in its table"):
        with given("the story *Add Book To Cart* has the example *one paperback* with the price *12.99*"):
            raise NotImplementedError
        with when("the Person changes the price of *one paperback* to *14.99*"):
            # example = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, one paperback))
            # example.edit_field("price", "14.99")
            raise NotImplementedError
        with then("the Story Explorer shows *one paperback* at *14.99*"):
            raise NotImplementedError
        with and_("the examples table of *Add Book To Cart* holds *14.99* for it"):
            raise NotImplementedError
    with scenario("A keyword of the other kind is refused"):
        with given("the scenario *Add One Book* holds the chained line *And the cart total is the book's price*"):
            raise NotImplementedError
        with when("the Person changes that line's keyword to *When*"):
            # step = graph.node(SelectionPath(stories, Sell Books, Add Book To Cart, Add One Book, the cart total is the book's price))
            # step.edit_keyword("When")
            #   -> StoryMapEditRefused
            raise NotImplementedError
        with then("the Story Explorer says the edit is refused because that line takes And or But, not When"):
            raise NotImplementedError
        with but_("the scenarios file still holds *And the cart total is the book's price*"):
            raise NotImplementedError
    with scenario("An edit of a scenario gone since the Story Explorer read it is refused"):
        with given("the Story Explorer shows the scenario *Add One Book*"):
            raise NotImplementedError
        with but_("*Add One Book* was removed from the scenarios file since the Story Explorer read it"):
            raise NotImplementedError
        with when("the Person renames *Add One Book* to *Add A Single Book*"):
            # scenario = StoryNode.load(file, "sell-books/add-book-to-cart/add-one-book")
            #   -> StoryNodeNotFound
            raise NotImplementedError
        with then("the Story Explorer says no scenario is at the path of *Add One Book*"):
            raise NotImplementedError
        with but_("no scenario *Add A Single Book* is written"):
            raise NotImplementedError
