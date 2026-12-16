"""A new top-level node made from what a practice's root or area offers in the Knowledge Graph tree, sent through
graph.batch with the arguments the Graph app sends (``NodeCreationsView``: the offered arguments and the name typed):
a Stories epic and increment, a DDD bounded context and a UX screen, each shown where the person looks for it; a new
context written after the last context of its document, never between two; and a name already held, or none, refused in
plain words the page shows (card 9901436dab72)."""

import json
import re

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ddd.model.domain_on_graph import BOOKSHOP, CONTEXT_FILES, DOCUMENT
from cdd_guidance.practices.stories.model.fixtures.boards_project import BoardsProject
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES as SHOP_FILES, MAP, SCENARIOS, SLICE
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


def _placed(answer: dict) -> list[tuple[str, str, str, str]]:
    """Where the answer of graph.batch says the tree shows each node its edit made: the id of the entry it sits under,
    of the entry before it there, and its own id and file."""
    return [(made["under"], made["after"], made["entry"]["node"]["node_id"], made["entry"]["node"]["source"]["file"]) for made in answer["edits"][0]["made"]]


def _ids(entry: dict, *labels: str) -> list[str]:
    return [entry["node"]["node_id"], *(_child(entry, label)["node"]["node_id"] for label in labels)]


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
        self.renamed = self.project.call_from_chat("graph.batch", edits=[{"tool": "epic.rename", "arguments": {"file": MAP, "read_path": "gift-books", "name": "Gift Cards"}}])

    with after.all:
        self.made.remove()

    with it("should make the epic the person names"):
        expect(self.answers[0]["failed"]).to(equal(False))

    with it("should make the increment the person names"):
        expect(self.answers[1]["failed"]).to(equal(False))

    with it("should make the bounded context the person names"):
        expect(self.answers[2]["failed"]).to(equal(False))

    with it("should make the screen the person names"):
        expect(self.answers[3]["failed"]).to(equal(False))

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

    with context("the answer of each edit, which the tree draws the new node from at once"):
        with it("should place the new epic under the Story Map, after Sell Books, as the node the tree reads"):
            area, before, made = _ids(_child(self.stories, "Story Map"), "Sell Books", "Gift Books")
            expect(_placed(self.answers[0])).to(equal([(area, before, made, MAP)]))

        with it("should place the new increment under Increments, after Quantities, as the node the tree reads"):
            area, before, made = _ids(_child(self.stories, "Increments"), "Quantities", "Gift Wrap")
            expect(_placed(self.answers[1])).to(equal([(area, before, made, SLICE)]))

        with it("should place the new bounded context at the top of the DDD tree, after Catalogue, as the node the tree reads"):
            root, before, made = _ids(self.ddd, "Catalogue", "Shipping")
            expect(_placed(self.answers[2])).to(equal([(root, before, made, OTHER)]))

        with it("should place the new screen under its map, after Book List"):
            shop = self.project.call_from_chat("graph.explorer_branch", node_id=_child(self.ux, "Shop")["node"]["node_id"], filter=_FILTER)
            map_id, before, made = _ids(shop, "Book List", "Basket")
            expect(_placed(self.answers[3])).to(equal([(map_id, before, made, UX_MAP)]))

        with it("should place nothing for an edit that made no node, such as a rename"):
            expect((self.renamed["failed"], _placed(self.renamed))).to(equal((False, [])))

    # Card 8b9213ee7496: the page sent an increment's tools the thin slice it is written in, which they refuse.
    with context("the file each node's tools name it by, which the page sends its edits with"):
        with it("should name the story map for each increment the tree shows, though the thin slice holds it"):
            expect([child["node"]["file_named_by_tools"] for child in _child(self.stories, "Increments")["children"]]).to(equal([MAP, MAP, MAP]))

        with it("should name the story map for the increment an edit made"):
            expect(self.answers[1]["edits"][0]["made"][0]["entry"]["node"]["file_named_by_tools"]).to(equal(MAP))

        with it("should name the file it is read from for any other node, such as a bounded context"):
            expect(_child(self.ddd, "Catalogue")["node"]["file_named_by_tools"]).to(equal(OTHER))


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


# Each name sent for each node kind: one its holder has, the same in other capitals and spacing, none, and punctuation
# only, which gives no name a path could be made of.
_NAMES = {
    "Epic": ("Sell Books", "  sell   BOOKS ", " ", "!?."),
    "Increment": ("Walking Skeleton", "WALKING  skeleton", " ", "--"),
    "Bounded Context": ("Ordering", "  ORDERING ", " ", "#!"),
    "Screen": ("Book List", "book   LIST", " ", "..."),
}


with description("a top-level node offered under a name its holder already has, or none") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject(TWO_DOCUMENTS, shown_first=MAP, toolsets=_TOOLSETS)
        stories, ddd, ux = (_tree(self.project, practice) for practice in ("stories", "ddd", "ux"))
        offered = {"Epic": _offered(_child(stories, "Story Map"), "Epic"), "Increment": _offered(_child(stories, "Increments"), "Increment"), "Bounded Context": _offered(ddd, "Bounded Context"), "Screen": _offered(ux, "Screen")}
        changes = len(self.project.changes)
        self.refused = {kind: [_refusal(_sent(self.project, offered[kind], name)) for name in names] for kind, names in _NAMES.items()}
        self.changes_kept = len(self.project.changes) - changes
        self.texts = {file: self.project.text_of(file) for file in (MAP, SLICE, DOCUMENT, OTHER, UX_MAP)}

    with after.all:
        self.made.remove()

    with context("an epic"):
        with it("should be refused under a name the story map holds, in plain words"):
            expect(self.refused["Epic"][0]).to(equal("the story map already holds an epic called Sell Books"))

        with it("should be refused under that name in other capitals and spacing"):
            expect(self.refused["Epic"][1]).to(equal("the story map already holds an epic called Sell Books"))

        with it("should be refused with no name, saying it needs one"):
            expect(self.refused["Epic"][2]).to(equal("an epic needs a name"))

        with it("should be refused with a name of punctuation only, saying it needs one"):
            expect(self.refused["Epic"][3]).to(equal("an epic needs a name"))

    with context("an increment"):
        with it("should be refused under a name the story map holds, in plain words"):
            expect(self.refused["Increment"][0]).to(equal("the story map already holds an increment called Walking Skeleton"))

        with it("should be refused under that name in other capitals and spacing"):
            expect(self.refused["Increment"][1]).to(equal("the story map already holds an increment called Walking Skeleton"))

        with it("should be refused with no name, saying it needs one"):
            expect(self.refused["Increment"][2]).to(equal("an increment needs a name"))

        with it("should be refused with a name of punctuation only, saying it needs one"):
            expect(self.refused["Increment"][3]).to(equal("an increment needs a name"))

    with context("a bounded context"):
        with it("should be refused under a name the domain model holds, in plain words"):
            expect(self.refused["Bounded Context"][0]).to(equal("cannot add a bounded context called Ordering after Catalogue: the domain model already holds a bounded context called Ordering"))

        with it("should be refused under that name in other capitals and spacing"):
            expect(self.refused["Bounded Context"][1]).to(equal("cannot add a bounded context called ORDERING after Catalogue: the domain model already holds a bounded context called Ordering"))

        with it("should be refused with no name, saying it needs one"):
            expect(self.refused["Bounded Context"][2]).to(equal("cannot add a bounded context after Catalogue: it needs a name"))

        with it("should be refused with a name of punctuation only, saying it needs one"):
            expect(self.refused["Bounded Context"][3]).to(equal("cannot add a bounded context after Catalogue: it needs a name"))

    with context("a screen"):
        with it("should be refused under a name the map holds, in plain words"):
            expect(self.refused["Screen"][0]).to(equal("cannot add a screen called Book List under Shop: Shop already holds a screen called Book List"))

        with it("should be refused under that name in other capitals and spacing"):
            expect(self.refused["Screen"][1]).to(equal("cannot add a screen called book LIST under Shop: Shop already holds a screen called Book List"))

        with it("should be refused with no name, saying it needs one"):
            expect(self.refused["Screen"][2]).to(equal("cannot add a screen under Shop: it needs a name"))

        with it("should be refused with a name of punctuation only, saying it needs one"):
            expect(self.refused["Screen"][3]).to(equal("cannot add a screen under Shop: it needs a name"))

    with it("should leave every file as it was"):
        expect(self.texts).to(equal({file: TWO_DOCUMENTS[file] for file in self.texts}))

    with it("should keep no change in the change log"):
        expect(self.changes_kept).to(equal(0))


with description("a top-level node sent for a node the graph no longer holds") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject(TWO_DOCUMENTS, shown_first=MAP, toolsets=_TOOLSETS)
        creation = _offered(_tree(self.project, "ddd"), "Bounded Context")
        self.answer = _sent(self.project, {**creation, "arguments": {**creation["arguments"], "read_path": "returns"}}, "Shipping")

    with after.all:
        self.made.remove()

    with it("should answer the failure by its kind, for the failure pane"):
        expect(self.answer["edits"][0]["failure"].split(":")[0]).to(equal("PersistentNodeNotFound"))

    with it("should answer no refusal, since the failure is not one meant for the person"):
        expect(self.answer["edits"][0]["refusal"]).to(equal(""))


with description("a top-level node refused by a refusal not written for the person") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject({**TWO_DOCUMENTS, SCENARIOS: SHOP_FILES[SCENARIOS]}, shown_first=MAP, toolsets=_TOOLSETS)
        # A scenarios file keeps no increments, so the story map's own refusal, which names its tool, answers it.
        self.answer = _sent(self.project, {"tool": "story-map.new_increment", "arguments": {"file": SCENARIOS}}, "Gift Wrap")
        self.named = _sent(self.project, _offered(_child(_tree(self.project, "stories"), "Increments"), "Increment"), "walking skeleton")
        self.added = _sent(self.project, _offered(_tree(self.project, "ux"), "Screen"), "Book List")

    with after.all:
        self.made.remove()

    with it("should answer the refusal by its kind, for the failure pane"):
        expect(self.answer["edits"][0]["failure"].split(":")[0]).to(equal("StoryMapEditRefused"))

    with it("should answer no refusal for the person"):
        expect(self.answer["edits"][0]["refusal"]).to(equal(""))

    with it("should still answer a name refused in words written for the person"):
        expect(_refusal(self.named)).to(equal("the story map already holds an increment called Walking Skeleton"))

    with it("should answer a node add refused in words written for the person, as a name refused is"):
        expect(self.added["edits"][0]["refusal"]).to(equal("cannot add a screen called Book List under Shop: Shop already holds a screen called Book List"))
