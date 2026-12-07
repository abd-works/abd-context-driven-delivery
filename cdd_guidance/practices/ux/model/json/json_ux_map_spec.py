"""BDD spec for JsonUxMap - the whole map round-trips through JSON, a straight port of the model: each node's record
names its type and carries the model's own field names, the map's context is one record, and a link to a screen names
the screen by its identity alone: a link that names a screen only by its name reaches no screen."""

import json
import sys
from pathlib import Path

from expects import be, equal, expect, raise_error
from mamba import before, context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cdd_guidance.practices.ux.model.json.nodes import JsonContentType, JsonNavComponent, JsonUxMap
from cdd_guidance.practices.ux.model.ux_map import ScreenNotOnMap, UxMap
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import OrderingMap, outline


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
            expect([self.catalog["story_keys"], self.catalog["scenario_keys"]]).to(equal([
                ["Browse Product Catalog"], ["Browse Product Catalog › Products are listed"]]))
            expect(self.catalog["step_keys"]).to(equal(["Browse Product Catalog › Products are listed › the Customer opens the catalog"]))

        with it("should write the map's context as one record"):
            expect([self.data["context"]["notes"], self.data["context"]["invariants"]]).to(equal([
                ["Keep chrome shared across tabs --> always"], ["Tab states are separate screens"]]))

        with it("should name a screen a transition joins by the identity the screen is given as the map is first written"):
            cart = next(screen for screen in self.data["screens"] if screen["name"] == "Cart")
            expect(self.data["transitions"][0]["to_screen"]).to(equal({"identity": cart["identity"]}))

    with context("whose screens carry identities"):
        with before.each:
            self.source.find_screen("Cart").identity = "sc-cart"
            self.data = json.loads(JsonUxMap.create().render(self.source))

        with it("should name a screen a transition joins by its identity"):
            expect(self.data["transitions"][0]["to_screen"]).to(equal({"identity": "sc-cart"}))

        with it("should name a navigation component's destination by its identity"):
            expect(self.data["nav_components"][0]["destinations"][1]).to(equal({"identity": "sc-cart"}))

        with it("should link the screen a renamed screen's transition names by its identity"):
            self.data["screens"][1]["name"] = "Basket"
            parsed = JsonUxMap.create().parse(json.dumps(self.data))
            expect(parsed.transitions[0].to_screen).to(be(parsed.find_screen("Basket")))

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

    with context("that keeps a screen's state at the steps it shows"):
        with before.each:
            data = json.loads(self.rendered)
            screen = data["screens"][0]
            screen["state"] = {"page": "catalog"}
            screen["step_keys"] = ["Browse › List › the Customer opens the list", "Browse › List › every book is listed"]
            screen["step_states"] = [{"step": "Browse › List › the Customer opens the list", "state": {"page": "list", "sheetOpen": True}}]
            self.written = json.loads(JsonUxMap.create().render(JsonUxMap.create().parse(json.dumps(data))))["screens"][0]

        with it("should write the screen's own state back"):
            expect(self.written["state"]).to(equal({"page": "catalog"}))

        with it("should write every step it shows by its key"):
            expect(self.written["step_keys"]).to(equal(["Browse › List › the Customer opens the list", "Browse › List › every book is listed"]))

        with it("should write the state it keeps at a step under the step's key"):
            expect(self.written["step_states"]).to(equal([
                {"step": "Browse › List › the Customer opens the list", "state": {"page": "list", "sheetOpen": True}}]))

    with context("that names a screen the map does not have"):
        with before.each:
            data = json.loads(self.rendered)
            data["transitions"][0]["to_screen"] = {"name": "Checkout"}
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
