"""A new top-level node made from what a practice's root or area offers in the Knowledge Graph tree, sent through
graph.batch with the arguments the Graph app sends (``NodeCreationsView``: the offered arguments and the name typed):
a Stories epic and increment, a DDD bounded context and a UX screen, each shown where the person looks for it; a new
context written after the last context of its document, never between two; and a name already held, or none, refused in
plain words the page shows (card 9901436dab72)."""

import json
import re

from expects import equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, CONTEXT_FILES, DOCUMENT
from cdd_guidance.practices.stories.model.fixtures.boards_project import BoardsProject
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES as SHOP_FILES, MAP, SLICE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_PRACTICES = "cdd_guidance.practices."
_TOOLSETS = tuple(_PRACTICES + each for each in (
    "stories.model.story_map:Increment",
    "clean_engineering.model.base_class_model:OoadClass",
    "ddd.model.building_blocks:DomainClass",
    "clean_engineering.model.base_class_model:Module",
    "ddd.model.nodes:Aggregate",
    "ddd.model.nodes:BoundedContext",
    "ux.model.ux_map:UxMap",
    "ux.model.nodes:Screen",
))
_FILTER = {"practices": ["stories", "ddd", "ux"]}
_ORDERING, _CATALOGUE = BOOKSHOP.split("## Catalogue")
# The Catalogue context in a domain model of its own, the last context of the tree.
OTHER = "catalogue/.context/domain-model.md"
UX_MAP = "ux/ux.json"
_STORIES = {MAP: SHOP_FILES[MAP], SLICE: SHOP_FILES[SLICE], UX_MAP: json.dumps({"name": "Shop", "screens": [{"name": "Book List"}]}, indent=2) + "\n"}
TWO_DOCUMENTS = {**_STORIES, DOCUMENT: _ORDERING.rstrip() + "\n", OTHER: "# Domain Model\n\n## Catalogue" + _CATALOGUE}
# Each context's own file read beside the one domain model, so the tree lists Catalogue before Ordering, as the
# document does not.
ONE_DOCUMENT = {**_STORIES, DOCUMENT: BOOKSHOP, **CONTEXT_FILES}


def _tree(project: BoardsProject, practice: str) -> dict:
    return next(tree for tree in project.call_from_chat("graph.explorer_trees", filter=_FILTER) if tree["node"]["practice"] == practice)


def _child(entry: dict, label: str) -> dict:
    return next(child for child in entry["children"] if child["label"] == label)


def _offered(entry: dict, label: str) -> dict:
    return next(creation for creation in entry["creations"] if creation["label"] == label)


def _sent(project: BoardsProject, creation: dict, name: str) -> dict:
    """The answer of graph.batch to the edit the Graph app sends when the person types name for creation."""
    return project.call_from_chat("graph.batch", edits=[{"tool": creation["tool"], "arguments": {**creation["arguments"], "name": name}}])


def _refusal(answer: dict) -> str:
    """What the page shows for a batch refused: its refusal in plain words; empty for one made."""
    return next((edit["refusal"] for edit in answer["edits"] if edit.get("failure")), "") if answer["failed"] else ""


def _labels(project: BoardsProject, entry: dict) -> list[str]:
    """The labels under entry once the person opens it."""
    return [child["label"] for child in project.call_from_chat("graph.explorer_branch", node_id=entry["node"]["node_id"], filter=_FILTER)["children"]]


def _headings(text: str) -> list[str]:
    return re.findall(r"^##? .*$", text, re.M)


with description("a top-level node made from what its practice's root offers, sent through graph.batch as the Graph app sends it") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject(TWO_DOCUMENTS, shown_first=MAP, toolsets=_TOOLSETS)
        stories, ddd, ux = (_tree(self.project, practice) for practice in ("stories", "ddd", "ux"))
        self.answers = [
            _sent(self.project, _offered(_child(stories, "Story Map"), "Epic"), "Gift Books"),
            _sent(self.project, _offered(_child(stories, "Increments"), "Increment"), "Gift Wrap"),
            _sent(self.project, _offered(ddd, "Bounded Context"), "Shipping"),
            _sent(self.project, _offered(ux, "Screen"), "Basket"),
        ]
        self.stories, self.ddd, self.ux = (_tree(self.project, practice) for practice in ("stories", "ddd", "ux"))
        self.texts = {file: self.project.text_of(file) for file in (DOCUMENT, OTHER)}

    with after.all:
        self.made.remove()

    with it("should make each node the person names, refusing none"):
        expect([_refusal(answer) for answer in self.answers]).to(equal(["", "", "", ""]))

    with it("should show the new epic last on the Story Map"):
        expect([child["label"] for child in _child(self.stories, "Story Map")["children"]]).to(equal(["Sell Books", "Gift Books"]))

    with it("should show the new increment last under Increments"):
        expect([child["label"] for child in _child(self.stories, "Increments")["children"]]).to(equal(["Walking Skeleton", "Quantities", "Gift Wrap"]))

    with it("should show the new bounded context last at the top of the DDD tree"):
        expect([child["label"] for child in self.ddd["children"]]).to(equal(["Ordering", "Catalogue", "Shipping"]))

    with it("should write the new context after the last context of the document that holds it, before the Event Map"):
        expect(_headings(self.texts[OTHER])).to(equal(["# Domain Model", "## Catalogue", "## Shipping", "## Event Map"]))

    with it("should leave the other domain model as it was"):
        expect(self.texts[DOCUMENT]).to(equal(TWO_DOCUMENTS[DOCUMENT]))

    with it("should show the new screen after the map's last screen, before its context"):
        expect(_labels(self.project, _child(self.ux, "Shop"))).to(equal(["Book List", "Basket", "context"]))


with description("a new bounded context offered where the tree lists the contexts in another order than their document") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject(ONE_DOCUMENT, shown_first=MAP, toolsets=_TOOLSETS)
        ddd = _tree(self.project, "ddd")
        self.listed = [child["label"] for child in ddd["children"]]
        self.answer = _sent(self.project, _offered(ddd, "Bounded Context"), "Shipping")
        self.text = self.project.text_of(DOCUMENT)

    with after.all:
        self.made.remove()

    with it("should list Catalogue before Ordering, as their own files are read"):
        expect(self.listed).to(equal(["Catalogue", "Ordering"]))

    with it("should write the new context after Catalogue, the document's last context, never between two contexts"):
        expect(_headings(self.text)).to(equal(["# Domain Model", "## Ordering | custom", "## Catalogue", "## Shipping", "## Event Map"]))


with description("a top-level node offered under a name its holder already has, or none") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject(TWO_DOCUMENTS, shown_first=MAP, toolsets=_TOOLSETS)
        stories, ddd, ux = (_tree(self.project, practice) for practice in ("stories", "ddd", "ux"))
        offered = [_offered(_child(stories, "Story Map"), "Epic"), _offered(_child(stories, "Increments"), "Increment"), _offered(ddd, "Bounded Context"), _offered(ux, "Screen")]
        held = ["Sell Books", "Walking Skeleton", "Ordering", "Book List"]
        self.held = [_refusal(_sent(self.project, creation, name)) for creation, name in zip(offered, held)]
        self.blank = [_refusal(_sent(self.project, creation, " ")) for creation in offered]
        self.texts = {file: self.project.text_of(file) for file in (MAP, SLICE, DOCUMENT, OTHER, UX_MAP)}

    with after.all:
        self.made.remove()

    with it("should refuse an epic of a name the story map holds, saying so in plain words"):
        expect(self.held[0]).to(equal("new_epic on the story map refused: the story map already holds an epic called Sell Books: the knowledge graph names an epic by its path, so a second one there would be read as the first"))

    with it("should refuse an increment of a name the story map holds, saying so in plain words"):
        expect(self.held[1]).to(equal("new_increment on the story map refused: the story map already holds an increment called Walking Skeleton"))

    with it("should refuse a bounded context of a name the domain holds, saying so in plain words"):
        expect(self.held[2]).to(equal("cannot add a bounded context called Ordering after Catalogue: the domain model already holds a bounded context called Ordering"))

    with it("should refuse a screen of a name the map holds, saying so in plain words"):
        expect(self.held[3]).to(equal("cannot add a screen called Book List under Shop: Shop already holds a screen called Book List"))

    with it("should refuse each node given no name, saying it needs one"):
        expect(self.blank).to(equal([
            "new_epic on the story map refused: an epic needs a name",
            "new_increment on the story map refused: an increment needs a name",
            "cannot add a bounded context after Catalogue: it needs a name",
            "cannot add a screen under Shop: it needs a name",
        ]))

    with it("should leave every file as it was"):
        expect(self.texts).to(equal({file: TWO_DOCUMENTS[file] for file in self.texts}))
