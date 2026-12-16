"""A screen of a UX map kept as the knowledge graph's slice, and the steps it shows on its own beside its stories and
scenarios (its ``showsSteps`` edges), linked and taken out by ``link`` and ``unlink`` (card a5fe2dd2070c). The
case is pml-web's: its pay-and-subscribe screen showed the When and the last step of the Then that answers it, and no
link to the Then itself, which the interaction of the screen's button already carries out; no tool could add it."""

import inspect
import json
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.json.nodes import JsonControl, JsonScreen, JsonUxMap
from cdd_guidance.practices.ux.model.slice_links import SliceLinks
from harness.graph.change_log import NodeChange
from harness.graph.graph import Graph
from harness.graph.node_links import LinkNotHeld, LinkNotWritable
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY = "place-order/pay-and-subscribe"
_DONE = f"{_STORY}/onboarding-is-already-done"
_FAILS = f"{_STORY}/order-fails"
_KEY = "Pay And Subscribe › Onboarding is already done"
# The link pml-web's chat gave the tool, word for word.
_REJECTED = f"[Onboarding is already done › the product order is rejected as already existing](#{_DONE}/step-3)"
_STAYS = f"[{_KEY} › the placed product order stays](#{_DONE}/step-3/step-1)"
_PAYS = f"[{_KEY} › the Customer pays and subscribes again](#{_DONE}/step-2)"
_UNPAIRED = f"[Pay And Subscribe › Order fails › the order is kept](#{_FAILS}/step-3)"
_GONE = f"[{_KEY} › gone](#{_DONE}/step-9)"
_STORY_FILE = "tests/story_tests/place-order/pay-and-subscribe/pay_and_subscribe_story.test.md"
_SCENARIOS = (
    "# Sub-epic: Place Order\n\n## Story: Pay And Subscribe\n\n#### Scenario: Onboarding is already done\n\n"
    "*Given* the customer profile already placed this product order  \n\n"
    "*When* the **Customer** pays and subscribes again  \n\n"
    "*Then* the product order is rejected as already existing  \n  *And* the placed product order stays  \n\n"
    "#### Scenario: Order fails\n\n*Given* a cart  \n*When* the **Customer** pays  \n*Then* the order is kept  \n"
)
_FILES = {
    ".context/config.json": json.dumps({"practice_folders": {"stories": "tests", "ux": "ux"}}),
    "tests/.context/story-map.md": "# (E) Place Order\n## (S) Customer --> Pay And Subscribe\n",
    _STORY_FILE: _SCENARIOS,
}
_MAP = {"name": "Shop", "screens": [
    {"name": "pay-and-subscribe", "shows": [f"[Pay And Subscribe](#{_STORY})"], "state": {"page": "pay"}, "regions": [
        {"name": "pay now", "controls": [{"name": "Pay and subscribe", "control_type": "button", "interactions": [
            {"name": "pays again", "trigger": "", "effect": "", "destination": None, "pair": {"when": _PAYS, "thens": [_REJECTED, _STAYS]}}]}]}]},
    {"name": "plans", "state": {"page": "plans"}, "regions": []},
]}
_SCREEN = "pay-and-subscribe"
_BUTTON = "Pay and subscribe"


class _Shop:
    """The shop's story map and scenarios and its UX map, in a project of its own, read into one graph: the map kept
    as the graph's slice, its screen showing the When and the And by edges that keep the screen's state and no step
    path, as pml-web's map holds them, or as the nested document."""

    def __init__(self, sliced: bool = True) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        for relative, text in {**_FILES, "ux/ux.json": JsonUxMap().parse(json.dumps(_MAP)).save()}.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        self.read_again()
        if sliced:
            self._kept_as_slice()

    def _kept_as_slice(self) -> None:
        held = UxGraphSlice(self.graph).of_file("ux/ux.json")
        edges = held["practices"]["ux"]["edges"]
        pair = {edge["facts"]["step_path"][0]: edge["child"] for edge in edges if edge["kind"] in ("whenStep", "thenSteps")}
        edges += [{"parent": "ux:Screen:ux/ux.json:pay-and-subscribe", "child": pair[path], "kind": "showsSteps", "order": 7,
                   "display": "relationship", "facts": {"state": [state]}}
                  for path, state in ((f"{_DONE}/step-2", '{"start": "payment"}'), (f"{_DONE}/step-3/step-1", '{"start": "done"}'))]
        self.write("ux/ux.json", json.dumps(held, indent=2, ensure_ascii=False) + "\n")
        # Written once by a tool, so the file reads as each write of the slice leaves it.
        self.read_again().call(JsonScreen, "plans", "edit_field", "layout", "one column")

    def write(self, relative: str, text: str) -> None:
        (self.root / relative).write_text(text, encoding="utf-8")

    def read_again(self) -> "_Shop":
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["stories", "ux"], [str(self.root / "tests"), str(self.root / "ux")])
        return self

    def close(self) -> None:
        self._folder.cleanup()

    @property
    def text(self) -> str:
        return (self.root / "ux/ux.json").read_text(encoding="utf-8")

    def node(self, name: str):
        return next(node for node in self.graph.practices.named("ux").reading.in_graph.nodes() if node.name == name and node.type in ("Screen", "Control"))

    def tool(self, kind: type, name: str):
        return kind.from_graph_node(self.node(name), self.graph.practices.named("ux"), "ux/ux.json")

    def call(self, kind: type, name: str, operation: str, *arguments):
        """operation of the node called name, as its tool makes it, unlogged."""
        node = self.tool(kind, name)
        return inspect.unwrap(getattr(type(node), operation))(node, *arguments)

    def shown_steps(self, name: str = _SCREEN) -> list[str]:
        """The place in its scenario of each step the node called name shows, as the graph holds it."""
        return sorted(edge.child.path.removeprefix(f"{_DONE}/") for edge in self.graph.edges.from_parent("showsSteps", self.node(name)))

    def edges(self) -> list[dict]:
        return [edge for edge in json.loads(self.text)["practices"]["ux"]["edges"] if edge["kind"] == "showsSteps"]

    def edge_at(self, path: str) -> dict | None:
        return next((edge for edge in self.edges() if edge["facts"]["step_path"] == [path]), None)


def _lines_added(before: str, after: str) -> list[str]:
    """The lines after holds that before does not, once every line of before is found in after in its order."""
    left = iter(after.splitlines())
    added = []
    for line in before.splitlines():
        for found in left:
            if found == line:
                break
            added.append(found)
        else:
            raise AssertionError(f"line lost or moved: {line}")
    return added + list(left)


with description("a screen of a UX map kept as the knowledge graph's slice, showing a When and the And under its Then"):
    with context("that is given the Then, which an interaction of its button carries out"):
        with before.all:
            self.shop = _Shop()
            self.before = self.shop.text
            self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _REJECTED)

        with after.all:
            self.shop.close()

        with it("should show the Then beside the steps it showed"):
            expect(self.shop.shown_steps()).to(equal(["step-2", "step-3", "step-3/step-1"]))

        with it("should write the link as the slice keeps every link to a step, named from the Stories folder, with its step's path"):
            expect(self.shop.edge_at(f"{_DONE}/step-3")).to(equal({
                "parent": "ux:Screen:ux/ux.json:pay-and-subscribe",
                "child": next(edge["child"] for edge in json.loads(self.shop.text)["practices"]["ux"]["edges"]
                              if edge["kind"] == "thenSteps" and edge["facts"]["step_path"] == [f"{_DONE}/step-3"]),
                "kind": "showsSteps", "order": 7, "display": "relationship", "facts": {"step_path": [f"{_DONE}/step-3"]}}))

        with it("should change no other line of the file"):
            added = _lines_added(self.before, self.shop.text)
            expect((len(added), sum("showsSteps" in line for line in added))).to(equal((12, 1)))

        with it("should keep where the screen is on each link it held"):
            expect(self.shop.edge_at(f"{_DONE}/step-3/step-1")["facts"]["state"]).to(equal(['{"start": "done"}']))

    with context("that is given the Then twice, then read again and written again"):
        with before.all:
            self.shop = _Shop()
            self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _REJECTED)
            self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", f"{_DONE}/step-3")
            self.written = self.shop.text
            self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _REJECTED)
            self.again = self.shop.text
            self.shop.read_again()

        with after.all:
            self.shop.close()

        with it("should keep one link to it"):
            expect(self.again).to(equal(self.written))

        with it("should hold the same steps once read again"):
            expect(self.shop.shown_steps()).to(equal(["step-2", "step-3", "step-3/step-1"]))

        with it("should keep no link of the map stale"):
            expect(SliceLinks.of_file(self.shop.graph, "ux/ux.json").stale).to(equal([]))

        with it("should write the file the same from what the read holds"):
            expect(UxGraphSlice(self.shop.graph).text_of("ux/ux.json")).to(equal(self.written))

    with context("whose added Then is taken out again"):
        with before.all:
            self.shop = _Shop()
            self.before = self.shop.text
            self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _REJECTED)
            self.shop.call(JsonScreen, _SCREEN, "unlink", "showsSteps", _REJECTED)

        with after.all:
            self.shop.close()

        with it("should leave the file as it was before the Then was added"):
            expect(self.shop.text).to(equal(self.before))

        with it("should show the steps it showed before"):
            expect(self.shop.shown_steps()).to(equal(["step-2", "step-3/step-1"]))

    with context("whose link to the When is pointed at the Then"):
        with before.all:
            self.shop = _Shop()
            self.shop.call(JsonScreen, _SCREEN, "relink", "showsSteps", f"{_DONE}/step-2", f"{_DONE}/step-3")

        with after.all:
            self.shop.close()

        with it("should show the Then and no more the When"):
            expect(self.shop.shown_steps()).to(equal(["step-3", "step-3/step-1"]))

    with context("with its Then reworded once it was added"):
        with before.all:
            self.shop = _Shop()
            self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _REJECTED)
            self.shop.write(_STORY_FILE, _SCENARIOS.replace("rejected as already existing", "refused"))
            self.shop.read_again()

        with after.all:
            self.shop.close()

        with it("should follow the step by its path to its new words"):
            expect(self.shop.shown_steps()).to(equal(["step-2", "step-3", "step-3/step-1"]))

    with context("given its story's scenario and then the Then"):
        with before.all:
            self.shop = _Shop()
            self.shop.call(JsonScreen, _SCREEN, "link", "shows_scenarios", _DONE)
            self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _REJECTED)

        with after.all:
            self.shop.close()

        with it("should show the scenario"):
            expect([edge.child.name for edge in self.shop.graph.edges.from_parent("shows_scenarios", self.shop.node(_SCREEN))]).to(equal(["Onboarding is already done"]))

        with it("should show the Then"):
            expect(self.shop.shown_steps()).to(contain("step-3"))

    with context("with a step shown by an old link, its step reworded since"):
        with before.all:
            self.shop = _Shop()
            self.old = self.shop.edge_at(f"{_DONE}/step-3/step-1")["child"]
            held = json.loads(self.shop.text)
            for edge in held["practices"]["ux"]["edges"]:
                if edge["kind"] == "showsSteps":
                    edge["facts"].pop("step_path")
            self.shop.write("ux/ux.json", json.dumps(held, indent=2, ensure_ascii=False) + "\n")
            self.shop.write(_STORY_FILE, _SCENARIOS.replace("the placed product order stays", "the first order stays"))
            self.shop.read_again()
            self.stale = SliceLinks.of_file(self.shop.graph, "ux/ux.json").stale
            self.shop.call(JsonScreen, _SCREEN, "unlink", "showsSteps", self.old)

        with after.all:
            self.shop.close()

        with it("should hold the link stale under its old id"):
            expect(len(self.stale)).to(equal(1))

        with it("should take the stale link off, named by its old id"):
            expect([edge["child"] for edge in self.shop.edges()]).not_to(contain(self.old))

        with it("should keep no link of the map stale"):
            expect(SliceLinks.of_file(self.shop.graph, "ux/ux.json").stale).to(equal([]))

        with it("should keep the step it still shows"):
            expect(self.shop.shown_steps()).to(equal(["step-2"]))

    with context("asked for what it cannot do"):
        with before.all:
            self.shop = _Shop()
            self.before = self.shop.text

        with after.all:
            expect(self.shop.text).to(equal(self.before))
            self.shop.close()

        with it("should refuse a path that names nothing, naming the path"):
            expect(lambda: self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _GONE)).to(raise_error(LinkNotWritable, contain("no node is at")))

        with it("should refuse a step no interaction of the screen carries out, naming the tool that pairs it"):
            expect(lambda: self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _UNPAIRED)).to(raise_error(LinkNotWritable, contain("screen.new_interaction")))

        with it("should refuse to take out a step it does not show"):
            expect(lambda: self.shop.call(JsonScreen, _SCREEN, "unlink", "showsSteps", _REJECTED)).to(raise_error(LinkNotHeld, contain(f"{_DONE}/step-3/step-1")))

with description("a control of a UX map kept as the knowledge graph's slice"):
    with context("that is given a step its own interaction carries out"):
        with before.all:
            self.shop = _Shop()
            self.shop.call(JsonControl, _BUTTON, "link", "showsSteps", _REJECTED)
            self.shown = self.shop.shown_steps(_BUTTON)
            self.shop.call(JsonControl, _BUTTON, "unlink", "showsSteps", _REJECTED)

        with after.all:
            self.shop.close()

        with it("should show the step"):
            expect(self.shown).to(equal(["step-3"]))

        with it("should show it no more once it is taken out"):
            expect(self.shop.shown_steps(_BUTTON)).to(equal([]))

with description("a screen of a UX map kept as the nested JSON document"):
    with before.all:
        self.shop = _Shop(sliced=False)
        self.before = self.shop.text

    with after.all:
        self.shop.close()

    with it("should refuse a step, saying a nested map shows one only through an interaction's pair"):
        expect(lambda: self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _REJECTED)).to(raise_error(LinkNotWritable, contain("only in the When→Then pair")))

    with it("should write no line"):
        expect(self.shop.text).to(equal(self.before))

with description("a step added to a screen of a map kept as the graph's slice, in the map's other formats"):
    with before.all:
        self.shop = _Shop()
        self.screen = self.shop.tool(JsonScreen, _SCREEN)

    with after.all:
        self.shop.close()

    with it("should be left out by the drawing, the board and the mockup's page, which hold no step on its own"):
        added = NodeChange("ux", self.screen._graph_node.path, "ux/ux.json", "link", {"relation": "showsSteps", "target": _REJECTED}, node_name=_SCREEN)
        expect([self.screen.edit_left_out_by(format, added) for format in ("drawio", "claude_artifact", "html")]).to(equal([True, True, True]))

    with it("should not be left out when it is a scenario, which they draw"):
        added = NodeChange("ux", self.screen._graph_node.path, "ux/ux.json", "link", {"relation": "shows_scenarios", "target": _DONE}, node_name=_SCREEN)
        expect(self.screen.edit_left_out_by("drawio", added)).to(equal(False))

with description("a map kept as the graph's slice, drawn as the nested map every other format is written from"):
    with before.all:
        self.shop = _Shop()
        self.paired = UxGraphSlice(self.shop.graph).ux_map_of("ux/ux.json").unwritten_links
        self.shop.call(JsonScreen, _SCREEN, "link", "showsSteps", _REJECTED)
        self.shop.call(JsonControl, _BUTTON, "remove_interaction", "pays again")
        self.unpaired = UxGraphSlice(self.shop.graph).ux_map_of("ux/ux.json").unwritten_links

    with after.all:
        self.shop.close()

    with it("should name no step it shows that an interaction carries out, since the pair carries it"):
        expect(self.paired).to(equal([]))

    with it("should name each step it shows that no interaction carries out as left out"):
        expect([_DONE in warning and "step" in warning for warning in self.unpaired]).to(equal([True, True, True]))
