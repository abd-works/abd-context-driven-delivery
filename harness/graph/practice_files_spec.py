"""The files a practice is written in, and those each of its fidelities is written in, as the knowledge graph answers
them from the nodes it read (``practice.files``, ``practice.fidelities[name].files``): each file is written at the
highest fidelity a node read from it shows, the fidelity its reading recorded on the node, else the one that creates the
node's type. No folder is searched and no declared pattern is matched: a file belongs to a fidelity because of what the
graph read from it."""

import time
from pathlib import Path

from expects import be, be_below, equal, expect, have_key
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.bdd.bdd import Bdd
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.stories.stories import Stories
from harness.graph.realization_documents import RealizationDocuments
from harness.graph.rule_fixture import RuleFixture

_MODEL_DOCUMENT = "# Order model\n\n## Module: orders\n\n**Order**\n- total: Number\n- place(customer)\n- cancel()\n"
_WITHOUT_BODIES = 'class Basket:\n    total: int\n\n    def add(self, book):\n        """Add book to the basket."""\n'
_WITH_A_BODY = "class Shelf:\n    count: int\n\n    def stock(self, book):\n        self.count += 1\n"
_MAP = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n### (S) Customer --> Cancel Order\n"
_SCENARIOS = (
    "# Sub-epic: Take Orders\n\n## Story: Place Order\n\n#### Scenario: Order one book\n\n"
    "*Given* a Customer with an empty basket\n*When* the Customer places an order for one book\n*Then* the order holds one line\n"
)
_THIN_SLICE = "# Thin slicing\n\n## Increments\n\n### Increment 1: First\n\n**Stories in this increment:**\n\n- *Place Order*\n"
_DOMAIN_MODEL = "# Domain Model\n\n## Sales | custom\n\n### Cart\n\n#### Cart <<Aggregate Root>> <<Entity>>\n\n------\n+ id: string\n----\n+ checkOut(): void\n"
_CONTEXT_MAP = "# Bounded Context Map — Shop\n\n## Sales | custom\n\n### Cart\n\nCart - the cart\n"
_SIGNATURES = 'from mamba import description, it\n\nwith description("a basket"):\n    with it("should total its lines"):\n        # BDD: SIGNATURE\n        pass\n'
_BDD_REALIZATION = (
    "# BDD Realization — Basket\n\nFidelity: realization\n\n## behavior driven development:\n\n"
    "<!-- spec: basket/basket_spec.py -->\n\n### a basket\n\n```\nit should total its lines\n-> Basket.total()\n```\n"
)
# A scenario realization whose heading links the scenario it realizes, by the scenarios file and the scenario's anchor.
_SCENARIO_REALIZATION = (
    "# Scenario Realizations: Take Orders\n\n## Place Order\n\n"
    "### Scenario: [Order one book](../story_tests/sell-books/take-orders/take_orders_story.test.md#scenario-order-one-book)\n\n"
    "*Given* a Customer with an empty basket\n-> Basket.create()\n"
)
# A scenario realization whose heading writes a scenario's name without linking it.
_UNLINKED_REALIZATION = (
    "# Scenario Realizations: Take Orders\n\n## Place Order\n\n### Scenario: Order one book\n\n"
    "*Given* a Customer with an empty basket\n-> Basket.create()\n"
)
_STORY_TEST = '''from story_test import given, scenario, story, then, when

# Epic: Sell Books
# Sub-epic: Take Orders

# Story: Place Order
# Actor: Customer
with story("Place Order"):
    with scenario("Order one book"):
        with given("a Customer with an empty basket"):
            basket = Basket()
        with when("the Customer places an order for one book"):
            order = basket.place()
        with then("the order holds one line"):
            expect(order.lines).to(have_len(1))
'''

# Scenarios one realization heads, and the longest placing the practice's files may take with them.
_MANY_SCENARIOS = 150
_PLACED_SECONDS = 0.2


class _Named:
    """The files a fixture's practice answers, each named from the fixture's folder, as a reader compares them."""

    def __init__(self, fixture: RuleFixture) -> None:
        self._fixture = fixture
        self._practice = fixture.practice

    def of(self, fidelity: str) -> list[str]:
        """The files the fidelity answers, each named from the fixture's folder."""
        return [self._from_root(file) for file in self._practice.fidelities[fidelity].files]

    def fidelity_of(self, file: str) -> str:
        """The fidelity the practice answers for file, named from the fixture's folder."""
        return self._practice.files.fidelity_of(self._fixture.root / file)

    def _from_root(self, file: Path) -> str:
        return file.relative_to(self._fixture.root).as_posix()


with description("the files a practice's fidelity is written in, as the graph read them") as self:
    with before.all:
        self.fixture = RuleFixture(
            CleanEngineering,
            {".context/order-model.md": _MODEL_DOCUMENT, "src/basket.py": _WITHOUT_BODIES, "src/shelf.py": _WITH_A_BODY, "notes/readme.txt": "Nothing to read.\n"},
        )
        self.files = _Named(self.fixture)

    with context("with a model document and code whose classes have no bodies"):
        with it("should hold both at the model fidelity"):
            expect(self.files.of("model")).to(equal([".context/order-model.md", "src/basket.py"]))

    with context("with code whose class has a body"):
        with it("should hold it at the code fidelity"):
            expect(self.files.of("code")).to(equal(["src/shelf.py"]))

        with it("should answer the code fidelity for that file"):
            expect(self.files.fidelity_of("src/shelf.py")).to(equal("code"))

    with context("with a file the practice read no node from"):
        with it("should answer no fidelity for it"):
            expect(self.files.fidelity_of("notes/readme.txt")).to(equal(""))

    # Card 2036afa12ec7: an edit asks the fidelity of the file it writes, and working out every file's took 1.4 s of a
    # class added to this repository's 60,500 Clean Engineering nodes, since each edit made the files worked out stale.
    with context("asked the fidelity of the one file an edit writes"):
        with before.all:
            reading = self.fixture.practice.reading
            asked: list[str] = []
            shown = reading.fidelities_shown
            reading.fidelities_shown = lambda node: (asked.append(node.source.file if node.source is not None else ""), shown(node))[1]
            self.fidelity = reading.fidelity_written_at("src/shelf.py")
            del reading.fidelities_shown
            self.asked = sorted(set(asked))

        with it("should answer the fidelity the file is written at"):
            expect(self.fidelity).to(equal("code"))

        with it("should read only the nodes that name the file's lines"):
            expect(self.asked).to(equal(["src/shelf.py"]))

    # Card 0ac705f75cda: the check after an edit asks the fidelity of the file edited, a path in the checkout.
    with context("asked the fidelity of a file named by its path in the checkout"):
        with it("should answer the fidelity the file is written at"):
            expect(self.fixture.practice.reading.fidelity_of(self.fixture.root / "src" / "shelf.py")).to(equal("code"))

        with it("should answer no fidelity for a file outside the folder the practice is read from"):
            expect(self.fixture.practice.reading.fidelity_of(self.fixture.root.parent / "elsewhere" / "src" / "shelf.py")).to(equal(""))

    # A story's recorded fidelity is how far its work has come in other files, so it never moves the story map's own file.
    with context("with a story map whose story has scenarios in a markdown file and a story test with bodies"):
        with before.all:
            files = {
                ".context/story-map.md": _MAP,
                "story_tests/sell-books/take-orders/take_orders_story.test.md": _SCENARIOS,
                "story_tests/sell-books/take-orders/place_order_story.test.py": _STORY_TEST,
            }
            self.stories = _Named(RuleFixture(Stories, files))

        with it("should hold the story map at the story map fidelity"):
            expect(self.stories.of("story_map")).to(equal([".context/story-map.md"]))

        with it("should hold the scenarios file at the scenarios fidelity"):
            expect(self.stories.of("scenarios")).to(equal(["story_tests/sell-books/take-orders/take_orders_story.test.md"]))

        with it("should hold the story test with bodies at the acceptance tests fidelity"):
            expect(self.stories.of("acceptance_tests")).to(equal(["story_tests/sell-books/take-orders/place_order_story.test.py"]))

    # A story map and its thin slice are read from their markdown; the drawio and the whiteboard rendered beside each
    # draw the same nodes, so they are placed where the markdown is, though no reading reads a drawing.
    with context("with a story map and a thin slice, each drawn as a drawio and a whiteboard beside it"):
        with before.all:
            files = {
                ".context/story-map.md": _MAP,
                ".context/story-map.drawio": "<mxfile/>",
                ".context/story-map.whiteboard": "{}",
                ".context/thin-slice.md": _THIN_SLICE,
                ".context/thin-slice.drawio": "<mxfile/>",
                ".context/thin-slice.whiteboard": "{}",
            }
            self.drawn = _Named(RuleFixture(Stories, files))

        with it("should hold the map, the thin slice and every drawing of them at the story map fidelity"):
            expect(self.drawn.of("story_map")).to(equal([
                ".context/story-map.drawio", ".context/story-map.md", ".context/story-map.whiteboard",
                ".context/thin-slice.drawio", ".context/thin-slice.md", ".context/thin-slice.whiteboard",
            ]))

    # One class in two formats is one node: its code, the file with the most detail, carries what its reading recorded.
    with context("with a class a model document describes and code with a body declares"):
        with before.all:
            files = {".context/shelf-model.md": "# Shelf model\n\n## Module: src\n\n**Shelf**\n- count: Number\n- stock(book)\n", "src/shelf.py": _WITH_A_BODY}
            self.both = _Named(RuleFixture(CleanEngineering, files))

        with it("should hold the model document at the model fidelity"):
            expect(self.both.fidelity_of(".context/shelf-model.md")).to(equal("model"))

        with it("should hold the code at the code fidelity"):
            expect(self.both.fidelity_of("src/shelf.py")).to(equal("code"))

    # A module is read from its folder; its card's words are facts of it, so the card is a file of the modules fidelity.
    with context("with a module whose folder holds its card"):
        with before.all:
            files = {"orders/.context/module-context.md": "# orders\n\nTakes orders.\n", "orders/order.py": _WITHOUT_BODIES}
            self.modules = _Named(RuleFixture(CleanEngineering, files))

        with it("should hold the card at the modules fidelity"):
            expect(self.modules.fidelity_of("orders/.context/module-context.md")).to(equal("modules"))

    # The drawings rendered from the modules and from a model document draw the nodes those documents hold, so each is
    # placed where they are, though no reading reads a drawing.
    with context("with the modules drawn as a drawio and a whiteboard, and a model document drawn beside it"):
        with before.all:
            files = {
                "orders/.context/module-context.md": "# orders\n\nTakes orders.\n",
                "orders/order.py": _WITHOUT_BODIES,
                ".context/modules.drawio": "<mxfile/>",
                ".context/modules.whiteboard": "{}",
                ".context/shelf-model.md": "# Shelf model\n\n## Module: src\n\n**Shelf**\n- count: Number\n- stock(book)\n",
                ".context/shelf-model.drawio": "<mxfile/>",
                ".context/shelf-model.whiteboard": "{}",
            }
            # The fixture is kept, since its folder holds the drawings and goes when it does.
            self.drawn_fixture = RuleFixture(CleanEngineering, files)
            self.drawn = _Named(self.drawn_fixture)

        with it("should hold the drawings of the modules at the modules fidelity"):
            expect(self.drawn.of("modules")).to(equal([".context/modules.drawio", ".context/modules.whiteboard", "orders", "orders/.context/module-context.md"]))

        with it("should hold the drawings of the model document at the model fidelity"):
            expect([file for file in self.drawn.of("model") if file.startswith(".context/")]).to(equal([".context/shelf-model.drawio", ".context/shelf-model.md", ".context/shelf-model.whiteboard"]))

    # A bounded context the domain model heads first is one node; the map that heads it again is a file it is written in.
    with context("with a domain model and a bounded-context map that both head one bounded context"):
        with before.all:
            files = {"shop/.context/domain-model.md": _DOMAIN_MODEL, "shop/.context/bounded-context-map.md": _CONTEXT_MAP}
            self.domain = _Named(RuleFixture(Ddd, files))

        with it("should hold the bounded-context map at the bounded context fidelity"):
            expect(self.domain.fidelity_of("shop/.context/bounded-context-map.md")).to(equal("bounded_context"))

    # The drawings of the domain model and of the bounded-context map draw what those documents hold, so each is placed
    # where its document is, though no reading reads a drawing.
    with context("with a domain model and a bounded-context map, each drawn as a drawio and a whiteboard beside it"):
        with before.all:
            files = {
                "shop/.context/domain-model.md": _DOMAIN_MODEL,
                "shop/.context/domain-model.drawio": "<mxfile/>",
                "shop/.context/domain-model.whiteboard": "{}",
                "shop/.context/bounded-context-map.md": _CONTEXT_MAP,
                "shop/.context/bounded-context-map.drawio": "<mxfile/>",
                "shop/.context/bounded-context-map.whiteboard": "{}",
            }
            # The fixture is kept, since its folder holds the drawings and goes when it does.
            self.drawn_domain_fixture = RuleFixture(Ddd, files)
            self.drawn_domain = _Named(self.drawn_domain_fixture)

        with it("should hold the drawings of the bounded-context map at the bounded context fidelity"):
            drawings = ["shop/.context/bounded-context-map.drawio", "shop/.context/bounded-context-map.whiteboard"]
            expect([self.drawn_domain.fidelity_of(drawing) for drawing in drawings]).to(equal(["bounded_context", "bounded_context"]))

        with it("should hold the drawings of the domain model where the domain model is"):
            drawings = ["shop/.context/domain-model.drawio", "shop/.context/domain-model.whiteboard"]
            written_at = self.drawn_domain.fidelity_of("shop/.context/domain-model.md")
            expect([self.drawn_domain.fidelity_of(drawing) for drawing in drawings]).to(equal([written_at, written_at]))

    # A BDD realization draws the describe tree of the specs it names, each under a comment naming the spec's file, and
    # is its spec's source until development writes the spec in code, so BDD reads it as a spec of its own, at the
    # realization fidelity, whether or not it names a spec the graph read.
    with context("with a spec and a BDD realization that names it"):
        with before.all:
            files = {
                "basket/basket_spec.py": _SIGNATURES,
                "basket/.context/basket-bdd-realization.md": _BDD_REALIZATION,
                "basket/.context/gone-bdd-realization.md": _BDD_REALIZATION.replace("basket/basket_spec.py", "gone/gone_spec.py"),
            }
            # The fixture is kept, since its folder holds the realizations and goes when it does.
            self.realized_fixture = RuleFixture(Bdd, files)
            self.realized = _Named(self.realized_fixture)

        with it("should hold the realization at the realization fidelity"):
            expect(self.realized.fidelity_of("basket/.context/basket-bdd-realization.md")).to(equal("realization"))

        with it("should hold a realization naming no spec the graph read at the realization fidelity, as its spec's source"):
            expect(self.realized.fidelity_of("basket/.context/gone-bdd-realization.md")).to(equal("realization"))

        with it("should say a realization naming no spec the graph read holds its model"):
            reading = self.realized_fixture.practice.reading
            expect(reading.holds_none_of_its_model(self.realized_fixture.root / "basket/.context/gone-bdd-realization.md")).to(equal(False))

    # A scenario realization holds the calls of the scenarios it heads, so it is placed at the scenarios fidelity when
    # it heads a scenario the graph read, and nowhere when it heads none.
    with context("with a story's scenarios and a scenario realization that heads one of them"):
        with before.all:
            files = {
                ".context/story-map.md": _MAP,
                "story_tests/sell-books/take-orders/take_orders_story.test.md": _SCENARIOS,
                ".context/take-orders-scenario-realization.md": _SCENARIO_REALIZATION,
                ".context/other-scenario-realization.md": _SCENARIO_REALIZATION.replace("[Order one book]", "[Return a book]").replace("#scenario-order-one-book", "#scenario-return-a-book"),
                ".context/unlinked-scenario-realization.md": _UNLINKED_REALIZATION,
            }
            # The fixture is kept, since its folder holds the realizations and goes when it does.
            self.scenario_fixture = RuleFixture(Stories, files)
            self.scenario_files = _Named(self.scenario_fixture)

        with it("should hold the realization at the scenarios fidelity"):
            expect(self.scenario_files.fidelity_of(".context/take-orders-scenario-realization.md")).to(equal("scenarios"))

        with it("should hold a realization heading no scenario the graph read at none"):
            expect(self.scenario_files.fidelity_of(".context/other-scenario-realization.md")).to(equal(""))

        with it("should hold a realization whose heading writes a scenario's name without linking it at none"):
            expect(self.scenario_files.fidelity_of(".context/unlinked-scenario-realization.md")).to(equal(""))

        with it("should say a realization heading no scenario the graph read holds none of its model"):
            reading = self.scenario_fixture.practice.reading
            expect(reading.holds_none_of_its_model(self.scenario_fixture.root / ".context/other-scenario-realization.md")).to(equal(True))

    # Issue #299: story-map.show and session.file failed with "'NoneType' object has no attribute 'lines_of'": a refresh
    # on another thread let go of the realizations one read had found while a view was placing a scenario with them.
    with context("with a refresh that reads the stories again while a scenario is placed among its realizations"):
        with before.all:
            self.interleaved_fixture = RuleFixture(Stories, {
                ".context/story-map.md": _MAP,
                "story_tests/sell-books/take-orders/take_orders_story.test.md": _SCENARIOS,
                ".context/take-orders-scenario-realization.md": _SCENARIO_REALIZATION,
            })
            reading = self.interleaved_fixture.practice.reading
            scenario = reading.in_graph.nodes("Scenario")[0]
            near = RealizationDocuments.near
            refreshed: list[bool] = []

            def refreshed_between(documents: RealizationDocuments, file: str) -> list[str]:
                # The refresh runs once, after the placing found the realizations and before it reads their lines.
                if not refreshed:
                    refreshed.append(True)
                    reading.read_working_copy()
                return near(documents, file)

            RealizationDocuments.near = refreshed_between
            try:
                self.interleaved_shown = reading.fidelities_shown(scenario)
            finally:
                RealizationDocuments.near = near

        with it("should place the scenario's realization with the realizations it found"):
            expect(self.interleaved_shown).to(have_key(".context/take-orders-scenario-realization.md", "scenarios"))

    # Issue #205: the after-edit check of one file waited on placing each file at its fidelity, and each scenario near a
    # scenario realization read every link of the realization's headings again, so placing one that heads many took
    # seconds: 4 s for 150 scenarios.
    with context("with a scenario realization that heads each of many scenarios"):
        with before.all:
            many = range(_MANY_SCENARIOS)
            scenarios = "".join(f"#### Scenario: Order book {each}\n\n*Given* a Customer with an empty basket\n*When* the Customer orders book {each}\n*Then* the order holds one line\n\n" for each in many)
            headings = "".join(f"### Scenario: [Order book {each}](../story_tests/sell-books/take-orders/take_orders_story.test.md#scenario-order-book-{each})\n\n*Given* a Customer with an empty basket\n-> Basket.create()\n\n" for each in many)
            self.many_fixture = RuleFixture(Stories, {
                ".context/story-map.md": _MAP,
                "story_tests/sell-books/take-orders/take_orders_story.test.md": "# Sub-epic: Take Orders\n\n## Story: Place Order\n\n" + scenarios,
                ".context/take-orders-scenario-realization.md": "# Scenario Realizations: Take Orders\n\n## Place Order\n\n" + headings,
            })
            # Timed by the processor time the placing thread spends, not the clock: in the whole unit tier eight spec
            # processes share the processors, and the clock counted the time this one waited for its turn as the
            # placing's own, failing a placement that takes about 100 ms alone.
            started = time.thread_time()
            self.many_placed = _Named(self.many_fixture).fidelity_of(".context/take-orders-scenario-realization.md")
            self.many_seconds = time.thread_time() - started

        with it("should hold the realization at the scenarios fidelity"):
            expect(self.many_placed).to(equal("scenarios"))

        with it("should place every file within the time an after-edit check has for it"):
            expect(self.many_seconds).to(be_below(_PLACED_SECONDS))

    # Which fidelity each file is at is worked out from every node of the practice, which takes seconds on a large
    # working copy, and every list of files a page asks for reads it; so it is kept until the graph's nodes change.
    with context("asked again while the graph's nodes are unchanged"):
        with it("should answer the files it worked out before"):
            practice = self.fixture.practice
            expect(practice.files).to(be(practice.files))

    with context("asked again after the graph's nodes changed"):
        with it("should work the files out again"):
            practice = self.fixture.practice
            before_the_change = practice.files
            practice.reading.graph.paths.held()
            expect(practice.files).not_to(be(before_the_change))

    with context("of a practice no graph holds"):
        with it("should answer no files"):
            expect(list(Stories().files)).to(equal([]))

        with it("should answer no files for each of its fidelities"):
            expect(Stories().fidelities["story_map"].files).to(equal([]))
