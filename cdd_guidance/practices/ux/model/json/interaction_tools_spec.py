"""A UX map's interaction given its When→Then pair through the tools of the control or the screen it is carried out on:
written in the map's JSON document, linked to its steps on the knowledge graph as a fresh read links them, and refused
before any line is written when the pair is no When→Then pair of the story map."""

import inspect
import json
import tempfile
from pathlib import Path

from expects import be_none, contain, equal, expect, have_key, raise_error
from mamba import before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import (Control, InteractionNameShared, InteractionNameTaken, InteractionNotFound, LinkNotShown,
                                                   LinkReachesNothing, Screen, StepsNotServedAlone)
from cdd_guidance.practices.ux.rules import BY_SLUG
from cdd_guidance.practices.ux.model.story_link import NoStepPair, StepPlaceOutOfRange
from harness.graph.graph import Graph

_BROWSE = "sell-books/browse-books/browse-book-list"
_SCENARIO = f"{_BROWSE}/pick-a-book"


def _step(place: str, words: str) -> str:
    return f"[Browse Book List › Pick a book › {words}](#{_SCENARIO}/{place})"


_OPENS = _step("step-2", "the Customer opens the book list")
_LISTED = _step("step-3", "every book is listed")
_SORTED = _step("step-3/step-1", "the books are sorted by title")
_PICKS = _step("step-4", "the Customer picks Dune")
_SHOWN = _step("step-5", "Dune is shown")
_PAST_END = _step("step-9", "a step past its end")

_FILES = {
    ".context/story-map.md": "# (E) Sell Books\n## (E) Browse Books\n### (S) Customer --> Browse Book List\n",
    "story_tests/sell-books/browse-books/browse_books_story.test.md": (
        "# Sub-epic: Browse Books\n\n## Story: Browse Book List\n\n#### Scenario: Pick a book\n\n"
        "*Given* a Customer\n*When* the Customer opens the book list\n*Then* every book is listed\n"
        "  *And* the books are sorted by title\n*When* the Customer picks Dune\n*Then* Dune is shown\n"
        "\n#### Scenario: Sort the books\n\n*Given* a Customer\n*When* the Customer sorts by title\n*Then* the books are sorted\n"
    ),
}
_MAP_FILE = "shop/ux.json"
_MAP = {"name": "Shop", "screens": [{
    "name": "Book List", "story_keys": [f"[Browse Book List](#{_BROWSE})"], "state": {"page": "home"},
    "regions": [{"name": "Books", "controls": [{"name": "Open", "control_type": "button"}]}],
}]}


# The map as the JSON adapter writes it, every field of every record on a line of its own.
_MAP_WRITTEN = JsonUxMap().parse(json.dumps(_MAP)).save()
# The map with a second screen, Book Details, which shows nothing yet.
_TWO_SCREENS_WRITTEN = JsonUxMap().parse(json.dumps({**_MAP, "screens": [
    {**_MAP["screens"][0], "scenario_keys": [f"[Browse Book List › Pick a book](#{_SCENARIO})"]},
    {"name": "Book Details", "state": {"page": "book"}}]})).save()
# The map whose screen carries out both of the scenario's pairs under one name, as a hand or a regeneration wrote it.
_SHARED_NAME_WRITTEN = JsonUxMap().parse(json.dumps({**_MAP, "screens": [{**_MAP["screens"][0], "interactions": [
    {"name": "the Customer acts", "pair": {"when": _OPENS, "thens": [_LISTED, _SORTED]}, "state": {"page": "list"}},
    {"name": "the Customer acts", "pair": {"when": _PICKS, "thens": [_SHOWN]}, "state": {"page": "list"}}]}]})).save()


class _Shop:
    """The shop's story map, scenarios and UX map in a folder of their own, read into one graph by Stories and UX."""

    def __init__(self, reopened: bool = False, map_written: str = _MAP_WRITTEN) -> None:
        self._folder = tempfile.TemporaryDirectory()
        self.root = Path(self._folder.name).resolve()
        for relative, text in {**_FILES, _MAP_FILE: map_written}.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        self.text_before = self.text
        self.graph = Graph()
        self.graph.load_working_copy(str(self.root), {key: str(self.root) for key in ("ux", "stories")}, force=True)
        if reopened:
            # A restarted server opens the graph from its save, which holds each node as a plain node of the graph.
            self.graph.save_json()
            self.graph = Graph()
            self.graph.reads.open_saved(self.root)
        self.ux = self.graph.practices.named("ux").reading.in_graph

    @property
    def text(self) -> str:
        return (self.root / _MAP_FILE).read_text(encoding="utf-8")

    def node(self, node_type: str, name: str):
        return next(node for node in self.ux.nodes(node_type) if node.name == name)

    def tool_node(self, kind, name: str):
        """The node of kind a tool call loads for the graph's node called name, as ``PersistentNode.load`` does: standing
        on the plain node a graph opened from its save holds."""
        node = self.node(kind.__name__, name)
        return node if isinstance(node, kind) else kind.from_graph_node(node, self.graph.practices.named("ux"), _MAP_FILE)

    def written(self, *holders: str) -> list[dict]:
        """The interactions the file writes on the record at the path of names, from its first screen down."""
        record = json.loads(self.text)["screens"][0]
        for name in holders:
            record = next(each for each in record.get("regions", []) + record.get("controls", []) if each["name"] == name)
        return [{key: each[key] for key in ("name", "pair", "state") if key in each} for each in record.get("interactions", [])]

    def paired(self, name: str) -> list[tuple[str, str]]:
        """Each step edge of the interaction called name, its kind and the step's place, and each step's pairedOn it."""
        interaction = self.node("Interaction", name)
        edges = [(kind, edge.child) for kind in ("whenStep", "thenSteps") for edge in self.graph.edges.from_parent(kind, interaction)]
        back = [step for _, step in edges if [each.child for each in self.graph.edges.from_parent("pairedOn", step)] == [interaction]]
        steps = [(kind, step.path.rsplit("/", 1)[-1]) for kind, step in edges]
        return steps if len(back) == len(steps) else [("pairedOn back", str(len(back)))]


def _new_interaction(holder, name: str, when: str, thens: list[str], state: dict | None = None) -> None:
    """holder's new interaction, as its tool adds it, unlogged."""
    inspect.unwrap(type(holder).new_interaction)(holder, name, when, thens, state)


def _set_pair(holder, interaction: str, when: str, thens: list[str], state: dict | None = None) -> None:
    inspect.unwrap(type(holder).set_interaction_pair)(holder, interaction, when, thens, state)


def _remove(holder, interaction: str) -> None:
    inspect.unwrap(type(holder).remove_interaction)(holder, interaction)


with description("an interaction given its When→Then pair through a node tool"):
    with context("added to a control"):
        with before.all:
            self.shop = _Shop()
            _new_interaction(self.shop.node("Control", "Open"), "open the list", _OPENS, [_LISTED, _SORTED], {"page": "list"})

        with it("should write the interaction with its pair and state in the control's record"):
            expect(self.shop.written("Books", "Open")).to(equal([
                {"name": "open the list", "pair": {"when": _OPENS, "thens": [_LISTED, _SORTED]}, "state": {"page": "list"}}]))

        with it("should link the interaction to its When and its Thens, each step pairedOn it back"):
            expect(self.shop.paired("open the list")).to(equal([("whenStep", "step-2"), ("thenSteps", "step-3"), ("thenSteps", "step-1")]))

    with context("added to a screen no control of which sets it off"):
        with before.all:
            self.shop = _Shop()
            _new_interaction(self.shop.node("Screen", "Book List"), "pick a book", _PICKS, [_SHOWN])

        with it("should write the interaction in the screen's record, keeping no state"):
            expect(self.shop.written()).to(equal([{"name": "pick a book", "pair": {"when": _PICKS, "thens": [_SHOWN]}}]))

        with it("should link it to its pair"):
            expect(self.shop.paired("pick a book")).to(equal([("whenStep", "step-4"), ("thenSteps", "step-5")]))

    with context("added to a screen of a graph opened again from its save"):
        with before.all:
            self.shop = _Shop(reopened=True)
            _new_interaction(self.shop.tool_node(Screen, "Book List"), "pick a book", _PICKS, [_SHOWN])

        with it("should write the interaction in the screen's record once"):
            expect(self.shop.written()).to(equal([{"name": "pick a book", "pair": {"when": _PICKS, "thens": [_SHOWN]}}]))

        with it("should hold it under the screen on the graph"):
            screen = self.shop.node("Screen", "Book List")
            held = [edge.child.name for edge in self.shop.graph.edges.from_parent("interactions", screen)]
            expect(held).to(equal(["pick a book"]))

        with it("should link it to its pair"):
            expect(self.shop.paired("pick a book")).to(equal([("whenStep", "step-4"), ("thenSteps", "step-5")]))

    with context("whose pair is no When→Then pair"):
        with before.all:
            self.shop = _Shop()
            self.control = self.shop.node("Control", "Open")

        with it("should refuse a Then that answers another When"):
            expect(lambda: _new_interaction(self.control, "mixed", _OPENS, [_SHOWN])).to(raise_error(NoStepPair))

        with it("should refuse a pair that leaves out a Then of its When"):
            expect(lambda: _new_interaction(self.control, "half", _OPENS, [_LISTED])).to(raise_error(NoStepPair))

        with it("should refuse a link past its scenario's last step"):
            expect(lambda: _new_interaction(self.control, "lost", _OPENS, [_LISTED, _PAST_END])).to(raise_error(StepPlaceOutOfRange))

        with it("should leave the file as it was"):
            expect(self.shop.text).to(equal(self.shop.text_before))

    with context("an interaction given another pair and state"):
        with before.all:
            self.shop = _Shop()
            self.control = self.shop.node("Control", "Open")
            _new_interaction(self.control, "open the list", _OPENS, [_LISTED, _SORTED], {"page": "list"})
            _set_pair(self.control, "open the list", _PICKS, [_SHOWN], {"page": "book"})

        with it("should write the new pair and state in place of the old"):
            expect(self.shop.written("Books", "Open")).to(equal([
                {"name": "open the list", "pair": {"when": _PICKS, "thens": [_SHOWN]}, "state": {"page": "book"}}]))

        with it("should link the interaction to the new pair alone"):
            expect(self.shop.paired("open the list")).to(equal([("whenStep", "step-4"), ("thenSteps", "step-5")]))

        with it("should give the graph's interaction the new state"):
            expect(self.shop.node("Interaction", "open the list").state).to(equal({"page": "book"}))

        with it("should refuse a pair that is no When→Then pair, keeping the one it has"):
            expect(lambda: _set_pair(self.control, "open the list", _PICKS, [_LISTED])).to(raise_error(NoStepPair))
            expect(self.shop.paired("open the list")).to(equal([("whenStep", "step-4"), ("thenSteps", "step-5")]))

        with it("should refuse an interaction the control does not carry out"):
            expect(lambda: _set_pair(self.control, "nothing here", _PICKS, [_SHOWN])).to(raise_error(InteractionNotFound))

        with it("should drop the state when none is given"):
            _set_pair(self.control, "open the list", _PICKS, [_SHOWN])
            expect(self.shop.node("Interaction", "open the list").state).to(be_none)

    with context("an interaction given another pair through its tool, on a screen loaded before its map was read again"):
        with before.all:
            self.shop = _Shop()
            _new_interaction(self.shop.node("Screen", "Book List"), "pick a book", _PICKS, [_SHOWN])
            self.loaded = self.shop.tool_node(Screen, "Book List")
            # A read of the map again, such as a refresh after a write, holds new nodes of its records in place of those.
            self.shop.graph.reads.refresh([str(self.shop.root / _MAP_FILE)], apart=False, checks=False)
            self.loaded.set_interaction_pair("pick a book", _PICKS, [_SHOWN], {"page": "book"})

        with it("should write the new state in the screen's record"):
            expect(self.shop.written()).to(equal([{"name": "pick a book", "pair": {"when": _PICKS, "thens": [_SHOWN]}, "state": {"page": "book"}}]))

        with it("should give the interaction the graph holds now the new state"):
            expect(self.shop.node("Interaction", "pick a book").state).to(equal({"page": "book"}))

    with context("an interaction taken out"):
        with before.all:
            self.shop = _Shop()
            self.control = self.shop.node("Control", "Open")
            _new_interaction(self.control, "open the list", _OPENS, [_LISTED, _SORTED], {"page": "list"})
            self.steps = [edge.child for kind in ("whenStep", "thenSteps") for edge in self.shop.graph.edges.from_parent(kind, self.shop.node("Interaction", "open the list"))]
            _remove(self.control, "open the list")

        with it("should take it out of the control's record"):
            expect(self.shop.written("Books", "Open")).to(equal([]))

        with it("should take it off the graph"):
            expect([node.name for node in self.shop.ux.nodes("Interaction")]).to(equal([]))

        with it("should leave its steps paired on nothing"):
            expect([edge for step in self.steps for edge in self.shop.graph.edges.from_parent("pairedOn", step)]).to(equal([]))

        with it("should refuse an interaction the control does not carry out"):
            expect(lambda: _remove(self.control, "open the list")).to(raise_error(InteractionNotFound))

    with context("on a screen whose two interactions share one name, each set off by its own When"):
        with before.all:
            self.shop = _Shop(map_written=_SHARED_NAME_WRITTEN)
            self.screen = self.shop.node("Screen", "Book List")

        with it("should refuse an edit naming the interaction by the name both have, naming each one's When"):
            expect(lambda: _set_pair(self.screen, "the Customer acts", _PICKS, [_SHOWN], {"page": "book"})).to(
                raise_error(InteractionNameShared, contain(f"{_SCENARIO}/step-2") & contain(f"{_SCENARIO}/step-4")))

        with it("should give the interaction its When names the new state, by the When's path, leaving the other as it was"):
            _set_pair(self.screen, f"{_SCENARIO}/step-4", _PICKS, [_SHOWN], {"page": "book"})
            expect([each.get("state") for each in self.shop.written()]).to(equal([{"page": "list"}, {"page": "book"}]))

        with it("should take out the interaction its When names, by a link to the When, leaving the other"):
            _remove(self.screen, _OPENS)
            expect([each["pair"]["when"] for each in self.shop.written()]).to(equal([_PICKS]))

    with context("added under a name another interaction of the screen has"):
        with before.all:
            self.shop = _Shop()
            self.screen = self.shop.node("Screen", "Book List")
            _new_interaction(self.screen, "the Customer acts", _OPENS, [_LISTED, _SORTED])
            self.text = self.shop.text

        with it("should refuse it, naming the interaction that has the name and its When"):
            expect(lambda: _new_interaction(self.screen, "the Customer acts", _PICKS, [_SHOWN])).to(
                raise_error(InteractionNameTaken, contain(f"{_SCENARIO}/step-2")))

        with it("should leave the file as it was"):
            expect(self.shop.text).to(equal(self.text))

    with context("a screen's story and scenario links moved to another screen through its tool"):
        with before.all:
            self.shop = _Shop(map_written=_TWO_SCREENS_WRITTEN)
            self.text = self.shop.text
            screen, details = self.shop.node("Screen", "Book List"), self.shop.node("Screen", "Book Details")
            inspect.unwrap(Screen.move_shown_to)(screen, details, [f"[Browse Book List](#{_BROWSE})", f"[Browse Book List › Pick a book](#{_SCENARIO})"])
            self.screens = json.loads(self.shop.text)["screens"]

        with it("should take the links off the screen's record"):
            expect((self.screens[0]["story_keys"], self.screens[0]["scenario_keys"])).to(equal(([], [])))

        with it("should write them on the other screen's record"):
            expect((self.screens[1]["story_keys"], self.screens[1]["scenario_keys"])).to(equal((
                [f"[Browse Book List](#{_BROWSE})"], [f"[Browse Book List › Pick a book](#{_SCENARIO})"])))

        with it("should show the story and the scenario on the other screen on the graph, and on it alone"):
            stories = self.shop.graph.practices.named("stories").reading.in_graph
            shown_on = lambda path: sorted(edge.child.name for node in stories.nodes_at_path(path) for edge in self.shop.graph.edges.from_parent("shownOn", node))
            expect((shown_on(_BROWSE), shown_on(_SCENARIO))).to(equal((["Book Details"], ["Book Details"])))

    with context("a link moved that the screen does not show"):
        with before.all:
            self.shop = _Shop(map_written=_TWO_SCREENS_WRITTEN)
            self.text = self.shop.text
            self.move = lambda: inspect.unwrap(Screen.move_shown_to)(
                self.shop.node("Screen", "Book Details"), self.shop.node("Screen", "Book List"), [f"[Browse Book List](#{_BROWSE})"])

        with it("should refuse it, naming what the screen shows"):
            expect(self.move).to(raise_error(LinkNotShown))

        with it("should leave the file as it was"):
            expect(self.shop.text).to(equal(self.text))

    with context("added where the graph does not take it"):
        with before.all:
            from cdd_guidance.practices.ux.model.graph_reading import UxPartsAsRead

            self.shop = _Shop()
            taken = UxPartsAsRead.recorded

            def refused(parts, part, parent):
                raise AttributeError("the graph took no part")

            UxPartsAsRead.recorded = refused
            try:
                self.failed = None
                try:
                    _new_interaction(self.shop.node("Control", "Open"), "open the list", _OPENS, [_LISTED, _SORTED])
                except AttributeError as failure:
                    self.failed = failure
            finally:
                UxPartsAsRead.recorded = taken

        with it("should raise what stopped it"):
            expect(str(self.failed)).to(equal("the graph took no part"))

        with it("should leave the file as it was, so a second try writes it once"):
            expect(self.shop.text).to(equal(self.shop.text_before))


# Card eaf2eba72906: about 60 scenario links of the canvas's ux.json named no scenario, some on paths a rename or a move
# left behind, and no node tool took one out or pointed it at the new path.
_PICK = f"[Browse Book List › Pick a book](#{_SCENARIO})"
_SORT = f"[Browse Book List › Sort the books](#{_BROWSE}/sort-the-books)"
_STALE = f"[Browse Book List › Pick the book](#{_BROWSE}/pick-the-book)"
_STALE_WRITTEN = JsonUxMap().parse(json.dumps({**_MAP, "screens": [
    {**_MAP["screens"][0], "scenario_keys": [_PICK, _STALE], "step_keys": [_OPENS]}]})).save()


def _shows_scenarios(shop) -> list[str]:
    return sorted(edge.child.name for edge in shop.graph.edges.from_parent("showsScenarios", shop.node("Screen", "Book List")))


with description("a screen's shows links changed through its tools"):
    with context("a scenario link whose path names no scenario"):
        with before.all:
            self.shop = _Shop(map_written=_STALE_WRITTEN)

        with it("should be reported against shown-links-name-a-node, naming the link"):
            found = BY_SLUG["shown-links-name-a-node"].check(self.shop.node("Screen", "Book List"), None)
            expect([finding.message for finding in found]).to(equal([
                f"Screen 'Book List' shows {_STALE}, whose path names no scenario on the story map: point it at the scenario's "
                "path (screen.relink_shown) or take it out (screen.remove_shown)."]))

    with context("a link taken out"):
        with before.all:
            self.shop = _Shop(map_written=_STALE_WRITTEN)
            inspect.unwrap(Screen.remove_shown)(self.shop.node("Screen", "Book List"), [_STALE])

        with it("should take it off the screen's record, keeping the others"):
            expect(json.loads(self.shop.text)["screens"][0]["scenario_keys"]).to(equal([_PICK]))

        with it("should leave the screen showing the scenarios it showed on the graph"):
            expect(_shows_scenarios(self.shop)).to(equal(["Pick a book"]))

        with it("should leave nothing for shown-links-name-a-node to report"):
            expect(BY_SLUG["shown-links-name-a-node"].check(self.shop.node("Screen", "Book List"), None)).to(equal([]))

    with context("a link taken out that the screen does not show"):
        with before.all:
            self.shop = _Shop(map_written=_STALE_WRITTEN)
            self.text = self.shop.text

        with it("should refuse it, naming what the screen shows"):
            expect(lambda: inspect.unwrap(Screen.remove_shown)(self.shop.node("Screen", "Book List"), [_SORT])).to(raise_error(LinkNotShown))

        with it("should leave the file as it was"):
            expect(self.shop.text).to(equal(self.text))

    with context("a link pointed at the path of another scenario"):
        with before.all:
            self.shop = _Shop(map_written=_STALE_WRITTEN)
            inspect.unwrap(Screen.relink_shown)(self.shop.node("Screen", "Book List"), _STALE, _SORT)

        with it("should write the new link in the old one's place on the screen's record"):
            expect(json.loads(self.shop.text)["screens"][0]["scenario_keys"]).to(equal([_PICK, _SORT]))

        with it("should show the scenario it names on the graph"):
            expect(_shows_scenarios(self.shop)).to(equal(["Pick a book", "Sort the books"]))

    with context("a link pointed at a path that names no scenario"):
        with before.all:
            self.shop = _Shop(map_written=_STALE_WRITTEN)
            self.text = self.shop.text

        with it("should refuse it, naming the path"):
            expect(lambda: inspect.unwrap(Screen.relink_shown)(self.shop.node("Screen", "Book List"), _STALE, _STALE.replace("pick-the-book", "pick-it"))).to(
                raise_error(LinkReachesNothing, contain(f"{_BROWSE}/pick-it")))

        with it("should leave the file as it was"):
            expect(self.shop.text).to(equal(self.text))

    with context("an old field of steps served alone taken out"):
        with before.all:
            self.shop = _Shop(map_written=_STALE_WRITTEN)
            inspect.unwrap(Screen.remove_steps_served_alone)(self.shop.node("Screen", "Book List"), "step_keys")

        with it("should take the field off the screen's record"):
            expect(json.loads(self.shop.text)["screens"][0]).not_to(have_key("step_keys"))

        with it("should leave nothing for steps-reach-a-screen-through-pairs to report"):
            expect(BY_SLUG["steps-reach-a-screen-through-pairs"].check(self.shop.node("Screen", "Book List"), None)).to(equal([]))

    with context("an old field of steps served alone taken out that the screen does not hold"):
        with before.all:
            self.shop = _Shop(map_written=_STALE_WRITTEN)
            self.text = self.shop.text

        with it("should refuse it, naming the fields it holds"):
            expect(lambda: inspect.unwrap(Screen.remove_steps_served_alone)(self.shop.node("Screen", "Book List"), "story_steps")).to(
                raise_error(StepsNotServedAlone, contain("step_keys")))

        with it("should leave the file as it was"):
            expect(self.shop.text).to(equal(self.text))
