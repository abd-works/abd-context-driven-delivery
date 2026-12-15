"""The knowledge graph a design canvas carries in its own folder (``project/graph.js``) holds only what the canvas's
pages read (card 3c1f8a1a79d6): the story map's epics, stories, scenarios, steps and examples, each with the path a
comment's anchor names it by and a step with the words and keyword the canvas showed; the UX map's screens and
interactions that show them; and each class whose card or examples table a step's term opens, with that card and table
alone. This repository's canvas carried the whole graph, 75 MB, which an artifact cannot publish (32 MiB a file)."""

import json

from expects import be_empty, be_true, contain, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.story_tree import STORY_MAP_TYPES
from cdd_guidance.practices.ux.model.claude_design.fixtures.linked_terms_project import (
    ADD_OPERATION, CART_CARD, LINE_CARD, LINES_PROPERTY, PRACTICES, STORY_MAP, UX_MAP, LinkedTermsProject)
from harness.graph.graph import Graph


def _document(script: str) -> dict:
    return json.loads(script[len("window.CanvasGraph = "):].rstrip().rstrip(";"))


def _nodes(document: dict, practice: str) -> list:
    return (document["practices"].get(practice) or {}).get("nodes", [])


with description("the knowledge graph a design canvas carries beside its pages") as self:
    with before.all:
        self.project = LinkedTermsProject()
        self.carried = _document(self.project.graph_script())
        self.ids = {node["node_id"] for practice in self.carried["practices"].values() for node in practice["nodes"]}

    with after.all:
        self.project.remove()

    with it("should carry of the story map only its epics, stories, scenarios, steps and examples"):
        expect({node["type"] for node in _nodes(self.carried, "stories")} - STORY_MAP_TYPES).to(be_empty)

    with it("should carry every step of the story map"):
        expect(len([node for node in _nodes(self.carried, "stories") if node["type"] in ("Given", "When", "Then")])).to(equal(7))

    with it("should keep on each step only the path, words and keyword the canvas showed it with"):
        steps = [node for node in _nodes(self.carried, "stories") if node["type"] in ("Given", "When", "Then")]
        expect({key for node in steps for key in node["facts"]} - {"path", "text", "keyword"}).to(be_empty)

    with it("should keep on every other node of the story map only its path"):
        others = [node for node in _nodes(self.carried, "stories") if node["type"] not in ("Given", "When", "Then")]
        expect({key for node in others for key in node["facts"]}).to(equal({"path"}))

    with it("should carry the UX map's screen"):
        expect([node["name"] for node in _nodes(self.carried, "ux") if node["type"] == "Screen"]).to(equal(["Plan catalog"]))

    with it("should carry each class whose card a step's term opens"):
        expect(self.ids).to(contain(CART_CARD, LINE_CARD))

    with it("should keep on each class only its card and its examples table"):
        classes = [node for node in _nodes(self.carried, "ddd")]
        expect({key for node in classes for key in node["facts"]} - {"card", "examples"}).to(be_empty)

    with it("should carry no operation or property of a class, which its card already shows"):
        expect([each for each in (ADD_OPERATION, LINES_PROPERTY) if each in self.ids]).to(be_empty)

    with it("should carry each edge only between two nodes it carries"):
        edges = [edge for practice in self.carried["practices"].values() for edge in practice["edges"]]
        expect(all(edge["parent"] in self.ids and edge["child"] in self.ids for edge in edges)).to(be_true)

    with it("should carry the edges that hold the story map's tree"):
        kinds = {edge["kind"] for edge in self.carried["practices"]["stories"]["edges"]}
        expect(kinds).to(contain("decomposedInto", "scenarios", "steps"))


_PAY_SCENARIOS = "story_tests/pay/pay-cart/pay_cart_story.test.md"
_RECEIPT_CARD = "ddd:Entity:.context/domain-model.md:Receipt"


class _TwoEpicsProject(LinkedTermsProject):
    """The linked terms project with a second epic, Pay, whose one step links Receipt, a class no step of Onboard A
    Customer links, and a UX map whose scope links Onboard A Customer alone."""

    domain_model = LinkedTermsProject.domain_model + "\n#### Receipt <<Entity>>\n\nWhat a paid cart leaves.\n"

    def __init__(self) -> None:
        super().__init__()
        self._write(".context/story-map.md", STORY_MAP + f"\n# (E) Pay\n\n### (S) Customer --> [Pay Cart](../{_PAY_SCENARIOS})\n")
        self._write(_PAY_SCENARIOS, "## Story: Pay Cart\n\n#### Scenario: Pay the cart\n\n"
                                    "*Given* the Customer holds a ++[receipt](../../../.context/domain-model.md#receipt-entity)++\n")
        self._write("ux/ux.json", json.dumps({**UX_MAP, "scope": "[Onboard A Customer](#onboard-a-customer)"}, indent=2))
        self.graph = Graph()
        self.graph.load_working_copy(str(self.root), {key: str(self.root) for key in PRACTICES}, force=True)


with description("the knowledge graph a design canvas carries, for a UX map whose scope links one of two epics") as self:
    with before.all:
        self.project = _TwoEpicsProject()
        self.carried = _document(self.project.graph_script())
        self.ids = {node["node_id"] for practice in self.carried["practices"].values() for node in practice["nodes"]}

    with after.all:
        self.project.remove()

    with it("should carry the story map of that epic alone"):
        expect({node["facts"]["path"].split("/", 1)[0] for node in _nodes(self.carried, "stories")}).to(equal({"onboard-a-customer"}))

    with it("should carry no class only a step of the other epic links"):
        expect(self.ids).not_to(contain(_RECEIPT_CARD))

    with it("should carry each class a step of that epic links"):
        expect(self.ids).to(contain(CART_CARD, LINE_CARD))
