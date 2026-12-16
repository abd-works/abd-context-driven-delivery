"""What the graph answers of a story map's nodes (``graph.editable_facts``) is what their tools take: on one Bookshop,
each value given back to the tool the answer names, with the arguments it gives, is taken and changes no file."""

import json

from expects import be_empty, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import EPIC, FILES, FIRST, MAP, MODEL, ONE_BOOK, SCENARIOS, SLICE, STORY, Shop
from harness.installation.data_class import data_of
from space.session.spec_support.spec_folders import SPEC_FOLDERS

EVIDENCE = "### Evidence\n\n| Source | Note |\n|--------|------|\n| `shop/cart.py` | adds a Book |\n"

# One node of each kind the story map and its scenarios hold.
NODES = (EPIC, STORY, FIRST, ONE_BOOK, f"{ONE_BOOK}/step-1", f"{STORY}/tiny-tales")


def _refused(shop: Shop, node_id: str) -> list[str]:
    """Each value of the node its tool did not take back, with why."""
    refused = []
    for fact in data_of(shop.graph.editable_facts(node_id)):
        given = json.dumps(fact["value"]) if fact["is_sent_as_json"] else fact["value"]
        try:
            shop.call(fact["tool"], **fact["arguments"], **{fact["value_argument"]: given})
        except Exception as failure:  # noqa: BLE001 - the example shows it
            refused.append(f"{fact['tool']} of {fact['name']}: {failure}")
    return refused


with description("the values of a story map's nodes, each given back to the tool that writes it") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        files = {file: FILES[file] for file in (MAP, SLICE, MODEL, SCENARIOS)}
        # A heading edit links a story to the scenarios file it heads, so the map starts with that link made.
        files[MAP] = files[MAP].replace("--> Add Book To Cart", f"--> [Add Book To Cart](../{SCENARIOS}#story-add-book-to-cart)")
        # Evidence written as a table, as 225 of this repository's 234 Evidence sections are.
        files[SCENARIOS] = files[SCENARIOS].replace("### Domain terms\n", f"{EVIDENCE}\n### Domain terms\n", 1)
        shop = Shop(files)
        shop.graph.reads.open_files([shop.root / file for file in files])
        held = {node.path: node.node_id for node in shop.graph.practices.named("stories").reading.in_graph.nodes()}
        self.asked = [path for path in NODES if path in held]
        self.refused = [why for path in self.asked for why in _refused(shop, held[path])]
        self.changed = [file for file in files if shop.text(file) != files[file]]
        story_facts = {fact["name"]: fact for fact in data_of(shop.graph.editable_facts(held[STORY]))}
        self.evidence = story_facts["evidence"]["value"]
        story = {"file": MAP, "read_path": STORY}
        for tool, other, given_back in (("story.change_kind", {"kind": "system"}, {"kind": "user"}), ("story.change_actor", {"actor": "Clerk"}, {"actor": "Customer"})):
            shop.call(tool, **story, **other)
            shop.call(tool, **story, **given_back)
        self.map_given_back = shop.text(MAP)

    with after.all:
        self.made.remove()

    with it("should ask a node of each kind"):
        expect(self.asked).to(equal(list(NODES)))

    with it("should be taken by its tool"):
        expect(self.refused).to(be_empty)

    with it("should leave every file as it was"):
        expect(self.changed).to(be_empty)

    with it("should answer a story's Evidence table by its rows"):
        expect(self.evidence).to(equal(["`shop/cart.py` | adds a Book"]))

    with it("should keep a story's link to its scenarios file once its kind and its actor are changed and changed back"):
        expect(self.map_given_back).to(equal(FILES[MAP].replace("--> Add Book To Cart", f"--> [Add Book To Cart](../{SCENARIOS}#story-add-book-to-cart)")))
