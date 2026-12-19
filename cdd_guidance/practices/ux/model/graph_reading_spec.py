"""How UX reads the files of a UX map into its graph: a node for each screen, region, control, interaction, and
transition, with edges to the stories a screen shows and the domain terms it names."""

import json
from collections import Counter
import sys
from pathlib import Path
from unittest.mock import patch

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_below_or_equal, contain, equal, expect  # noqa: E402
from mamba import before, context, description, it  # noqa: E402

from harness.annotations.name import Name  # noqa: E402
from harness.graph.graph import Graph  # noqa: E402

import cdd_guidance.practices  # noqa: E402, F401
from cdd_guidance.practices.ux.rules import BY_SLUG  # noqa: E402
from cdd_guidance.practices.ux.model.shown_places import ShownPlaces  # noqa: E402
from cdd_guidance.practices.ux.model.story_link import PAIRED_ON, PairFit  # noqa: E402
from cdd_guidance.practices.ux.model.graph_reading import LINKS_WITHOUT_PATH_FACT, UNREACHED_LINKS_FACT, _ServedStoryLinks  # noqa: E402
from cdd_guidance.practices.ux.model.json import every_node_tool_fixture as tool_shop  # noqa: E402
from harness.graph import node_links  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

_STORY_MAP = (
    "# (E) Sell Books\n## (E) Browse Books\n"
    "### (S) Customer --> Browse Book List\n### (S) Customer --> View Book\n"
)

_DOMAIN_MODEL = (
    "# Domain Model — Bookshop\n\n## Catalog | custom\n\n### Book\n\n"
    "#### Book <<Aggregate Root>> <<Entity>>\n\n------\n+ title: str\n----\n+ rename(title: str): Book\n"
)

_STORY_FILE = "story_tests/sell-books/browse-books/browse_books_story.test.md"
# Each association as a mockup writes it: a markdown link to the path of the story, scenario or step it names.
_BROWSE = "sell-books/browse-books/browse-book-list"
_STORY_LINK = f"[Browse Book List](#{_BROWSE})"
_SCENARIO_LINK = f"[Browse Book List › List every book](#{_BROWSE}/list-every-book)"
_STEP_LINK = f"[Browse Book List › List every book › every book is listed](#{_BROWSE}/list-every-book/step-3)"
# The scenario's When and the Then that answers it, which the interaction "open" carries out together.
_GIVEN_LINK = f"[Browse Book List › List every book › a Customer](#{_BROWSE}/list-every-book/step-1)"
_WHEN_LINK = f"[Browse Book List › List every book › the Customer opens the book list](#{_BROWSE}/list-every-book/step-2)"
_OPEN_PAIR = {"when": _WHEN_LINK, "thens": [_STEP_LINK]}
# The same scenario's name with a path under a story the map does not hold, and with the path of another scenario.
_LINK_TO_NO_FILE = "[Browse Book List › List every book](#sell-books/browse-books/none/list-every-book)"
_LINK_TO_NO_HEADING = f"[Browse Book List › List every book](#{_BROWSE}/list-no-book)"
# A step link whose place is past its scenario's last step: the read stops on it, naming where it is written, so it is
# fixed there; the person: "you don't drop, you raise an error".
_STEP_PAST_END = f"[Browse Book List › List every book › a step past its end](#{_BROWSE}/list-every-book/step-9)"
# A link to a story as a map wrote one before links named a path: to the heading of the story in the story map.
_LINK_WITHOUT_PATH = "[View Book](.context/story-map.md#s-customer----view-book)"
# The same story and scenario, linked from another screen.
_LINK_FROM_PROJECT = _STORY_LINK
_SCENARIO_FROM_PROJECT = _SCENARIO_LINK
# A story the story map holds, and a story the story map does not hold.
_VIEW_BOOK = "[View Book](#sell-books/browse-books/view-book)"
_WISH_FOR_BOOK = "[Wish For Book](#sell-books/browse-books/wish-for-book)"
# A domain term as a mockup writes it: a link to the class's heading in the domain model.
_BOOK_TERM = "[Book](../.context/domain-model.md#book-aggregate-root-entity)"
# The property a Story Demo control shows, as a mockup writes it: a link to its class's heading, the term its name.
_BOOK_TITLE = "[title](../.context/domain-model.md#book-aggregate-root-entity)"

_UX_MAP = {
    "name": "Bookshop",
    "scope": "Browse Books",
    "context": {"notes": ["A Customer reaches the Cart from every screen."], "invariants": []},
    "screens": [
        {
            "name": "Book List",
            "layout": "list",
            "shows": [_STORY_LINK],
            "domain_terms": [_BOOK_TERM],
            "regions": [
                {
                    "name": "Books",
                    "area": "body",
                    "controls": [
                        {
                            "name": "Open book",
                            "control_type": "button",
                            "label": "Open",
                            "shows": [_STORY_LINK],
                            "shows_scenarios": [_SCENARIO_LINK, _LINK_TO_NO_FILE, _LINK_TO_NO_HEADING],
                            "interactions": [{"name": "open", "trigger": "click", "effect": "shows the book", "destination": {"path": "book-details"}, "pair": _OPEN_PAIR}],
                        },
                        {
                            "name": "Titles",
                            "type": "StoryDemoControl",
                            "control_type": "bound-list",
                            "bound_field": "book.title",
                            "bound_property": _BOOK_TITLE,
                            "interactions": [{"name": "list titles", "pair": _OPEN_PAIR}],
                        },
                    ],
                }
            ],
        },
        {"name": "Home", "layout": "stack", "shows": [_VIEW_BOOK, _WISH_FOR_BOOK], "domain_terms": ["Book"], "regions": []},
        {"name": "Book Details", "layout": "stack", "shows": [_LINK_FROM_PROJECT], "shows_scenarios": [_SCENARIO_FROM_PROJECT], "regions": []},
    ],
    "transitions": [{"name": "Open book", "from_screen": {"path": "book-list"}, "to_screen": {"path": "book-details"}, "trigger": "Open book", "nav_type": "action"}],
    "content_types": [{"name": "Book Card", "hierarchy": "Book List > Book"}],
    "nav_components": [{"name": "Main Nav", "ux_type": "top nav", "destinations": [{"path": "book-list"}]}],
}

_IA_DRAWING = (
    '<mxfile host="drawio-ux"><diagram id="site-map" name="Site Map"><mxGraphModel><root>\n'
    '<mxCell id="0"/><mxCell id="1" parent="0"/>\n'
    '<mxCell id="2" value="Cart" style="rounded=1;" vertex="1" parent="1"><mxGeometry x="40" y="40" width="200" height="48" as="geometry"/></mxCell>\n'
    "</root></mxGraphModel></diagram></mxfile>\n"
)

_STORY_MAP_DRAWING = (
    '<mxfile host="app.diagrams.net"><diagram id="map" name="Story Map"><mxGraphModel><root>\n'
    '<mxCell id="0"/><mxCell id="1" parent="0"/>\n'
    '<mxCell id="2" value="Sell Books" style="rounded=1;" vertex="1" parent="1"><mxGeometry x="40" y="40" width="200" height="48" as="geometry"/></mxCell>\n'
    "</root></mxGraphModel></diagram></mxfile>\n"
)

_SCENARIOS = (
    "# Sub-epic: Browse Books\n\n## Story: Browse Book List\n\n#### Scenario: List every book\n\n"
    "*Given* a Customer\n*When* the Customer opens the book list\n*Then* every book is listed\n"
)

# A mockup's board: the screen Book List, whose region Books holds the control Search, which serves a scenario.
_MOCKUP_BOARD = json.dumps({
    "v": 1, "title": "Browse Books", "order": ["screen.a", "region.body.b", "control.c"],
    "elements": {
        "screen.a": {"type": "container", "text": "Book List", "x": 0, "y": 0, "w": 400, "h": 400},
        "region.body.b": {"type": "container", "text": "Books", "x": 20, "y": 60, "w": 360, "h": 300},
        "control.c": {"type": "shape", "text": f"**Search**\n*text*\nScenarios: {_SCENARIO_LINK}", "x": 40, "y": 120, "w": 300, "h": 80},
    },
}, indent=1)
_BOARD_FILE = "bookshop/browse-books.whiteboard"
# The same board as the mockup fidelity saves it, in the epic's .context, its links still written from the epic's folder.
_SAVED_BOARD_FILE = "bookshop/.context/browse-books.whiteboard"

_BOOK_CODE = "class Book:\n    @property\n    def title(self) -> str:\n        return self._title\n"

_FILES = {
    ".context/story-map.md": _STORY_MAP,
    "story_tests/sell-books/browse-books/browse_books_story.test.md": _SCENARIOS,
    "src/book.py": _BOOK_CODE,
    ".context/domain-model.md": _DOMAIN_MODEL,
    "bookshop/ux-map.json": json.dumps(_UX_MAP, indent=2) + "\n",
    "bookshop/.context/information-architecture.drawio": _IA_DRAWING,
    "bookshop/.context/ux-context.md": "# UX context\n\nScope: Browse Books\n\n## Notes\n- Deferred epic: Review Books.\n",
    "bookshop/.context/story-map.drawio": _STORY_MAP_DRAWING,
    "bookshop/package.json": '{"name": "bookshop"}\n',
    _BOARD_FILE: _MOCKUP_BOARD,
    _SAVED_BOARD_FILE: _MOCKUP_BOARD,
}
_MAP_FILE = "bookshop/ux-map.json"
# A map whose screen opens at its own state, and whose interaction, set off on the screen by no control, keeps a state
# of its own while its When→Then pair runs.
_STATES_FILE = "shelf/ux.json"
# A whole map kept as the graph's slice, in a folder of its own.
_SLICED_FILE = "sliced/ux.json"
_OPENS_LIST = f"[Browse Book List › List every book › the Customer opens the book list](#{_BROWSE}/list-every-book/step-2)"
_STATES_MAP = {
    "name": "Shelf",
    "screens": [{
        "name": "Book Shelf",
        "shows": [_STORY_LINK],
        "state": {"page": "shelf"},
        "interactions": [{"name": "open the list", "pair": {"when": _OPENS_LIST, "thens": [_STEP_LINK]},
                          "state": {"page": "list", "sheetOpen": True}}],
        "regions": [],
    }],
}
# Maps whose one interaction writes a pair that is no When→Then pair: a Then as the When, a Given as a Then, a step
# past its scenario's end; and a map whose screen links a step past its scenario's end.
_UNPAIRED_FILE = "unpaired/ux.json"


def _map_pairing(pair: dict) -> dict:
    return {"name": "Unpaired", "screens": [{"name": "Shelf", "regions": [{"name": "Books", "controls": [
        {"name": "Open", "control_type": "button", "interactions": [{"name": "paired", "pair": pair}]}]}]}]}
# Files named or marked as a UX map that are no map after all: a drawing that is not XML, a page whose map is not JSON,
# a JSON map that is not JSON, and one whose navigation goes to a screen it lacks.
_NOT_MAPS = {
    "broken/.context/information-architecture.drawio": '<mxfile host="drawio-ux"><diagram name="Site Map">',
    "broken/mockup.html": "<html><!-- ux-map-json: {not json --></html>",
    "broken/ux-map.json": "{not json",
    "broken/ux.json": json.dumps({"name": "Lost", "screens": [], "nav_components": [{"name": "Top", "destinations": [{"name": "Nowhere"}]}]}),
}
# Maps whose links name no path, a story by its key alone and a scenario linked to its file: each is read, and the links
# kept as written for shown-links-name-a-node to report (card 24442dc53aa9), as a refused read hid them from every rule.
_HEADLESS_LINK = f"[Browse Book List › List every book](../{_STORY_FILE})"
_PATHLESS_MAPS = {
    "keyed/ux.json": json.dumps({"name": "Keyed", "screens": [{"name": "Shelf", "shows": ["Browse Book List"]}]}),
    "headless/ux.json": json.dumps({"name": "Headless", "screens": [{"name": "Shelf", "shows_scenarios": [_HEADLESS_LINK]}]}),
}


def _broken(pair: dict) -> str:
    """Why the one interaction of a map pairing pair carries out no whole When→Then pair, as the read keeps it."""
    shop = _paired(pair)
    return shop.node("Interaction", "paired", _UNPAIRED_FILE).get_fact("step_pair_broken")


def _paired(pair: dict) -> "Bookshop":
    return Bookshop(("ux", "stories"), {_UNPAIRED_FILE: json.dumps(_map_pairing(pair), indent=2) + "\n"})


class Bookshop:
    """The bookshop project in a folder of its own, read into one graph by the practices named."""

    def __init__(self, practices: tuple[str, ...], more_files: dict[str, str] | None = None) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        for relative, text in {**_FILES, **(more_files or {})}.items():
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), list(practices), ["."])
        self.ux = self.graph.practices.named("ux").reading.in_graph

    def names(self, node_type: str, file: str = _MAP_FILE) -> list[str]:
        return [node.name for node in self.ux.nodes(node_type) if node.source.file == file]

    def node(self, node_type: str, name: str, file: str = _MAP_FILE):
        return next(node for node in self.ux.nodes(node_type) if node.name == name and node.source.file == file)

    def linked(self, kind: str, node) -> list[tuple[str, str]]:
        """The type and name of each node an edge of kind leads to from node."""
        return [(edge.child.type, edge.child.name) for edge in self.graph.edges.from_parent(kind, node)]

    def pairs_linked(self, file: str, text: str) -> list[str]:
        """The When of each interaction whose pair a refresh of file, written as text, checks and links again."""
        (self.root / file).write_text(text, encoding="utf-8")
        checked, whole = [], PairFit.why_not

        def why_not(fit: PairFit, when, thens) -> str:
            checked.append(when.name)
            return whole(fit, when, thens)

        with patch.object(PairFit, "why_not", why_not):
            self.graph.refresh([file])
        return checked

    def hits(self, slug: str) -> list[str]:
        self.ux.rule_run.check()
        return [
            violation.message
            for node in self.ux.nodes()
            for violation in getattr(node.rules.entries.get(slug), "violations", [])
        ]


_CONFIG_FILE = ".context/config.json"
# A project that reads the information architecture from its Claude artifact: a format each UX fidelity draws with an
# adapter of its own, the whiteboard at ia (CDR 0006).
_IA_IN_CLAUDE_ARTIFACT = json.dumps({"formats": {"ux.ia": {"current": "diagram", "diagram": ["claude_artifact"]}}})

with description("a UX map read into the graph") as self:
    with context("from a project whose information architecture is read from its Claude artifact"):
        with it("should read the project without refusing the format its fidelities draw with adapters of their own"):
            shop = Bookshop(("ux",), {_CONFIG_FILE: _IA_IN_CLAUDE_ARTIFACT})
            expect([node.source.file for node in shop.ux.nodes("UxMap")]).to(contain(_MAP_FILE))

    with context("from a project that holds the map as JSON, its drawing, and its UX context"):
        with before.all:
            self.shop = Bookshop(("ux",))

        with it("should hold a map from the UX map alone, the current format of UX's map fidelities"):
            expect(sorted(node.source.file for node in self.shop.ux.nodes("UxMap"))).to(equal([_MAP_FILE]))

        with it("should read no node from a board, a drawing or the UX context, each a render format"):
            files = {node.source.file for node in self.shop.ux.nodes()}
            expect(files & {_BOARD_FILE, _SAVED_BOARD_FILE, "bookshop/.context/information-architecture.drawio", "bookshop/.context/ux-context.md"}).to(equal(set()))

        with it("should keep what a control serves as the file writes it"):
            expect(self.shop.node("Control", "Open book").get_fact("shows_scenarios")).to(equal([_SCENARIO_LINK, _LINK_TO_NO_FILE, _LINK_TO_NO_HEADING]))

        with it("should join a control to no scenario while the graph reads no Stories"):
            expect(self.shop.linked("shows_scenarios", self.shop.node("Control", "Open book"))).to(equal([]))

        with it("should read no map from a drawing or a JSON file of another kind"):
            files = {node.source.file for node in self.shop.ux.nodes()}
            expect(files & {"bookshop/.context/story-map.drawio", "bookshop/package.json"}).to(equal(set()))

        with it("should hold each screen of the map"):
            expect(self.shop.names("Screen")).to(equal(["Book List", "Home", "Book Details"]))

        with it("should hold each region, control, and interaction under its screen"):
            expect((self.shop.names("Region"), self.shop.names("Control"), self.shop.names("StoryDemoControl"), self.shop.names("Interaction"))).to(
                equal((["Books"], ["Open book"], ["Titles"], ["open", "list titles"]))
            )

        with it("should hold each transition, content type, and nav component of the map"):
            expect((self.shop.names("Transition"), self.shop.names("ContentType"), self.shop.names("NavComponent"))).to(
                equal((["Open book"], ["Book Card"], ["Main Nav"]))
            )

        with it("should hang each map under the practice"):
            expect(self.shop.linked("owns", self.shop.ux.root)).to(contain(("UxMap", "Bookshop")))

        with it("should hang a region under its screen and a control under its region"):
            screen, region = self.shop.node("Screen", "Book List"), self.shop.node("Region", "Books")
            expect((self.shop.linked("regions", screen), self.shop.linked("controls", region))).to(
                equal(([("Region", "Books")], [("Control", "Open book"), ("StoryDemoControl", "Titles")]))
            )

        with it("should join a transition to the screens it goes from and to"):
            transition = self.shop.node("Transition", "Open book")
            expect((self.shop.linked("from_screen", transition), self.shop.linked("to_screen", transition))).to(
                equal(([("Screen", "Book List")], [("Screen", "Book Details")]))
            )

        with it("should join an interaction to the screen it goes to"):
            expect(self.shop.linked("destination", self.shop.node("Interaction", "open"))).to(equal([("Screen", "Book Details")]))

        with it("should keep on an interaction's link to a screen the line of its file that refers to the screen by its path"):
            lines = (self.shop.root / _MAP_FILE).read_text(encoding="utf-8").splitlines()
            edge = self.shop.graph.edges.from_parent("destination", self.shop.node("Interaction", "open"))[0]
            expect([lines[line - 1].strip() for line in edge.named_on]).to(equal(['"path": "book-details"']))

        with it("should place each screen at the line of its file that names it"):
            lines = (self.shop.root / _MAP_FILE).read_text(encoding="utf-8").splitlines()
            screen = self.shop.node("Screen", "Book Details")
            expect(lines[screen.source.start_line - 1]).to(contain('"name": "Book Details"'))

        with it("should report a screen named with a generic label"):
            expect(self.shop.hits(BY_SLUG["screen-names-use-domain-terms"].slug)).to(
                equal(["Screen 'Home' should use a domain term, not a generic label."])
            )

    with context("from a project whose story map and domain model the graph reads too"):
        with before.all:
            self.shop = Bookshop(("ux", "stories", "ddd", "clean_engineering"))

        with it("should join a screen to each story it shows"):
            expect(self.shop.linked("shows", self.shop.node("Screen", "Book List"))).to(equal([("Story", "Browse Book List")]))

        with it("should join each story to the screens it is shown on"):
            story = next(node for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes("Story") if node.name == "View Book")
            expect(self.shop.linked("shownOn", story)).to(equal([("Screen", "Home")]))

        with it("should join no screen to a story the story map does not hold"):
            expect(self.shop.linked("shows", self.shop.node("Screen", "Home"))).to(equal([("Story", "View Book")]))

        with it("should join a control to the story its link's path names"):
            expect(self.shop.linked("shows", self.shop.node("Control", "Open book"))).to(equal([("Story", "Browse Book List")]))

        with it("should join a control to the scenario its link's path names, and to none for a path no node is at"):
            expect(self.shop.linked("shows_scenarios", self.shop.node("Control", "Open book"))).to(equal([("Scenario", "List every book")]))

        with it("should join each scenario to the controls and screens it is shown on"):
            scenario = next(node for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes("Scenario") if node.name == "List every book")
            expect(sorted(self.shop.linked("shownOn", scenario))).to(equal([("Control", "Open book"), ("Screen", "Book Details")]))

        with it("should name each link whose path no node is at, with the file and line of the screen or control that writes it"):
            control = self.shop.node("Control", "Open book")
            home = self.shop.node("Screen", "Home")
            unreached = self.shop.ux.root.get_fact(UNREACHED_LINKS_FACT)
            expect([entry for entry in unreached if entry["file"] == control.source.file]).to(equal([
                {"file": home.source.file, "line": home.source.start_line, "link": _WISH_FOR_BOOK},
                {"file": control.source.file, "line": control.source.start_line, "link": _LINK_TO_NO_FILE},
                {"file": control.source.file, "line": control.source.start_line, "link": _LINK_TO_NO_HEADING},
            ]))

        with it("should join a screen to the domain class each of its domain terms links to by its heading"):
            expect([name for _kind, name in self.shop.linked("domain_terms", self.shop.node("Screen", "Book List"))]).to(equal(["Book"]))

        with it("should join no screen to a domain term written without a link, though a class has its name"):
            expect(self.shop.linked("domain_terms", self.shop.node("Screen", "Home"))).to(equal([]))

        with it("should join a Story Demo control's interaction to the When its pair names by its place, never a step whose words a label says"):
            edges = self.shop.graph.edges.from_parent("when", self.shop.node("Interaction", "list titles"))
            expect([(edge.child.type, edge.child.get_fact("text")) for edge in edges]).to(equal([("When", "the Customer opens the book list")]))

        with it("should lead a step an interaction's pair holds to the control that sets it off and its screen, with that interaction"):
            step = next(node for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes("Then"))
            places = [(place.screen.name, place.control.name, [i.name for i in place.interactions]) for place in ShownPlaces(self.shop.graph).of(step) if place.screen.source.file == _MAP_FILE]
            expect(sorted(places)).to(equal([("Book List", "Open book", ["open"]), ("Book List", "Titles", ["list titles"])]))

        with it("should take each domain practice's model headings once for all the domain terms, and once for all the bound properties, a read of the map links"):
            from cdd_guidance.practices.ux.model import graph_reading as ux_reading

            made = []
            real = ux_reading.ModelHeadings
            with patch.object(ux_reading, "ModelHeadings", side_effect=lambda *given: made.append(given[1]) or real(*given)):
                self.shop.graph.refresh([_MAP_FILE])
            expect(max(Counter(id(model) for model in made).values())).to(be_below_or_equal(2))

        with it("should lead a step no screen names to the screens its scenario is shown on"):
            given = next(node for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes("Given"))
            places = ShownPlaces(self.shop.graph).of(given)
            expect(sorted({(place.screen.name, place.through.type) for place in places})).to(equal([("Book Details", "Scenario"), ("Book List", "Scenario")]))

        with it("should lead a screen to the stories it shows, and to every scenario and step of them"):
            shown = ShownPlaces(self.shop.graph).shown_on(self.shop.node("Screen", "Book List"))
            expect([(node.type, node.name) for node in shown][:2]).to(equal([("Story", "Browse Book List"), ("Scenario", "List every book")]))
            expect(sorted(node.get_fact("text") for node in shown if node.type in ("Given", "When", "Then"))).to(
                equal(["a Customer", "every book is listed", "the Customer opens the book list"]))

        with it("should join an interaction to the When its pair names, the trigger it carries out"):
            edges = self.shop.graph.edges.from_parent("when", self.shop.node("Interaction", "open"))
            expect([(edge.child.type, edge.child.get_fact("text")) for edge in edges]).to(equal([("When", "the Customer opens the book list")]))

        with it("should join an interaction to each Then that answers its When, the effect it shows"):
            edges = self.shop.graph.edges.from_parent("thens", self.shop.node("Interaction", "open"))
            expect([(edge.child.type, edge.child.get_fact("text")) for edge in edges]).to(equal([("Then", "every book is listed")]))

        with it("should join the When and each Then of the pair back to the interaction"):
            stories = self.shop.graph.practices.named("stories").reading.in_graph
            when, then = next(iter(stories.nodes("When"))), next(iter(stories.nodes("Then")))
            paired = [("Interaction", "list titles"), ("Interaction", "open")]
            expect((sorted(self.shop.linked("pairedOn", when)), sorted(self.shop.linked("pairedOn", then)))).to(equal((paired, paired)))

        with it("should join a Story Demo control to the property its bound property links, and never to one its bound field's path names"):
            bound = self.shop.graph.edges.from_parent("bound_property", self.shop.node("StoryDemoControl", "Titles"))
            expect([edge.child.node_id for edge in bound]).to(equal(["ddd:Property:.context/domain-model.md:title:Book"]))

    with context("from a project whose interaction's pair is no When→Then pair"):
        with it("should report a Then written as the When on the interaction, naming its file and line"):
            expect(_broken({"when": _STEP_LINK, "thens": [_STEP_LINK]})).to(contain(f"{_UNPAIRED_FILE}:") & contain("every book is listed is no When"))

        with it("should report a Given written as a Then"):
            expect(_broken({"when": _WHEN_LINK, "thens": [_GIVEN_LINK]})).to(contain("a Customer is no Then that answers"))

        with it("should report a step link past its scenario's end, naming the file and line that write it"):
            expect(_broken({"when": _WHEN_LINK, "thens": [_STEP_PAST_END]})).to(contain(f"{_UNPAIRED_FILE}:") & contain("which has 3"))

        with it("should link none of the steps of a pair that is no pair"):
            shop = _paired({"when": _WHEN_LINK, "thens": [_GIVEN_LINK]})
            expect(shop.linked("thens", shop.node("Interaction", "paired", _UNPAIRED_FILE))).to(equal([]))

        with it("should find the interaction against interaction-carries-a-whole-pair"):
            shop = _paired({"when": _WHEN_LINK, "thens": [_GIVEN_LINK]})
            found = BY_SLUG["interaction-carries-a-whole-pair"].check(shop.node("Interaction", "paired", _UNPAIRED_FILE), None)
            expect([finding.message for finding in found]).to(contain(contain("a Customer is no Then that answers")))

    # Card c2c04bc8625d: the refused read failed every call into a checkout whose ux.json still held step_keys.
    with context("from a project whose screen still links a step on its own"):
        with before.all:
            # Card a9b751363a0e: a control holds the old fields too, and step_states maps each step to a state.
            pick = {"name": "Pick", "control_type": "button", "step_states": {_WHEN_LINK: {"page": "picked"}, _STEP_LINK: {"page": "listed"}}}
            alone = {"name": "Alone", "screens": [{"name": "Shelf", "step_keys": [_STEP_LINK], "regions": []},
                                                  {"name": "Counter", "regions": [{"name": "Till", "controls": [pick]}]}]}
            self.alone = Bookshop(("ux", "stories"), {_UNPAIRED_FILE: json.dumps(alone, indent=2) + "\n"})

        with it("should read every screen of the map"):
            expect(self.alone.names("Screen", _UNPAIRED_FILE)).to(equal(["Shelf", "Counter"]))

        with it("should report the lone step against steps-reach-a-screen-through-pairs, naming the field"):
            expect(self.alone.hits("steps-reach-a-screen-through-pairs")).to(equal([
                "Screen 'Shelf' still serves 1 step on its own in step_keys, which no tool writes now: a step reaches a screen only "
                "in the When→Then pair an interaction carries out, so add each When and its Thens as an interaction "
                "(screen.new_interaction), then take step_keys out (screen.remove_steps_served_alone).",
                "Control 'Pick' still serves 2 steps on its own in step_states, which no tool writes now: a step reaches a screen "
                "only in the When→Then pair an interaction carries out, so add each When and its Thens as an interaction "
                "(control.new_interaction), then take step_states out (control.remove_steps_served_alone)."]))

    with context("from a project whose map keeps a screen's state while its interaction's pair runs"):
        with before.all:
            self.shop = Bookshop(("ux", "stories"), {_STATES_FILE: json.dumps(_STATES_MAP, indent=2) + "\n"})
            self.screen = self.shop.node("Screen", "Book Shelf", _STATES_FILE)
            self.when = next(node for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes("When"))

        with it("should keep the state the screen opens at for its story"):
            expect(ShownPlaces(self.shop.graph).state_of_screen(self.screen)).to(equal({"page": "shelf"}))

        with it("should keep the interaction's state at the When its pair holds"):
            expect(ShownPlaces(self.shop.graph).state_at(self.when, self.screen)).to(equal({"page": "list", "sheetOpen": True}))

        with it("should keep the same state at the Then that answers it"):
            then = next(node for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes("Then"))
            expect(ShownPlaces(self.shop.graph).state_at(then, self.screen)).to(equal({"page": "list", "sheetOpen": True}))

        with it("should render the map it read back to JSON with the interaction's pair and state"):
            from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap

            ux_map = next(node for node in self.shop.ux.nodes("UxMap") if node.source.file == _STATES_FILE)
            written = json.loads(JsonUxMap.create().render(ux_map))["screens"][0]
            screen = _STATES_MAP["screens"][0]
            interaction = written["interactions"][0]
            expect((written["state"], interaction["pair"], interaction["state"])).to(
                equal((screen["state"], screen["interactions"][0]["pair"], screen["interactions"][0]["state"])))

    with context("from a project whose ux.json is the UX map's slice of the knowledge graph"):
        with before.all:
            from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

            nested = Bookshop(("ux", "stories"), {_STATES_FILE: json.dumps(_STATES_MAP, indent=2) + "\n"})
            self.slice = UxGraphSlice(nested.graph).of_file(_STATES_FILE)
            self.shop = Bookshop(("ux", "stories"), {_STATES_FILE: json.dumps(self.slice, indent=2) + "\n"})
            self.screen = self.shop.node("Screen", "Book Shelf", _STATES_FILE)
            self.when = next(node for node in self.shop.graph.practices.named("stories").reading.in_graph.nodes("When"))
            self.again = UxGraphSlice(self.shop.graph).of_file(_STATES_FILE)

        with it("should write the map as the graph's own JSON, holding the UX practice alone"):
            expect(list(self.slice["practices"])).to(equal(["ux"]))

        with it("should point the interaction's When at the step's node id"):
            edges = [edge for edge in self.slice["practices"]["ux"]["edges"] if edge["kind"] == "when"]
            expect([edge["child"] for edge in edges]).to(equal([self.when.node_id]))

        with it("should name no story, scenario or step by its text"):
            facts = {node["type"]: node["facts"] for node in self.slice["practices"]["ux"]["nodes"] if node["type"] in ("Screen", "Interaction")}
            expect([(kind, name) for kind, held in facts.items() for name in ("shows", "shows_scenarios", "pair") if name in held]).to(equal([]))

        with it("should read the state back at the step's node"):
            expect(ShownPlaces(self.shop.graph).state_at(self.when, self.screen)).to(equal({"page": "list", "sheetOpen": True}))

        with it("should read the screen's own state back"):
            expect(ShownPlaces(self.shop.graph).state_of_screen(self.screen)).to(equal({"page": "shelf"}))

        with it("should join the When back to the interaction that carries it out"):
            expect(self.shop.linked("pairedOn", self.when)).to(contain(("Interaction", "open the list")))

        with it("should write the same slice it read"):
            expect(self.again).to(equal(self.slice))

    with context("from a project whose whole map, kept as the graph's slice, is followed back from the graph"):
        with before.all:
            from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
            from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap

            nested = Bookshop(("ux", "stories"), {_SLICED_FILE: json.dumps(_UX_MAP, indent=2) + "\n"})
            sliced = UxGraphSlice(nested.graph).of_file(_SLICED_FILE)
            self.sliced = sliced
            shop = Bookshop(("ux", "stories"), {_SLICED_FILE: json.dumps(sliced, indent=2) + "\n"})
            self.followed = json.loads(JsonUxMap.create().render(UxGraphSlice(shop.graph).ux_map_of(_SLICED_FILE)))
            # A link names a screen by its path, the kebab case of its name.
            self.named = {Name(screen["name"]).kebab: screen["name"] for screen in self.followed["screens"]}

        with it("should hold each transition between the screens the map names"):
            expect([(t["name"], self.named[t["from_screen"]["path"]], self.named[t["to_screen"]["path"]])
                    for t in self.followed["transitions"]]).to(
                equal([("Open book", "Book List", "Book Details")]))

        with it("should hold the map's content types and navigation components"):
            expect([[c["name"] for c in self.followed["content_types"]], [n["name"] for n in self.followed["nav_components"]]]).to(
                equal([["Book Card"], ["Main Nav"]]))

        with it("should hold the map's context"):
            expect(self.followed["context"]["notes"]).to(equal(["A Customer reaches the Cart from every screen."]))

        with it("should hold each screen's regions, controls and interactions"):
            control = self.followed["screens"][0]["regions"][0]["controls"][0]
            expect((control["name"], self.named[control["interactions"][0]["destination"]["path"]])).to(equal(("Open book", "Book Details")))

        with it("should hold each interaction's When→Then pair, followed back from its edges to the steps"):
            interaction = self.followed["screens"][0]["regions"][0]["controls"][0]["interactions"][0]
            expect(interaction["pair"]).to(equal(_OPEN_PAIR))

        with it("should keep each interaction's pair as edges to the steps' node ids, never by the steps' words"):
            facts = [node["facts"] for node in self.sliced["practices"]["ux"]["nodes"] if node["type"] == "Interaction"][0]
            kinds = sorted(edge["kind"] for edge in self.sliced["practices"]["ux"]["edges"] if edge["kind"] in ("when", "thens"))
            expect(("pair" in facts, kinds)).to(equal((False, ["thens", "thens", "when", "when"])))

    with context("from a project whose map, kept as the graph's slice, holds a story link that names no path"):
        with before.all:
            from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

            nested = Bookshop(("ux", "stories"), {_SLICED_FILE: json.dumps(_UX_MAP, indent=2) + "\n"})
            sliced = UxGraphSlice(nested.graph).of_file(_SLICED_FILE)
            home = next(node for node in sliced["practices"]["ux"]["nodes"] if node["type"] == "Screen" and node["name"] == "Home")
            home.setdefault("facts", {})["shows"] = [_LINK_WITHOUT_PATH]
            self.shop = Bookshop(("ux", "stories"), {_SLICED_FILE: json.dumps(sliced, indent=2) + "\n"})

        with it("should still read every other map, joining its screens to the stories they show"):
            expect(self.shop.linked("shows", self.shop.node("Screen", "Book List"))).to(equal([("Story", "Browse Book List")]))

        with it("should keep the link on the screen that writes it, as one that names no path"):
            home = self.shop.node("Screen", "Home", _SLICED_FILE)
            expect(home.get_fact(LINKS_WITHOUT_PATH_FACT)).to(equal([_LINK_WITHOUT_PATH]))

    with context("from a project whose map, kept as the graph's slice, holds a story link that names no path"):
        with before.all:
            from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice

            nested = Bookshop(("ux", "stories"), {_SLICED_FILE: json.dumps(_UX_MAP, indent=2) + "\n"})
            sliced = UxGraphSlice(nested.graph).of_file(_SLICED_FILE)
            home = next(node for node in sliced["practices"]["ux"]["nodes"] if node["type"] == "Screen" and node["name"] == "Home")
            home.setdefault("facts", {})["shows"] = [_LINK_WITHOUT_PATH]
            self.shop = Bookshop(("ux", "stories"), {_SLICED_FILE: json.dumps(sliced, indent=2) + "\n"})

        with it("should still read every other map, joining its screens to the stories they show"):
            expect(self.shop.linked("shows", self.shop.node("Screen", "Book List"))).to(equal([("Story", "Browse Book List")]))

        with it("should keep the link on the screen that writes it, as one that names no path"):
            home = self.shop.node("Screen", "Home", _SLICED_FILE)
            expect(home.get_fact(LINKS_WITHOUT_PATH_FACT)).to(equal([_LINK_WITHOUT_PATH]))

    with context("from a project of which only the map's file is read again"):
        with before.all:
            self.shop = Bookshop(("ux", "stories"))
            changed = dict(_UX_MAP, screens=[*_UX_MAP["screens"], {"name": "Cart", "shows": [_VIEW_BOOK], "regions": []}])
            (self.shop.root / _MAP_FILE).write_text(json.dumps(changed, indent=2) + "\n", encoding="utf-8")
            self.shop.graph.refresh([_MAP_FILE])

        with it("should hold the screens the file holds now, each once"):
            expect(self.shop.names("Screen")).to(equal(["Book List", "Home", "Book Details", "Cart"]))

        with it("should join the new screen to the story it shows"):
            expect(self.shop.linked("shows", self.shop.node("Screen", "Cart"))).to(equal([("Story", "View Book")]))

    with context("from a project of which one file is read again"):
        with before.all:
            self.shop = Bookshop(("ux", "stories", "ddd", "clean_engineering"))
            self.paired = lambda: [self.shop.linked(kind, self.shop.node("Interaction", "open")) for kind in ("when", "thens")]
            self.first = self.paired()
            self.by_code = self.shop.pairs_linked("src/book.py", _BOOK_CODE + "\n\nclass Shelf:\n    pass\n")
            self.after_code = self.paired()
            self.by_story = self.shop.pairs_linked(_STORY_FILE, _SCENARIOS + "  *And* the books are sorted\n")
            self.after_story = self.shop.node("Interaction", "open").get_fact("step_pair_broken")
            self.shop.pairs_linked(_STORY_FILE, _SCENARIOS)

        with it("should link no interaction again for a code file, each keeping its When and its Thens"):
            expect((self.by_code, self.after_code)).to(equal(([], self.first)))

        with it("should check again each interaction whose When the file writes, saying the pair leaves out a new Then"):
            expect((set(self.by_story), "leaves out" in self.after_story)).to(equal(({"when the Customer opens the book list"}, True)))

        with it("should link a pair a later write of the file makes whole again, each step recording the interaction"):
            when = next(edge.child for edge in self.shop.graph.edges.from_parent("when", self.shop.node("Interaction", "open")))
            expect((self.paired(), self.shop.linked(PAIRED_ON, when))).to(equal((self.first, [("Interaction", "open"), ("Interaction", "list titles")])))

    with context("from a project whose map's file holds a byte that is not UTF-8"):
        with before.all:
            self.shop = Bookshop(("ux",))
            saved = json.dumps(dict(_UX_MAP, notes=["A Customer reaches the Cafe from every screen."]), indent=2)
            (self.shop.root / _MAP_FILE).write_bytes(saved.encode("utf-8").replace(b"Cafe", b"Caf\xe9"))
            self.shop.graph.refresh([_MAP_FILE])

        with it("should still hold the map's screens, reading the byte as a replacement character"):
            expect(self.shop.names("Screen")).to(equal(["Book List", "Home", "Book Details"]))

    with context("from a project that also holds files named as a UX map that are no map"):
        with before.all:
            self.shop = Bookshop(("ux",), _NOT_MAPS)

        with it("should keep each such UX map file among the files it could not read, and read no drawing or page, each a render format"):
            unread = self.shop.ux.root.get_fact("unread_files") or []
            expect(sorted(entry["file"] for entry in unread)).to(equal(sorted(file for file in _NOT_MAPS if file.endswith(".json"))))

        with it("should still hold the map of each file that is one"):
            expect(self.shop.names("Screen")).to(equal(["Book List", "Home", "Book Details"]))

    with context("from a project whose maps link a story by its key alone and a scenario by its file"):
        with before.all:
            self.shop = Bookshop(("ux", "stories"), _PATHLESS_MAPS)

        with it("should read each map"):
            expect([self.shop.names("Screen", file) for file in sorted(_PATHLESS_MAPS)]).to(equal([["Shelf"], ["Shelf"]]))

        with it("should report each link against shown-links-name-a-node as naming no path"):
            expect(sorted(hit for hit in self.shop.hits("shown-links-name-a-node") if "'Shelf'" in hit)).to(equal(sorted([
                f"Screen 'Shelf' shows {_HEADLESS_LINK}, which names no path: write it as a markdown link to the scenario's path, "
                "[key](#epic/story/scenario) (screen.relink, relation shows_scenarios), or take it out (screen.unlink).",
                "Screen 'Shelf' shows Browse Book List, which names no path: write it as a markdown link to the story's path, "
                "[key](#epic/story) (screen.relink, relation shows), or take it out (screen.unlink)."])))

    # Card 4a59321f0013: the Guidance page's screen writes 315 story and scenario links and holds 456 parts, most writing
    # none of their own, and each part read its screen's links again as its own (Node.get_fact goes up to an ancestor):
    # every edit's look-up of the screen parsed 287,000 links, and a story's rename that relinks it waited 7 to 12 s.
    with context("from a project whose screen's regions and controls mostly write no link of their own"):
        with before.all:
            graph = tool_shop.graph_read_from(tool_shop.FILES)
            reading = graph.practices.named("ux").reading
            screen = reading.in_graph.nodes_at_path(tool_shop.LIST)[0]
            parsed, read = [], node_links.LinkText.__init__

            def counted(link, written):
                parsed.append(written)
                read(link, written)

            with patch.object(node_links.LinkText, "__init__", counted):
                _ServedStoryLinks(reading).files_linked(screen)
            self.parsed = Counter(parsed)

        with it("should read every link the screen and its parts write"):
            expect(list(self.parsed)).to(contain(tool_shop.SCENARIO_LINK, tool_shop.OPENS, tool_shop.SHOWN))

        with it("should read each link once for each part that writes it, the screen and its Open control the scenario"):
            expect(self.parsed).to(equal(Counter({tool_shop.SCENARIO_LINK: 2, f"[Browse Book List](#{tool_shop.BROWSE})": 1, tool_shop.OPENS: 1, tool_shop.LISTED: 1, tool_shop.SORTED: 1, tool_shop.PICKS: 1, tool_shop.SHOWN: 1})))

    # Issue 297: an epic rename relinks the Guidance page's screen once for each of its 79 moved stories, and each relink
    # gave the screen its 260 links one by one, following every link it holds after each, so the rename held the graph
    # 95 s of its 120 s while every pane waited (profile prof-epic-rename, lock-c03d).
    with context("from a project whose screen is given its whole list of scenario links again, as a relink gives it"):
        with before.all:
            graph = tool_shop.graph_read_from(tool_shop.FILES)
            self.screen = graph.practices.named("ux").reading.in_graph.nodes_at_path(tool_shop.LIST)[0]
            self.followed, follow = [], _ServedStoryLinks.link_served

            def counted(links, node):
                self.followed.append(node.name)
                follow(links, node)

            with patch.object(_ServedStoryLinks, "link_served", counted):
                self.screen.shows_scenarios = [tool_shop.SCENARIO_LINK, tool_shop.SORT_LINK]

        with it("should follow the screen's links once for the whole list, not once for each link"):
            expect(self.followed).to(equal([self.screen.name]))

        with it("should hold each link given"):
            expect(self.screen.shows_scenarios).to(equal([tool_shop.SCENARIO_LINK, tool_shop.SORT_LINK]))
