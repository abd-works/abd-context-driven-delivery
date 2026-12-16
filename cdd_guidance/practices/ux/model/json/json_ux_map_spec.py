"""BDD spec for JsonUxMap - the whole map round-trips through JSON, a straight port of the model: each node's record
names its type and carries the model's own field names, the map's context is one record, and a link to a screen names
the screen by its path alone, so a screen renamed in the file is a screen at another path, which no old link reaches."""

import json
import sys
from pathlib import Path

from expects import be, contain, equal, expect, raise_error
from mamba import before, context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cdd_guidance.practices.ux.model.json.nodes import JsonContentType, JsonNavComponent, JsonUxMap
from cdd_guidance.practices.ux.model.ux_map import ScreenNotOnMap, UxMap
from cdd_guidance.practices.ux.model.story_link import HalfStepPair
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import BROWSE_PAIR, BROWSE_SCENARIO, BROWSE_STATE, BROWSE_STORY, OPEN_CART_PAIR, OrderingMap, outline

_LIST = "#browse/list"
_OPENS_LIST = f"[Browse › List › the Customer opens the list]({_LIST}/step-1)"
_EVERY_BOOK = f"[Browse › List › every book is listed]({_LIST}/step-2)"


with description("a UX map written as JSON"):
    with before.each:
        self.source = OrderingMap().build(UxMap.create())
        self.rendered = JsonUxMap.create().render(self.source)

    with context("that is written"):
        with before.each:
            self.data = json.loads(self.rendered)
            self.catalog = self.data["screens"][0]

        with it("should name each node's type as the model names it"):
            controls = self.catalog["regions"][0]["controls"]
            expect([self.catalog["type"], controls[0]["type"], controls[1]["type"]]).to(equal(["Screen", "Control", "StoryDemoControl"]))

        with it("should write what a screen shows under the model's names"):
            expect([self.catalog["shows"], self.catalog["shows_scenarios"]]).to(equal([
                [BROWSE_STORY], [BROWSE_SCENARIO]]))
            expect("step_keys" in self.catalog).to(equal(False))

        with it("should write the When→Then pair the screen carries out itself, with where it keeps the screen"):
            expect(self.catalog["interactions"][0]["pair"]).to(equal(BROWSE_PAIR))
            expect(self.catalog["interactions"][0]["state"]).to(equal(BROWSE_STATE))

        with it("should write the map's context as one record"):
            expect([self.data["context"]["notes"], self.data["context"]["invariants"]]).to(equal([
                ["Keep chrome shared across tabs --> always"], ["Tab states are separate screens"]]))

        with it("should write no identity on any record"):
            expect(self.rendered).not_to(contain('"identity"'))

        with it("should name a screen a transition joins by its path"):
            expect(self.data["transitions"][0]["to_screen"]).to(equal({"path": "cart"}))

        with it("should name a navigation component's destination by its path"):
            expect(self.data["nav_components"][0]["destinations"][1]).to(equal({"path": "cart"}))

        with it("should name the screen a tab shares the chrome of by its path"):
            saved = next(screen for screen in self.data["screens"] if screen["name"] == "Cart - Saved")
            expect(saved["chrome_of"]).to(equal({"path": "cart"}))

        with it("should write an interaction's When and the Thens that answer it together, each as a link to its step's path"):
            interaction = self.catalog["regions"][0]["controls"][0]["interactions"][0]
            expect(interaction["pair"]).to(equal(OPEN_CART_PAIR))

        with it("should write no pair for an interaction that carries out none"):
            source = OrderingMap().build(UxMap.create())
            source.find_screen("Catalog").regions[0].controls[0].interactions[0].step_pair = None
            interaction = json.loads(JsonUxMap.create().render(source))["screens"][0]["regions"][0]["controls"][0]["interactions"][0]
            expect(list(interaction)).not_to(contain("pair"))

    with context("whose screen is renamed in the file"):
        with before.each:
            self.data = json.loads(self.rendered)
            self.data["screens"][1]["name"] = "Basket"

        with it("should refuse the link to the path the screen no longer has"):
            expect(lambda: JsonUxMap.create().parse(json.dumps(self.data))).to(raise_error(ScreenNotOnMap))

    with context("that is read back"):
        with before.each:
            self.parsed = JsonUxMap.create().parse(self.rendered)

        with it("should read back the same map it wrote"):
            expect(outline(self.parsed)).to(equal(outline(self.source)))

        with it("should link each transition to the screens on the read map"):
            expect(self.parsed.transitions[0].to_screen).to(be(self.parsed.find_screen("Cart")))

        with it("should link a tab to the screen whose chrome it shares"):
            expect(self.parsed.find_screen("Cart - Saved").chrome_of).to(be(self.parsed.find_screen("Cart")))

        with it("should link each interaction to its destination screen"):
            browse = self.parsed.find_screen("Catalog").regions[0].controls[0]
            expect(browse.interactions[0].destination).to(be(self.parsed.find_screen("Cart")))

        with it("should bring every node onto the graph that adopts the read map"):
            from harness.graph.graph import Graph

            graph = Graph()
            self.parsed.join(graph.practices.named("ux"))
            control = self.parsed.find_screen("Catalog").regions[0].controls[0]
            expect(control.interactions[0].graph).to(be(graph))

        with it("should read each content type and navigation component as the JSON format's own node"):
            kinds = (type(self.parsed.content_types[0]), type(self.parsed.nav_components[0]))
            expect(kinds).to(equal((JsonContentType, JsonNavComponent)))

    with context("that keeps a screen's state while an interaction's pair runs"):
        with before.each:
            data = json.loads(self.rendered)
            screen = data["screens"][0]
            screen["state"] = {"page": "catalog"}
            screen["interactions"] = [{"type": "Interaction", "name": "open list", "trigger": "opens",
                                       "pair": {"when": _OPENS_LIST, "thens": [_EVERY_BOOK]},
                                       "state": {"page": "list", "sheetOpen": True}}]
            self.written = json.loads(JsonUxMap.create().render(JsonUxMap.create().parse(json.dumps(data))))["screens"][0]

        with it("should write the screen's own state back"):
            expect(self.written["state"]).to(equal({"page": "catalog"}))

        with it("should write the pair and the state it keeps the screen at together, on the interaction"):
            interaction = self.written["interactions"][0]
            expect((interaction["pair"], interaction["state"])).to(equal((
                {"when": _OPENS_LIST, "thens": [_EVERY_BOOK]}, {"page": "list", "sheetOpen": True})))

    with context("whose screen still links a step on its own"):
        with before.each:
            data = json.loads(self.rendered)
            data["screens"][0]["step_keys"] = [_OPENS_LIST]
            self.lone = json.dumps(data)

        # Card c2c04bc8625d: refusing the read failed the whole graph build of a project whose ux.json still held them.
        with it("should read the rest of the map"):
            expect([screen.name for screen in JsonUxMap.create().parse(self.lone).screens]).to(equal([screen.name for screen in self.source.screens]))

        with it("should keep the lone step on the screen, by its field, for the UX rules to report"):
            expect(JsonUxMap.create().parse(self.lone).screens[0].steps_served_alone).to(equal({"step_keys": [_OPENS_LIST]}))

        with it("should write the lone step back as it was, so nothing is lost before it is paired"):
            expect(json.loads(JsonUxMap.create().parse(self.lone).save())["screens"][0]["step_keys"]).to(equal([_OPENS_LIST]))

    # Card 24442dc53aa9: a link that names no path stopped the read of the whole map.
    with context("whose screen shows a scenario by its key alone"):
        with before.each:
            data = json.loads(self.rendered)
            data["screens"][0]["shows_scenarios"] = ["Browse › List"]
            self.parsed = JsonUxMap.create().parse(json.dumps(data))

        with it("should read the rest of the map"):
            expect([screen.name for screen in self.parsed.screens]).to(equal([screen.name for screen in self.source.screens]))

        with it("should write the key back as it was, for shown-links-name-a-node to report"):
            expect(json.loads(self.parsed.save())["screens"][0]["shows_scenarios"]).to(equal(["Browse › List"]))

    # Card a9b751363a0e: a control holds the old fields as a screen does, and step_states maps each step to a state.
    with context("whose control still keeps a state for each step on its own"):
        with before.each:
            data = json.loads(self.rendered)
            self.states = {_OPENS_LIST: {"page": "list"}, _EVERY_BOOK: {"page": "list", "sheetOpen": True}}
            data["screens"][0]["regions"][0]["controls"][0]["step_states"] = self.states
            self.parsed = JsonUxMap.create().parse(json.dumps(data))

        with it("should keep the mapping on the control, by its field"):
            expect(self.parsed.screens[0].regions[0].controls[0].steps_served_alone).to(equal({"step_states": self.states}))

        with it("should write the mapping back as it was"):
            expect(json.loads(self.parsed.save())["screens"][0]["regions"][0]["controls"][0]["step_states"]).to(equal(self.states))

    with context("whose interaction names a When with no Then"):
        with before.each:
            data = json.loads(self.rendered)
            data["screens"][0]["regions"][0]["controls"][0]["interactions"][0]["pair"]["thens"] = []
            self.half = json.dumps(data)

        with it("should refuse the half pair, naming it"):
            expect(lambda: JsonUxMap.create().parse(self.half)).to(raise_error(HalfStepPair, contain("names no Then")))

    with context("that names a path no screen of the map is at"):
        with before.each:
            data = json.loads(self.rendered)
            data["transitions"][0]["to_screen"] = {"path": "checkout"}
            self.broken = json.dumps(data)

        with it("should refuse it as a screen not on the map"):
            expect(lambda: JsonUxMap.create().parse(self.broken)).to(raise_error(ScreenNotOnMap))

    with context("that names a screen of the map by its name alone"):
        with before.each:
            data = json.loads(self.rendered)
            data["transitions"][0]["to_screen"] = {"name": "Cart"}
            self.named = json.dumps(data)

        with it("should refuse it as a link to a screen not on the map, though a screen of the map bears the name"):
            expect(lambda: JsonUxMap.create().parse(self.named)).to(raise_error(ScreenNotOnMap))
