"""BDD spec for a screen's story links - the stories, scenarios, and steps a screen shows."""

import sys
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from harness.graph.graph import Graph

from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, Story, StoryMap
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Control, Region, Screen
from cdd_guidance.practices.stories.model.story_tree import StoryTree
from cdd_guidance.practices.ux.model.story_link import HalfStepPair, StepPair, StepPlaceOutOfRange, StepServedAlone, StoryLink, StoryLinkWithoutTarget
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.ux import Ux
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree
from space.session.spec_support.folder_reaper import remove_folder

_BOOKSHOP = _REPO / "cdd_guidance/practices/stories/model/fixtures/bookshop"


def edge_pairs(graph, practice, kind):
    return [(edge.parent.name, edge.child.name) for edge in graph.practices.named(practice).reading.in_graph.edge_index.of(kind)]


def shown(graph, kind, node):
    """The nodes node leads to by its edges of kind on graph."""
    return [edge.child for edge in graph.edges.from_parent(kind, node)]


def story_map_on(graph):
    story_map = StoryMap(graph=graph)
    epic = Epic("Place New Order", 0)
    story = Story("Browse Product Catalog", 0)
    scenario = Scenario("Products are listed", 0)
    scenario.steps.append(Step("the Customer opens the catalog"))
    story.scenarios.append(scenario)
    epic.stories.append(story)
    story_map.epics.append(epic)
    return story_map, story, scenario


class BookshopCopy:
    """The Bookshop's story map and story tests, copied to a folder of their own and read into a graph."""

    def __init__(self) -> None:
        self.folder = Path(SPEC_FOLDERS.made())
        copy_tree(_BOOKSHOP, self.folder, dirs_exist_ok=True)
        self.graph = Graph()
        self.graph.load_working_copy(str(self.folder), {"stories": "."})

    def node(self, node_type: str, name: str):
        return next(node for node in self.graph.practices.named("stories").reading.in_graph.nodes(node_type) if node.name == name)

    def remove(self) -> None:
        remove_folder(self.folder)


_ADD_BOOK_LINK = "[Add Book To Cart](#fill-cart/add-books/add-book-to-cart)"


with description("a screen that shows stories"):
    with context("with the story map made on the screen's graph"):
        with before.each:
            self.graph = Graph()
            self.story_map, self.story, self.scenario = story_map_on(self.graph)
            self.step = StoryTree.of_graph(self.graph).steps(self.graph.practices.named("stories").reading.in_graph.nodes("Scenario")[0])[0]
            self.screen = Screen("Catalog", 0, graph=self.graph)
            self.screen.show_story(self.story)
            self.screen.show_scenario(self.graph.practices.named("stories").reading.in_graph.nodes("Scenario")[0])

        with it("should record the story shown on the screen"):
            expect(edge_pairs(self.graph, "stories", "shownOn")).to(contain(("Browse Product Catalog", "Catalog")))

        with it("should record the screen showing the story"):
            expect(edge_pairs(self.graph, "ux", "shows")).to(equal([("Catalog", "Browse Product Catalog")]))

        with it("should record the scenario it shows on the screen"):
            expect(edge_pairs(self.graph, "stories", "shownOn")).to(contain(("Products are listed", "Catalog")))

        with context("that renames its story"):
            with before.each:
                self.story.name = "Browse The Catalog"

            with it("should still show the renamed story"):
                expect(shown(self.graph, "shows", self.screen)).to(equal([self.story]))

        with it("should write the story as a link to its path"):
            expect(self.screen.shows).to(equal(["[Browse Product Catalog](#place-new-order/browse-product-catalog)"]))

        with it("should write a step an interaction's pair holds as a link to its scenario's path and its place there"):
            expect(StoryLink.from_shown("Step", self.step).written).to(equal(
                "[Browse Product Catalog › Products are listed › the Customer opens the catalog]"
                "(#place-new-order/browse-product-catalog/products-are-listed/step-1)"))

        with it("should refuse a step shown on the screen on its own"):
            expect(lambda: self.screen.show("Step", self.step)).to(raise_error(StepServedAlone))

        with it("should find the same nodes again from what it writes"):
            copy = Screen("Catalog", 0, graph=self.graph)
            for kind, written in (("Story", self.screen.shows), ("Scenario", self.screen.shows_scenarios)):
                for link in written:
                    copy.show(kind, link)
            expect((copy.shows, copy.shows_scenarios)).to(equal((self.screen.shows, self.screen.shows_scenarios)))

    with context("with no story map on its graph"):
        with before.each:
            self.screen = Screen("Catalog", 0)
            self.screen.show_story(_ADD_BOOK_LINK)

        with it("should keep the story's link for the formats"):
            expect(self.screen.shows).to(equal([_ADD_BOOK_LINK]))

        with it("should lead to no story node"):
            expect([link.node for link in self.screen.links_of("Story")]).to(equal([None]))

        with it("should list a story link once"):
            self.screen.show_story(_ADD_BOOK_LINK)
            expect(self.screen.shows).to(equal([_ADD_BOOK_LINK]))

        with context("that joins a graph the story map is read into"):
            # The graph is read once for the context: joining it changes the screen, never the graph.
            with before.all:
                self.bookshop = BookshopCopy()

            with before.each:
                self.screen.join(self.bookshop.graph.practices.of(Ux))

            with after.all:
                self.bookshop.remove()

            with it("should show the story at its link's path"):
                expect(shown(self.bookshop.graph, "shows", self.screen)).to(equal([self.bookshop.node("Story", "Add Book To Cart")]))

    # A graph opened from its save holds Stories' nodes as plain nodes, with only their saved facts and edges.
    with context("with a story map read from markdown story tests, on a graph opened again from its save"):
        with before.all:
            self.bookshop = BookshopCopy()
            self.bookshop.graph.save_json()
            self.scenario = self.bookshop.node("Scenario", "Add a book in stock")
            fresh = Screen("Catalog", 0, graph=self.bookshop.graph)
            fresh.show_scenario(self.scenario)
            self.link = fresh.shows_scenarios[0]
            self.reopened = Graph()
            self.reopened.reads.open_saved(self.bookshop.folder)
            self.screen = Screen("Catalog", 0, graph=self.reopened)
            self.screen.show_scenario(self.link)

        with after.all:
            self.bookshop.remove()

        with it("should hold the scenario its link names"):
            expect([node.node_id for node in shown(self.reopened, "shows_scenarios", self.screen)]).to(equal([self.scenario.node_id]))

        with it("should write the link a fresh build writes"):
            expect(self.screen.shows_scenarios).to(equal([self.link]))


_SCENARIO_LINK = "[Browse Product Catalog › Products are listed](#browse/browse-product-catalog/products-are-listed)"
_STORY_LINK = "[Browse Product Catalog](#browse/browse-product-catalog)"
_STEP_LINK = "[Browse Product Catalog › Products are listed › the Customer opens the catalog](#browse/browse-product-catalog/products-are-listed/step-1)"

with description("a control that serves stories"):
    with context("that is given a story and a scenario, each as a markdown link to its path"):
        with before.each:
            self.control = Control("Products", 0)
            self.control.show_story(_STORY_LINK)
            self.control.show_scenario(_SCENARIO_LINK)

        with it("should write the story as the link it was given"):
            expect(self.control.shows).to(equal([_STORY_LINK]))

        with it("should write the scenario as the link it was given, with its path"):
            expect(self.control.shows_scenarios).to(equal([_SCENARIO_LINK]))

        with it("should refuse a step it is given on its own"):
            expect(lambda: self.control.show("Step", _STEP_LINK)).to(raise_error(StepServedAlone, contain(_STEP_LINK)))

        with it("should serve an association it is given twice only once"):
            self.control.show_scenario(_SCENARIO_LINK)
            expect(len(self.control.shows_scenarios)).to(equal(1))

    with context("that is copied into a map of another format"):
        with before.each:
            source = UxMap.create()
            screen = Screen("Catalog", 0)
            region = Region("product list", 0)
            control = Control("Products", 0)
            control.show_scenario(_SCENARIO_LINK)
            region.append_control(control)
            screen.append_region(region)
            screen.show_scenario(_SCENARIO_LINK)
            source.append_screen(screen)
            self.copy = JsonUxMap.create().parse(JsonUxMap.create().render(source))

        with it("should keep the scenario the control serves, with its path"):
            expect(self.copy.screens[0].regions[0].controls[0].shows_scenarios).to(equal([_SCENARIO_LINK]))

        with it("should keep the scenario the screen serves, with its path"):
            expect(self.copy.screens[0].shows_scenarios).to(equal([_SCENARIO_LINK]))


_IN_STOCK = "fill-cart/add-books/add-book-to-cart/add-a-book-in-stock"

with description("a link a format reads to a story, a scenario or a step"):
    with context("that names the story by its name alone"):
        with it("should be refused, naming the link"):
            expect(lambda: StoryLink.from_shown("Story", "Browse Product Catalog")).to(
                raise_error(StoryLinkWithoutTarget, contain("Browse Product Catalog")))

    with context("that names a step by its key alone"):
        with it("should be refused, naming the link"):
            key = "Browse Product Catalog › Products are listed › the Customer opens the catalog"
            expect(lambda: StoryLink.from_shown("Step", key)).to(raise_error(StoryLinkWithoutTarget, contain(key)))

    with context("that names a step by the heading of its scenario in a file"):
        with it("should be refused, naming the link"):
            written = "[Browse Product Catalog › Products are listed › the Customer opens the catalog](story_tests/browse/browse_story.test.md#scenario-products-are-listed/step-1)"
            expect(lambda: StoryLink.from_shown("Step", written)).to(raise_error(StoryLinkWithoutTarget, contain(written)))

    with context("that names a step by its scenario's path and its place there, in a scenario read from markdown"):
        with before.all:
            self.bookshop = BookshopCopy()
            self.tree = self.bookshop.graph.practices.named("stories").reading.story_tree

        with after.all:
            self.bookshop.remove()

        with it("should find the step at that place, whatever words its key says"):
            link = StoryLink.from_shown("Step", f"[Add Book To Cart › Add a book in stock › words the step no longer says](#{_IN_STOCK}/step-1)")
            step = self.tree.steps(self.bookshop.node("Scenario", "Add a book in stock"))[0]
            expect(link.found_in(self.tree)).to(equal(step))

        with it("should find no step for a path no scenario is at"):
            link = StoryLink.from_shown("Step", "[Add Book To Cart › Gone › a step](#fill-cart/add-books/add-book-to-cart/gone/step-1)")
            expect(link.found_in(self.tree)).to(equal(None))

        with it("should refuse a place past the scenario's last step, naming the link"):
            written = f"[Add Book To Cart › Add a book in stock › a step it does not have](#{_IN_STOCK}/step-40)"
            expect(lambda: StoryLink.from_shown("Step", written).found_in(self.tree)).to(raise_error(StepPlaceOutOfRange, contain(written)))

    with context("written as a markdown link to a file, naming no path"):
        with it("should be refused, naming the link"):
            written = "[Browse Product Catalog › Products are listed](story_tests/browse/browse_story.test.md)"
            expect(lambda: StoryLink.from_shown("Scenario", written)).to(raise_error(StoryLinkWithoutTarget, contain(written)))


with description("a screen showing stories read from the story map and a story test written in markdown"):
    with before.all:
        self.working_copy = Path(SPEC_FOLDERS.made())
        copy_tree(_BOOKSHOP, self.working_copy, dirs_exist_ok=True)
        self.graph = Graph()
        self.graph.load_working_copy(str(self.working_copy), {"stories": "."})
        reading = self.graph.practices.named("stories").reading
        tree = reading.story_tree
        story = next(node for node in reading.in_graph.nodes("Story") if node.name == "Add Book To Cart")
        scenario = next(node for node in reading.in_graph.nodes("Scenario") if node.name == "Add a book in stock")
        self.step = tree.steps(scenario)[0]
        self.screen = Screen("Cart", 0, graph=self.graph)
        self.screen.show_story(story)
        self.screen.show_scenario(scenario)

    with after.all:
        remove_folder(self.working_copy)

    with it("should write the story as a link to its path"):
        expect(self.screen.shows).to(equal(["[Add Book To Cart](#fill-cart/add-books/add-book-to-cart)"]))

    with it("should write the scenario as a link to its path"):
        expect(self.screen.shows_scenarios).to(equal([f"[Add Book To Cart › Add a book in stock](#{_IN_STOCK})"]))

    with it("should write a step an interaction's pair holds as a link to its scenario's path and its place there"):
        expect(StoryLink.from_shown("Step", self.step).written).to(contain(f"](#{_IN_STOCK}/step-1)"))

    with it("should find the same nodes again from what it writes"):
        copy = Screen("Cart", 0, graph=self.graph)
        for kind, written in (("Story", self.screen.shows), ("Scenario", self.screen.shows_scenarios)):
            for link in written:
                copy.show(kind, link)
        expect((copy.shows, copy.shows_scenarios)).to(equal((self.screen.shows, self.screen.shows_scenarios)))


_PLACE_ORDER = "place-order/fill-cart/add-book-to-cart/add-a-book"
_WHEN_LINK = f"[Add Book To Cart › Add a book › the Customer adds the book](#{_PLACE_ORDER}/step-2)"
_THEN_LINK = f"[Add Book To Cart › Add a book › the cart holds the book](#{_PLACE_ORDER}/step-3)"
_AND_LINK = f"[Add Book To Cart › Add a book › the total is its price](#{_PLACE_ORDER}/step-3/step-1)"


with description("a When→Then pair an interaction carries out"):
    with context("read from a format's record of a When and the Thens that answer it, an And among them"):
        with before.all:
            self.pair = StepPair.from_record({"when": _WHEN_LINK, "thens": [_THEN_LINK, _AND_LINK]})

        with it("should follow the When by its path"):
            expect(self.pair.when.path).to(equal(f"{_PLACE_ORDER}/step-2"))

        with it("should follow each Then by its path, the And under its Then"):
            expect([then.path for then in self.pair.thens]).to(equal([f"{_PLACE_ORDER}/step-3", f"{_PLACE_ORDER}/step-3/step-1"]))

        with it("should write the record it was read from"):
            expect(self.pair.as_record()).to(equal({"when": _WHEN_LINK, "thens": [_THEN_LINK, _AND_LINK]}))

    with context("that names a When and no Then"):
        with it("should be refused, naming the pair"):
            expect(lambda: StepPair.from_record({"when": _WHEN_LINK, "thens": []})).to(raise_error(HalfStepPair, contain("names no Then")))

    with context("that names Thens and no When"):
        with it("should be refused, naming the pair"):
            expect(lambda: StepPair.from_record({"thens": [_THEN_LINK]})).to(raise_error(HalfStepPair, contain("names no When")))

    with context("that names its When by its words alone"):
        with it("should be refused, naming the link"):
            expect(lambda: StepPair.from_record({"when": "the Customer adds the book", "thens": [_THEN_LINK]})).to(
                raise_error(StoryLinkWithoutTarget, contain("the Customer adds the book")))
