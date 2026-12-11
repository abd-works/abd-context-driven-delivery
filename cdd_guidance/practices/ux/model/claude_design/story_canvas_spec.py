"""Mamba spec for a Claude Design story map. Render writes the canvas: the map page and the screens page."""

import json
import shutil
import tempfile
from pathlib import Path
from urllib.parse import quote

from mamba import after, description, context, it, before
from expects import be, contain, equal, expect, match

from cdd_guidance.practices.ux.model.claude_design.fixtures.graph_canvas import GraphCanvas
from cdd_guidance.practices.ux.model.claude_design.story_canvas import ClaudeDesignStory, ClaudeDesignStoryMap, NodeLink
from cdd_guidance.practices.ux.model.claude_design.fixtures.linked_terms_project import (
    ADD_OPERATION,
    CART_CARD,
    LINES_PROPERTY,
    CART_LANGUAGE,
    LINE_CARD,
    OUTLINE,
    SCENARIOS_FILE,
    LinkedTermsProject,
)
from cdd_guidance.practices.ux.model.claude_design.story_screen import StoryScreen, WrittenMarkup
from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, StepType, Story, StoryMap
from cdd_guidance.practices.ux.model.nodes import Interaction, Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from harness.graph.graph import Graph
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import linked, path_of


# The path of the epics the spec's stories are under.
_PLAN_EPICS = "onboard-a-customer/select-plan"
# The path of the Choose Plan story the linked terms project's scenarios are written under.
_CHOOSE_PLAN_PATH = f"{_PLAN_EPICS}/choose-plan"

def _story_map() -> StoryMap:
    story_map = StoryMap()
    epic = Epic("Onboard A Customer", 1)
    sub_epic = Epic("Select Plan", 1)
    story = Story("Choose Plan", 1)
    story.actors.append("Customer")
    scenario = Scenario("See the plan catalog", 1)
    scenario.steps.append(Step("the Customer has no account", StepType.GIVEN, 1))
    scenario.steps.append(Step("the Customer opens My Paradise", StepType.WHEN, 2))
    story.scenarios.append(scenario)
    sub_epic.stories.append(story)
    sub_epic.stories.append(Story("Create Credentials", 2))
    epic.epics.append(sub_epic)
    story_map.epics.append(epic)
    return story_map


def _catalog_screen() -> Screen:
    screen = Screen("Plan catalog", 1)
    screen.image = "shots/plan-catalog.png"
    screen.prototype = "plan-catalog.dc.html"
    screen.show_scenario(linked(_PLAN_EPICS, "Choose Plan \u203a See the plan catalog"))
    return screen


def _carrying_out(screen: Screen, name: str, key: str, when: tuple, thens: list) -> Screen:
    """screen with an interaction called name that carries out the When→Then pair of the scenario of key, ``Story ›
    Scenario``: the When when, then each of thens, each a step's words and its place."""
    interaction = Interaction(name, len(screen.interactions))
    interaction.pair_with(linked(_PLAN_EPICS, f"{key} \u203a {when[0]}", when[1]),
                          [linked(_PLAN_EPICS, f"{key} \u203a {words}", place) for words, place in thens])
    screen.append_interaction(interaction)
    return screen


def _ux_map(*screens: Screen) -> UxMap:
    ux_map = UxMap.create()
    for screen in screens:
        ux_map.append_screen(screen)
    return ux_map


def _outline_map() -> StoryMap:
    """Create Credentials with an outline whose steps name its columns, and two rows in its Examples table."""
    story_map = StoryMap()
    epic = Epic("Create Account", 1)
    story = Story("Create Credentials", 1)
    outline = Scenario("Enter Invalid credentials", 1)
    outline.steps.append(Step("the Customer has entered {example}", StepType.GIVEN, 1))
    outline.steps.append(Step("the Customer registers the credentials", StepType.WHEN, 2))
    outline.steps.append(Step("the {message} message is shown", StepType.THEN, 3))
    outline.examples["missing email"] = {"message": "++email required++"}
    outline.examples["password missing letters"] = {"message": "password rule"}
    story.scenarios.append(outline)
    epic.stories.append(story)
    story_map.epics.append(epic)
    return story_map


def _tree_of(explorer: str) -> list:
    return json.loads(explorer.split("tree() {\nreturn ", 1)[1].split(";\n}", 1)[0])


# The path of each example row of the outline Order a number of copies, which the explorer's rows write.
_EXAMPLE_PATHS = {"one copy": "sell-books/browse-book-list/order-a-number-of-copies/one-copy",
                  "three copies": "sell-books/browse-book-list/order-a-number-of-copies/three-copies"}
# A story map and its scenarios file, which name every part by its place.
_STORY_FILES = {
    "story-map.md": "# (E) Sell Books\n## (S) Customer --> [Browse Book List](story_tests/sell-books/browse_book_list_story.test.md)\n",
    "story_tests/sell-books/browse_book_list_story.test.md": (
        "# Story: Browse Book List\n\n#### Scenario: List every book\n\n"
        "*Given* the shelf holds two books\n*When* the Customer opens the book list\n\n"
        "#### Scenario Outline: Order a number of copies\n\n*When* the Customer orders <copies> copies\n\n"
        "#### Examples\n\n| example | copies |\n| --- | --- |\n| one copy | 1 |\n| three copies | 3 |\n"),
    "ux/ux.json": '{"name": "Bookshop", "screens": []}',
}


def _groups_shown(explorer: str) -> list:
    """The step groups of the first scenario of the explorer's first story, each its text, images and kind."""
    scenario = _tree_of(explorer)[0]["e"][0]["s"][0]["c"][0]
    return [{key: group[key] for key in ("x", "i", "k")} for group in scenario["t"]]


def _scenario_shown(explorer: str, name: str) -> tuple:
    """Whether the explorer's scenario called name is a Background, and the screen it is shown on."""
    def scenarios(epic: dict):
        for story in epic.get("s", []):
            yield from story["c"]
        for sub in epic.get("e", []):
            yield from scenarios(sub)
    found = next(scenario for epic in _tree_of(explorer) for scenario in scenarios(epic) if scenario["n"] == name)
    return found["b"], found["p"]


with description("a link from outside a story canvas to one node of its explorer"):
    with it("names the node by the 64-bit FNV-1a hash of its path, in base 36"):
        expect(NodeLink("a").name).to(equal("node~2o0ongoiv4rrg"))

    with it("names a node of any depth in at most 128 characters, the most Claude Design passes on to the canvas"):
        deep = "/".join(["interact-with-generated-content-using-guidance-panel"] * 6) + "/step-2"
        expect(len(NodeLink(deep).name) <= 128).to(equal(True))

    with it("links to the node on the canvas by that name"):
        expect(NodeLink("a").on("https://claude.ai/artifact/canvas")).to(equal("https://claude.ai/artifact/canvas#" + NodeLink("a").name))


with description("a Claude Design story map") as self:
    # The first canvas a process draws reads the canvas's templates and imports its writers, which later draws use as
    # they are; draw one here, so the first example does not pay for that.
    with before.all:
        GraphCanvas.of(_story_map(), _ux_map(_catalog_screen())).files()

    with before.each:
        self.files = GraphCanvas.of(_story_map(), _ux_map(_catalog_screen())).files()
        self.canvas = json.loads(self.files["project/canvas.json"])

    with context("rendered from a story map whose step is shown on a screen"):
        with it("puts the story map, the story explorer and each screen on its own page"):
            expect([page["id"] for page in self.canvas["pages"]]).to(equal(["story-map", "screens", "screen-plan-catalog"]))
            expect(self.canvas["boards"]["screens/plan-catalog.dc.html"]["page"]).to(equal("screen-plan-catalog"))

        with it("opens in play mode on the story explorer, where a link from outside the canvas finds its node"):
            expect(self.canvas["launch"]).to(equal({"view": "focused", "page": "screens", "file": "screens/explorer.dc.html"}))

        with it("draws the whole story map on one artboard: epic, sub-epic and story cards"):
            story_map = self.files["project/Main.dc.html"]
            for name in ("Onboard A Customer", "Select Plan", "Choose Plan", "Create Credentials"):
                expect(story_map).to(contain(name))
            expect(self.canvas["boards"]["Main.dc.html"]["page"]).to(equal("story-map"))
            expect([name for name in self.canvas["boards"] if self.canvas["boards"][name]["page"] == "story-map"]).to(equal(["Main.dc.html"]))

        with it("sizes the story map to one column per story inside its margin"):
            board = self.canvas["boards"]["Main.dc.html"]
            expect(board["w"]).to(equal(2 * ClaudeDesignStory.width_px + ClaudeDesignStory.gap_px + 2 * ClaudeDesignStoryMap.margin))

        with it("puts the screen a story's step is shown on under the story, opening the explorer at that step"):
            story_map = self.files["project/Main.dc.html"]
            story, scenario = (quote(path_of(_PLAN_EPICS, key), safe="") for key in ("Choose Plan", "Choose Plan › See the plan catalog"))
            expect(story_map).to(contain(f'href="/screens/explorer.dc.html#story={story}&scenario={scenario}&step='))

        with it("draws the thumbnail as No screenshot while the canvas's project does not hold the screen's image"):
            story_map = self.files["project/Main.dc.html"]
            expect((story_map.count('src="shots/plan-catalog.png"'), "No screenshot" in story_map)).to(equal((0, True)))

        with it("draws the thumbnail from the screen's image once the canvas's project holds it"):
            workspace = Path(tempfile.mkdtemp(prefix="cdd-story-shot-"))
            try:
                (workspace / "project" / "shots").mkdir(parents=True)
                (workspace / "project" / "shots" / "plan-catalog.png").write_bytes(bytes(20000))
                story_map = GraphCanvas.of(_story_map(), _ux_map(_catalog_screen())).files(workspace)["project/Main.dc.html"]
            finally:
                shutil.rmtree(workspace, ignore_errors=True)
            expect(story_map).to(contain('src="shots/plan-catalog.png"'))

        with it("links each story card to the explorer opened at its story"):
            story = quote(path_of(_PLAN_EPICS, "Choose Plan"), safe="")
            expect(self.files["project/Main.dc.html"]).to(contain(f'<a href="/screens/explorer.dc.html#story={story}" '))

        with it("draws each epic once, across all its sub-epics"):
            expect(self.files["project/Main.dc.html"].count("Onboard A Customer")).to(equal(1))

        with it("draws on the dark abd background, not white"):
            expect(self.files["project/Main.dc.html"]).to(contain("#0B0B0B"))
            expect(self.files["project/Main.dc.html"]).not_to(contain("#ffffff"))

        with it("places the explorer on its page and the prototype screen alone on its own page"):
            expect(self.canvas["boards"]["screens/explorer.dc.html"]["page"]).to(equal("screens"))
            expect(self.canvas["boards"]["screens/plan-catalog.dc.html"]["page"]).to(equal("screen-plan-catalog"))

        with it("draws the prototype screen inside the explorer for the scenario that shows it"):
            explorer = self.files["project/screens/explorer.dc.html"]
            expect(explorer).to(contain('<dc-import name="plan-catalog"'))
            expect(explorer).to(contain('go="{{goToStory}}"'))
            expect(explorer).to(contain('"p": "plan-catalog"'))

        with it("hands each screen the selected step, so the screen can play it"):
            expect(self.files["project/screens/explorer.dc.html"]).to(contain('step="{{stepText}}"'))

        with it("hands each screen the values of the outline row the reader picked, so the screen starts from them"):
            explorer = self.files["project/screens/explorer.dc.html"]
            expect((explorer.count('example="{{example}}"'), explorer.count("example: valuesOf(st.g, played) || {},"))).to(equal((1, 1)))

        with it("lists every example of a class in its box while the filter shows everything, not only the ones in scope"):
            explorer = self.files["project/screens/explorer.dc.html"]
            expect(explorer).to(contain("if (!scopedOnly) return { tables: this.exampleTables((examples[key] || []).filter(Boolean)), where: 'in every story'"))

        # Card 786ec81ea814: what the explorer does with these is run in Node by story_explorer_heavy_spec.
        with it("starts each class box filtered to what the reader picked, so a term clicked in a step shows its scenario's examples"):
            expect(self.files["project/screens/explorer.dc.html"]).to(contain("const scopedOnly = st.scopedOnly !== false;"))

        with it("gives each example cell the scenario its label opens and says which scenarios validate it"):
            expect(self.files["project/screens/explorer.dc.html"]).to(contain('data-scenario="{{cell.scenario}}" title="{{cell.title}}"'))

        with it("hands each screen the position of the selected step group, so a scenario with several actions shows each outcome"):
            expect(self.files["project/screens/explorer.dc.html"]).to(contain('step-index="{{stepIndex}}"'))

        with it("hands each screen the kind of the selected step group, so it types what the Customer enters on a When"):
            explorer = self.files["project/screens/explorer.dc.html"]
            expect((explorer.count('step-kind="{{stepKind}}"'), explorer.count("stepKind: scen.b ? '' : (step.k || '')"))).to(equal((1, 1)))

    with context("rendered from a story with no scenarios, on a screen that shows the story"):
        with before.each:
            screen = Screen("Credentials form", 2)
            screen.prototype = "credentials-form.dc.html"
            screen.show_story(linked(_PLAN_EPICS, "Create Credentials"))
            explorer = GraphCanvas.of(_story_map(), _ux_map(_catalog_screen(), screen)).files()["project/screens/explorer.dc.html"]
            self.story = _tree_of(explorer)[0]["e"][0]["s"][1]
            self.explorer = explorer

        with it("gives the story its screen, so the explorer opens the story on it"):
            expect((self.story["n"], self.story["c"], self.story["sp"])).to(equal(("Create Credentials", [], "credentials-form")))

        with it("shows the story's own screen when the story has no scenario to show"):
            expect(self.explorer).to(contain("{ n: '', p: S[st.g].sp || '', t: [{ x: '', i: [] }] }"))

    with context("rendered from a scenario with two actions, on a screen that names its story but no steps"):
        with before.each:
            story_map = _story_map()
            scenario = story_map.epics[0].epics[0].stories[0].scenarios[0]
            scenario.steps.append(Step("the catalog lists the plans", StepType.THEN, 3))
            scenario.steps.append(Step("the Customer picks Atlas", StepType.WHEN, 4))
            scenario.steps.append(Step("the cart holds Atlas", StepType.THEN, 5))
            screen = Screen("Plan catalog", 1)
            screen.prototype = "plan-catalog.dc.html"
            screen.show_story(linked(_PLAN_EPICS, "Choose Plan"))
            files = GraphCanvas.of(story_map, _ux_map(screen)).files()
            self.explorer = files["project/screens/explorer.dc.html"]

        with it("groups the Givens alone first, then each When with the Thens that answer it, as on a screen that carries the pairs"):
            groups = [
                "Given the Customer has no account",
                "When the Customer opens My Paradise\nThen the catalog lists the plans",
                "When the Customer picks Atlas\nThen the cart holds Atlas",
            ]
            expect(_groups_shown(self.explorer)).to(equal([{"x": group, "i": [], "k": kind} for group, kind in zip(groups, ("given", "when", "when"))]))

    with context("rendered from a scenario with two actions, on a screen whose interactions carry out both When→Then pairs"):
        with before.each:
            story_map = _story_map()
            scenario = story_map.epics[0].epics[0].stories[0].scenarios[0]
            scenario.steps.append(Step("the catalog lists the plans", StepType.THEN, 3))
            scenario.steps.append(Step("the Customer picks Atlas", StepType.WHEN, 4))
            scenario.steps.append(Step("the cart holds Atlas", StepType.THEN, 5))
            screen = _catalog_screen()
            screen.image = ""
            plans = "Choose Plan \u203a See the plan catalog"
            _carrying_out(screen, "open", plans, ("the Customer opens My Paradise", 2), [("the catalog lists the plans", 3)])
            _carrying_out(screen, "pick", plans, ("the Customer picks Atlas", 4), [("the cart holds Atlas", 5)])
            screen.show_story(linked(_PLAN_EPICS, "Choose Plan"))
            files = GraphCanvas.of(story_map, _ux_map(screen)).files()
            self.explorer = files["project/screens/explorer.dc.html"]

        with it("groups the Givens alone first, then one When→Then pair to a group, each ending on the pair's last Then"):
            groups = [
                "Given the Customer has no account",
                "When the Customer opens My Paradise\nThen the catalog lists the plans",
                "When the Customer picks Atlas\nThen the cart holds Atlas",
            ]
            expect(_groups_shown(self.explorer)).to(equal([{"x": group, "i": [], "k": kind} for group, kind in zip(groups, ("given", "when", "when"))]))

    with context("rendered from an epic that holds its stories directly, with no sub-epic"):
        with before.each:
            story_map = StoryMap()
            epic = Epic("Choose Lines", 1)
            epic.stories.append(Story("Add Line To Cart", 1))
            story_map.epics.append(epic)
            explorer = GraphCanvas.of(story_map, _ux_map()).files()["project/screens/explorer.dc.html"]
            self.tree = json.loads(explorer.split("tree() {\nreturn ", 1)[1].split(";\n}", 1)[0])

        with it("lists the stories under the epic itself, with no sub-epic named after it"):
            expect([(epic["n"], epic["e"], [story["n"] for story in epic["s"]]) for epic in self.tree]).to(equal([("Choose Lines", [], ["Add Line To Cart"])]))

    with context("rendered from a story map with an epic that holds no story, and an epic whose only sub-epic holds none"):
        with before.each:
            story_map = StoryMap()
            epic, empty, holding_empty = Epic("Choose Lines", 1), Epic("Pay For Lines", 2), Epic("Ship Lines", 3)
            epic.stories.append(Story("Add Line To Cart", 1))
            holding_empty.epics.append(Epic("Pick A Carrier", 1))
            story_map.epics.extend([epic, empty, holding_empty])
            explorer = GraphCanvas.of(story_map, _ux_map()).files()["project/screens/explorer.dc.html"]
            self.tree = json.loads(explorer.split("tree() {\nreturn ", 1)[1].split(";\n}", 1)[0])

        with it("lists only the epic that holds a story, so the explorer opens no epic with nothing under it"):
            expect([epic["n"] for epic in self.tree]).to(equal(["Choose Lines"]))

    with context("rendered from epics nested three deep"):
        with before.each:
            story_map = StoryMap()
            epic, sub_epic, inner = Epic("Onboard A Customer", 1), Epic("Choose Lines", 1), Epic("Pick Plans", 1)
            inner.stories.append(Story("Display Plans", 1))
            sub_epic.epics.append(inner)
            sub_epic.stories.append(Story("View Cart", 2))
            epic.epics.append(sub_epic)
            story_map.epics.append(epic)
            explorer = GraphCanvas.of(story_map, _ux_map()).files()["project/screens/explorer.dc.html"]
            self.tree = json.loads(explorer.split("tree() {\nreturn ", 1)[1].split(";\n}", 1)[0])

        with it("nests each epic under the one that holds it, as deep as the story map does"):
            inner = self.tree[0]["e"][0]["e"][0]
            expect((self.tree[0]["n"], self.tree[0]["e"][0]["n"], inner["n"], [story["n"] for story in inner["s"]])).to(
                equal(("Onboard A Customer", "Choose Lines", "Pick Plans", ["Display Plans"])))

        with it("keeps the stories an epic holds beside its sub-epics"):
            expect([story["n"] for story in self.tree[0]["e"][0]["s"]]).to(equal(["View Cart"]))

    with context("rendered from an outline whose steps name its Examples columns"):
        with it("writes each row's values by its name, in plain words, so a picked row can fill the steps"):
            explorer = GraphCanvas.of(_outline_map(), _ux_map()).files()["project/screens/explorer.dc.html"]
            tree = json.loads(explorer.split("tree() {\nreturn ", 1)[1].split(";\n}", 1)[0])
            expect(tree[0]["s"][0]["c"][0]["r"]).to(equal({
                "missing email": {"example": "missing email", "message": "email required"},
                "password missing letters": {"example": "password missing letters", "message": "password rule"},
            }))

    with context("rendered from a story map and its scenarios file"):
        with before.all:
            self.root = Path(tempfile.mkdtemp(prefix="cdd-story-canvas-"))
            for file, text in _STORY_FILES.items():
                (self.root / file).parent.mkdir(parents=True, exist_ok=True)
                (self.root / file).write_text(text, encoding="utf-8")
            graph = Graph()
            graph.load_working_copy(str(self.root), {"stories": str(self.root), "ux": str(self.root)}, force=True)
            self.explorer = GraphCanvas.of_graph(graph).files()["project/screens/explorer.dc.html"]
            self.tree = _tree_of(self.explorer)

        with after.all:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("gives each epic, story and scenario of the explorer its path on the story map, for its row to write"):
            story = self.tree[0]["s"][0]
            expect((self.tree[0]["a"], story["a"], [scenario["a"] for scenario in story["c"]])).to(equal(
                ("sell-books", "sell-books/browse-book-list",
                 ["sell-books/browse-book-list/list-every-book", "sell-books/browse-book-list/order-a-number-of-copies"])))

        with it("gives each step group the paths of the steps it shows, its scenario's path and its place there"):
            groups = self.tree[0]["s"][0]["c"][0]["t"]
            expect([path for group in groups for path in group["a"]]).to(equal(
                ["sell-books/browse-book-list/list-every-book/step-1", "sell-books/browse-book-list/list-every-book/step-2"]))

        with it("gives each outline row the path of its example"):
            expect(self.tree[0]["s"][0]["c"][1]["ri"]).to(equal(_EXAMPLE_PATHS))

        with it("writes at the end of each row the paths of the nodes it shows, for a comment on the row to carry"):
            expect(self.explorer).to(contain('<span class="sm-id">{{row.anchor}}</span>', "const ids = (a) =>"))

    with context("rendered from steps that mark their terms"):
        with before.each:
            story_map = _story_map()
            scenario = story_map.epics[0].epics[0].stories[0].scenarios[0]
            scenario.steps.append(Step("the ++[cart](../cart.md)++ holds **Line 1** · ++Atlas++", StepType.THEN, 3))
            self.explorer = GraphCanvas.of(story_map, _ux_map(_catalog_screen())).files()["project/screens/explorer.dc.html"]

        with it("writes each step in the explorer as plain words, without its term marks"):
            expect(self.explorer).to(contain("Then the cart holds Line 1 · Atlas"))
            expect(self.explorer).not_to(contain("++Atlas++"))
            expect(self.explorer).not_to(contain("**Line 1**"))

    with context("rendered from a step that links an example by its name"):
        with before.each:
            story_map = _story_map()
            scenario = story_map.epics[0].epics[0].stories[0].scenarios[0]
            scenario.steps.append(Step("the [cart](../cart.md) [two books](#sell-books/fill-cart/two-books) holds two lines", StepType.THEN, 3))
            self.explorer = GraphCanvas.of(story_map, _ux_map(_catalog_screen())).files()["project/screens/explorer.dc.html"]

        with it("quotes the example's name, so the step still reads as a sentence"):
            expect(self.explorer).to(contain("Then the cart ‘two books’ holds two lines"))

    with context("drawn from a knowledge graph whose steps link their domain terms to the domain model"):
        with before.all:
            self.project = LinkedTermsProject()
            self.drawn = self.project.canvas()
            self.explorer = self.drawn.files()["project/screens/explorer.dc.html"]
            self.story = _tree_of(self.explorer)[0]["e"][0]["s"][0]
            self.groups = self.story["c"][0]["t"]
            self.outline = self.story["c"][1]["t"]
            from cdd_guidance.practices.ux.model.claude_design.canvas_graph import facts_on_nodes

            script = self.drawn.files()["project/graph.js"]
            self.cards = facts_on_nodes(script, "card")
            self.examples = facts_on_nodes(script, "examples")

        with after.all:
            self.project.remove()

        with it("bakes no class cards or examples into the explorer page, which reads them from the canvas's graph"):
            expect(("classCards() {\nreturn {" in self.explorer, '<script src="../graph.js"></script>' in self.explorer)).to(equal((False, True)))

        with it("draws the story map from the graph's Stories nodes: each epic, sub-epic, story and scenario"):
            tree = _tree_of(self.explorer)[0]
            expect((tree["n"], tree["e"][0]["n"], self.story["n"], [scenario["n"] for scenario in self.story["c"]])).to(equal(
                ("Onboard A Customer", "Select Plan", "Choose Plan", ["See the plan catalog", OUTLINE, "Keep the carts"])))

        with it("shows each scenario on the screen its story is shown on, by the story's shownOn edge"):
            expect([scenario["p"] for scenario in self.story["c"]]).to(equal(["plan-catalog"] * 3))

        with it("places each scenario where its node is written, as an absolute path and line"):
            scenario = self.drawn.descendants.stories()[0].scenarios[0]
            expect(self.drawn.story_graph.place_of(scenario)).to(equal(f"{(self.project.root / SCENARIOS_FILE).as_posix()}:14"))

        with it("gives each line of a step group the terms its own step links, each with the key of the card its link names"):
            expect(self.groups[1]["l"][1:]).to(equal([[["cart", CART_CARD], ["line", LINE_CARD]], [["cart", LINE_CARD]], [["cart", CART_CARD]]]))

        with it("finds a linked term in a Given as well as a When or Then"):
            expect(self.groups[0]["l"][0]).to(equal([["cart", CART_CARD]]))

        with it("opens from a step that links cart to Line the class Line, though other steps link the word to Cart"):
            expect(self.groups[1]["l"][2]).to(equal([["cart", LINE_CARD]]))

        with it("gives a step a term for each word it links and for each class whose operation its realization invokes, and none for a word it only says"):
            expect((self.groups[1]["x"].split("\n")[0], self.groups[1]["l"][0])).to(equal((
                "When the Customer opens My Paradise to fill the Cart with a line", [["line", LINE_CARD], ["Cart", CART_CARD]])))

        with it("gives epics, stories and scenarios no terms"):
            expect(("l" in self.story, "l" in self.story["c"][0])).to(equal((False, False)))

        with it("writes each class card once, by its node's id, with the class's name as its title and stereotypes in guillemets"):
            expect({key: card["title"] for key, card in self.cards.items()}).to(equal({
                CART_CARD: "Cart «Aggregate Root» «Entity»",
                LINE_CARD: "Line «Entity»",
            }))

        with it("writes the card's language from the class's description"):
            expect(self.cards[CART_CARD]["language"]).to(equal(CART_LANGUAGE))

        with it("writes the card's members as one section for each concept they serve, each member's line with the lines set in under it, tabs as spaces"):
            expect(self.cards[CART_CARD]["sections"]).to(equal([{"n": "Lines", "m": [
                {"id": ADD_OPERATION, "x": "+ add(line)", "d": "    // the total grows by the line's price"},
                {"id": LINES_PROPERTY, "x": "+ << composition >> lines: Line[]", "d": "", "l": [["Line", LINE_CARD]]},
            ]}]))

        with it("links a class only from the member whose own type edge names it, never from what the card's text only says"):
            expect(("links" in self.cards[CART_CARD], [member.get("l") for member in self.cards[CART_CARD]["sections"][0]["m"]])).to(equal((False, [None, [["Line", LINE_CARD]]])))

        # Card 786ec81ea814: each row is labelled by its rationale, else its name, beside its other columns, and names the
        # scenarios that validate it, those whose steps link it, in the story's order.
        with it("writes the examples that demonstrate each class, each row titled by the story its table is in, its columns but the one naming it, values, name, label and the scenarios that validate it"):
            expect(self.examples[CART_CARD][:2]).to(equal([
                {"t": "Choose Plan", "c": ["cart", "lines"], "v": ["cart", "none"], "n": "empty cart", "r": "empty cart",
                 "s": [f"{_CHOOSE_PLAN_PATH}/see-the-plan-catalog", f"{_CHOOSE_PLAN_PATH}/keep-the-carts"]},
                {"t": "Choose Plan", "c": ["cart", "lines"], "v": ["cart", "Line 1 - Atlas"], "n": "one Atlas line", "r": "one Atlas line",
                 "s": [f"{_CHOOSE_PLAN_PATH}/keep-the-carts"]},
            ]))

        with it("gives a step group the example rows its steps observe, by their class and their places among its rows"):
            expect(self.groups[1]["e"]).to(equal({CART_CARD: [0]}))

        with it("gives a step group that observes no example row none"):
            expect("e" in self.groups[0]).to(equal(False))

        with it("adds an outline's rows to the examples of the class its table's first column links, titled by the outline"):
            expect([(row["t"], row["n"]) for row in self.examples[CART_CARD][2:]]).to(equal([(OUTLINE, "one line"), (OUTLINE, "two lines")]))

        with it("writes an outline's row in the columns its table writes but the one naming it, labelled by its name, validated by the outline"):
            expect(self.examples[CART_CARD][2]).to(equal({"t": OUTLINE, "c": ["cart", "lines"], "v": ["cart", "Line 1"], "n": "one line", "r": "one line",
                                                          "s": [f"{_CHOOSE_PLAN_PATH}/pick-a-cart"], "h": [CART_CARD]}))

        with it("gives that outline's step group its rows for the class it links"):
            expect(self.outline[0]["e"]).to(equal({CART_CARD: [2, 3]}))

        with it("gives the outline each of its rows' place among the examples of each class it links, by the row's name"):
            expect(self.story["c"][1]["o"]).to(equal({"one line": {CART_CARD: 2}, "two lines": {CART_CARD: 3}}))

        with it("gives a group whose steps are realized each step's realization, line for line, so each step's row shows its own"):
            expect((self.groups[0]["z"], self.groups[1]["z"])).to(equal((
                ["Cart.create()"], ["Catalog.open()\n  -> Plan.list()\n  -> Cart.add(line)", "", "", ""])))

        with it("gives a group whose steps have no realization none"):
            expect("z" in self.outline[0]).to(equal(False))

        with context("with a step whose realization invokes an operation of a class it links no term to, Cart.add on the When that links line"):
            with it("names the class that holds the operation by its name on the step that invokes it, opening its card"):
                expect(self.groups[1]["l"][0][-1]).to(equal(["Cart", CART_CARD]))

            with it("gives the step's group the members its steps invoke, by their node ids"):
                expect(self.groups[1]["u"]).to(equal([ADD_OPERATION]))

        with it("gives a group whose steps invoke and read no member none"):
            expect("u" in self.groups[0]).to(equal(False))

    with context("drawn as the explorer's page"):
        with before.each:
            self.page = self.files["project/screens/explorer.dc.html"]

        with it("draws each row as a block that acts as a button, so a term's click inside it reaches the row"):
            expect(self.page).to(contain('<div role="button" tabindex="0" class="{{row.cls}}" onClick="{{row.pick}}">'))
            expect(self.page).not_to(contain('<button type="button" class="{{row.cls}}"'))

        with it("draws each linked term as a span naming its card"):
            expect(self.page).to(contain('<span class="sm-term" data-card="{{part.card}}">{{part.text}}</span>'))

        with it("docks the class boxes below the screen and the story tree, never among the stories"):
            panel_end = self.page.index('aria-label="Show the story map"')
            expect(panel_end < self.page.index('class="sm-card-divider"') < self.page.index('class="sm-dock sm-panel"')).to(be(True))

        with it("lays the boxes side by side, each as wide as a card, scrolling inside the dock so none goes past its right edge"):
            expect(self.page).to(contain(".sm-dock{flex:0 0 auto;display:flex;gap:8px;box-sizing:border-box;padding:0 8px 8px;overflow-x:auto"))
            expect(self.page).to(contain(".sm-box{display:flex;height:100%;flex-grow:0;flex-shrink:0}"))

        with it("gives each box its Language, Examples and Model sections, in that order"):
            sections = [self.page.index(f'data-card="{part} {{{{box.key}}}}"') for part in ("language", "examples", "model")]
            expect(sections).to(equal(sorted(sections)))

        with it("folds each section from its heading, which shows whether it is folded"):
            expect(self.page).to(contain('<div class="sm-card-section" role="button" title="Fold or unfold this section" data-card="model {{box.key}}"><span class="sm-fold">{{box.modelMark}}</span>Model</div>'))
            expect(self.page).to(contain('<sc-if value="{{box.modelOpen}}" hint-placeholder-val="{{ true }}">'))

        with it("puts a handle on each box's right-hand edge that drags its width"):
            expect(self.page).to(contain('<div class="sm-box-resize" role="separator" aria-orientation="vertical" title="Drag to widen or narrow this box" data-card="{{box.key}}" onPointerDown="{{box.startResize}}"></div>'))

        with it("closes a box with its ×, which names the box"):
            expect(self.page).to(contain('aria-label="Close the class box" data-card="{{box.key}}">×</span>'))

        with it("draws each concept of a box's model under a heading that folds it"):
            expect(self.page).to(contain('<div class="sm-concept sm-fold-line" role="button" title="Fold or unfold this concept" data-card="{{concept.fold}}"><span class="sm-fold">{{concept.mark}}</span>{{concept.name}}</div>'))

        with it("draws each member with a mark that folds the lines set in under it"):
            expect(self.page).to(contain('<div class="sm-member sm-fold-line" role="button" title="Fold or unfold this member" data-card="{{member.fold}}">'))

        with it("draws the classes a box names as terms that open their boxes"):
            expect(self.page).to(contain('<sc-for list="{{member.parts}}" as="part"'))

        with it("puts a divider above the dock that drags to resize it"):
            expect(self.page).to(contain('<div class="sm-card-divider" role="separator" aria-orientation="horizontal" title="Drag to resize" onPointerDown="{{startDockResize}}"></div>'))
            expect(self.page).to(contain(".sm-card-divider{flex:0 0 auto;height:10px;cursor:row-resize"))

        with it("shows a realization toggle under a step group that has one"):
            expect(self.page).to(contain('<sc-if value="{{row.hasRealization}}" hint-placeholder-val="{{ false }}"><span class="sm-real-toggle"'))

    with context("rendered from a story with no screens"):
        with it("gives that story no thumbnail"):
            expect(self.files["project/Main.dc.html"]).not_to(contain("story=Create%20Credentials"))

    with context("rendered with two screens of the same name, only one of them showing the story"):
        with before.all:
            shown, other = Screen("Plan catalog", 1), Screen("Plan catalog", 2)
            shown.slug, other.slug = "shown-catalog", "other-catalog"
            shown.show_story(linked(_PLAN_EPICS, "Choose Plan"))
            self.same_named = GraphCanvas.of(_story_map(), _ux_map(shown, other)).canvas()

        with it("shows the story on the screen its shownOn edge reaches, by that screen's node, never by its name"):
            story = next(story for story in self.same_named.descendants.stories() if story.name == "Choose Plan")
            expect([screen.slug for screen in self.same_named.shown_on(story)]).to(equal(["shown-catalog"]))

    with context("rendered with two screens whose prototypes share a file name in different folders"):
        with before.all:
            catalog, archived = Screen("Plan catalog", 1), Screen("Archived catalog", 2)
            catalog.prototype, archived.prototype = "screens/plan-catalog.dc.html", "screens/archive/plan-catalog.dc.html"
            catalog.show_story(linked(_PLAN_EPICS, "Choose Plan"))
            archived.show_story(linked(_PLAN_EPICS, "Create Credentials"))
            self.prototyped = GraphCanvas.of(_story_map(), _ux_map(catalog, archived)).canvas()

        with it("gives an artboard's story panel the stories of the screen whose whole prototype path is the artboard"):
            stories = self.prototyped._stories_shown_on("screens/plan-catalog.dc.html")
            expect([story.name for story in stories]).to(equal(["Choose Plan"]))

    with context("rendered with more screens than Claude Design keeps pages for"):
        with before.all:
            screens = []
            for number in range(45):
                screen = Screen(f"Screen {number}", number + 1)
                screen.prototype = f"screens/screen-{number}.dc.html"
                screen.show_story(linked(_PLAN_EPICS, "Choose Plan"))
                screens.append(screen)
            files = GraphCanvas.of(_story_map(), _ux_map(*screens)).files()
            self.canvas = json.loads(files["project/canvas.json"])

        with it("keeps within the 40 pages a canvas holds"):
            expect(len(self.canvas["pages"]) <= 40).to(be(True))

        with it("puts every board on a page the canvas has, so none falls back onto the story map"):
            pages = {page["id"] for page in self.canvas["pages"]}
            expect([name for name, board in self.canvas["boards"].items() if board["page"] not in pages]).to(equal([]))

        with it("lays the boards that share a page side by side, none covering another"):
            boards = list(self.canvas["boards"].values())
            covering = [(a["title"], b["title"]) for i, a in enumerate(boards) for b in boards[i + 1:]
                        if a["page"] == b["page"] and a["x"] < b["x"] + b["w"] and b["x"] < a["x"] + a["w"] and a["y"] < b["y"] + b["h"] and b["y"] < a["y"] + a["h"]]
            expect(covering).to(equal([]))

    with context("rendered into a project whose prototype screen loads its design system's scripts"):
        with before.each:
            workspace = Path(tempfile.mkdtemp(prefix="cdd-story-canvas-"))
            screens = workspace / "project" / "screens"
            screens.mkdir(parents=True)
            (screens / "plan-catalog.dc.html").write_text(
                '<script src="./support.js"></script>\n<link rel="stylesheet" href="../ds/app/tokens.css">\n'
                '<script src="../ds/app/bundle.js"></script>\n<script src="../flow.js"></script>',
                encoding="utf-8",
            )
            screen = _catalog_screen()
            screen.prototype = "screens/plan-catalog.dc.html"
            files = GraphCanvas.of(_story_map(), _ux_map(screen)).files(workspace)
            self.explorer = files["project/screens/explorer.dc.html"]

        with it("loads the scripts the screen loads, so the screen's components draw inside the explorer"):
            expect(self.explorer).to(contain('<script src="../ds/app/bundle.js"></script>'))
            expect(self.explorer).to(contain('<script src="../flow.js"></script>'))

        with it("keeps the screen's stylesheets"):
            expect(self.explorer).to(contain('<link rel="stylesheet" href="../ds/app/tokens.css">'))

    with context("rendered into a project whose story screen is a phone screen"):
        with before.all:
            self.workspace = Path(tempfile.mkdtemp(prefix="cdd-story-canvas-size-"))
            screens = self.workspace / "project" / "screens"
            screens.mkdir(parents=True)
            phone = StoryScreen(title="Plan catalog", story="Choose Plan", markup=WrittenMarkup(head="", body="<main></main>"),
                                positions={"sc-catlog": [{}]}, width=390, height=844)
            (screens / "plan-catalog.dc.html").write_text(phone.html, encoding="utf-8")
            screen = _catalog_screen()
            screen.prototype = "screens/plan-catalog.dc.html"
            files = GraphCanvas.of(_story_map(), _ux_map(screen)).files(self.workspace)
            self.sized_canvas = json.loads(files["project/canvas.json"])
            self.sized_explorer = files["project/screens/explorer.dc.html"]

        with after.all:
            shutil.rmtree(self.workspace, ignore_errors=True)

        with it("sizes the screen's own board to the screen, not to a desktop"):
            board = self.sized_canvas["boards"]["screens/plan-catalog.dc.html"]
            expect((board["w"], board["h"])).to(equal((390, 844)))

        with it("imports the screen across the pane's width, so the screen's own frame centres itself in it"):
            expect(self.sized_explorer).to(contain('hint-size="390px,844px" style="display: block; width: 100%"></dc-import>'))

        with it("draws the screen on the explorer's dark background, not white"):
            expect(self.sized_explorer).to(contain("height: 100%; background: #0B0B0B; overflow: auto"))

    with context("rendered with a screen that names a scenario, and a story whose screen names only the story"):
        with before.all:
            select_plan = Screen("Select plan", 2)
            select_plan.prototype = "select-plan.dc.html"
            select_plan.show_scenario(linked(_PLAN_EPICS, "Choose Plan \u203a Pick from the cart"))
            credentials = Screen("Create account", 3)
            credentials.prototype = "create-credentials.dc.html"
            credentials.show_story(linked(_PLAN_EPICS, "Create Credentials"))
            story_map = _story_map()
            choose_plan = story_map.epics[0].epics[0].stories[0]
            from_cart = Scenario("Pick from the cart", 2)
            from_cart.steps.append(Step("the cart has no plan", StepType.GIVEN, 1))
            choose_plan.scenarios.append(from_cart)
            create = story_map.epics[0].epics[0].stories[1]
            display = Scenario("Display Create Account", 1)
            display.steps.append(Step("the User opens sign-up", StepType.WHEN, 1))
            create.scenarios.append(display)
            refused = Scenario("Email already registered", 2)
            refused.steps.append(Step("an account exists", StepType.GIVEN, 1))
            refused.steps.append(Step("the User signs up with that email", StepType.WHEN, 2))
            refused.steps.append(Step("the sign-up is refused", StepType.THEN, 3))
            create.scenarios.append(refused)
            shot = Screen("an account exists", 4)
            shot.image = "shots/email-already-registered.png"
            _carrying_out(shot, "sign up", "Create Credentials › Email already registered",
                          ("the User signs up with that email", 2), [("the sign-up is refused", 3)])
            files = GraphCanvas.of(story_map, _ux_map(_catalog_screen(), select_plan, credentials, shot)).files()
            self.explorer = files["project/screens/explorer.dc.html"]

        with it("shows a scenario whose steps show no screen on its own shownOn screen"):
            expect(_scenario_shown(self.explorer, "Pick from the cart")).to(equal((False, "select-plan")))

        with it("shows a scenario with no screen of its own on its story's screen"):
            expect(_scenario_shown(self.explorer, "Display Create Account")).to(equal((False, "create-credentials")))

        with it("shows a scenario whose steps have only a screenshot on its story's screen, not the screenshot"):
            expect(_scenario_shown(self.explorer, "Email already registered")).to(equal((False, "create-credentials")))

    with context("rendered with the story code's locations"):
        with before.each:
            sources = {"Choose Plan": "tests/select_plan.story.shared.ts:69",
                       "Choose Plan \u203a See the plan catalog": "tests/select_plan.story.shared.ts:73"}
            files = GraphCanvas.of(_story_map(), _ux_map(_catalog_screen())).files(sources=sources)
            self.explorer = files["project/screens/explorer.dc.html"]

        with it("gives the explorer each story's and scenario's location, for the copy-to-open request"):
            story = _tree_of(self.explorer)[0]["e"][0]["s"][0]
            expect((story["n"], story["f"])).to(equal(("Choose Plan", "tests/select_plan.story.shared.ts:69")))
            expect(self.explorer).to(contain('"f": "tests/select_plan.story.shared.ts:73"'))

    with context("rendered with a screen that serves a story"):
        with before.each:
            screen = _catalog_screen()
            screen.show_story(linked(_PLAN_EPICS, "Choose Plan"))
            files = GraphCanvas.of(_story_map(), _ux_map(screen)).files()
            self.canvas = json.loads(files["project/canvas.json"])
            self.panel = files["project/context/plan-catalog.dc.html"]

        with it("puts a read-only story panel beside the screen on its page"):
            board = self.canvas["boards"]["context/plan-catalog.dc.html"]
            expect(board["page"]).to(equal("screen-plan-catalog"))
            expect(board["x"]).to(equal(1680))
            expect("is_interactive" in board).to(equal(False))

        with it("opens the screen's story to its scenarios and steps, and greys the rest"):
            expect(self.panel).to(contain('<div class="cx-story cx-on">Choose Plan</div>'))
            expect(self.panel).to(contain('<div class="cx-scenario">See the plan catalog</div>'))
            expect(self.panel).to(contain('<div class="cx-story">Create Credentials</div>'))

    with context("rendered with a screen that serves only a scenario of a story"):
        with before.each:
            screen = Screen("Select plan", 1)
            screen.image = "shots/select-plan.png"
            screen.prototype = "select-plan.dc.html"
            screen.show_scenario(linked(_PLAN_EPICS, "Choose Plan › See the plan catalog"))
            files = GraphCanvas.of(_story_map(), _ux_map(screen)).files()
            self.files = files

        with it("puts the story panel beside the screen, opened to the scenario's story"):
            expect(self.files.get("project/context/select-plan.dc.html", "")).to(contain('<div class="cx-story cx-on">Choose Plan</div>'))

        with it("gives the story a thumbnail of the screen, opening the explorer at the scenario's first step"):
            expect(self.files["project/Main.dc.html"]).to(contain('aria-label="See the plan catalog › the Customer has no account"'))

    with context("rendered with a story whose name holds double braces"):
        with before.all:
            story_map = _story_map()
            story_map.epics[0].epics[0].stories[0].name = "Show {{Product}}"
            screen = Screen("Plan catalog", 1)
            screen.prototype = "plan-catalog.dc.html"
            screen.show_story(linked(_PLAN_EPICS, "Show {{Product}}"))
            self.braced = GraphCanvas.of(story_map, _ux_map(screen)).files()

        with it("draws the story's card with the braces kept apart, so the template shows them as written"):
            expect(self.braced["project/Main.dc.html"]).to(contain("<span>Show {<template></template>{Product}}</span>"))

        with it("draws the story in its screen's panel the same way"):
            expect(self.braced["project/context/plan-catalog.dc.html"]).to(contain('<div class="cx-story cx-on">Show {<template></template>{Product}}</div>'))
