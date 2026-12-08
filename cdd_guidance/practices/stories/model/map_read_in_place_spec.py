"""A story map changed outside the knowledge graph, as by hand or by another tool, read again in place: each epic,
sub-epic and story the file still writes keeps its node and takes its lines and facts as the file now holds them, a
node the file no longer writes goes, one it writes anew is added, and one it writes under another epic goes there with
the nodes under it, reading no other file. A change the map alone cannot say, such as a story moved under an epic the
file writes anew, is left to a read of the map with its story files."""


import shutil

from expects import be_false, be_true, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.bookshop_project import BookshopProject
from cdd_guidance.practices.stories.model.map_read_in_place import MapReadInPlace
from cdd_guidance.practices.stories.model.story_map import ACTORS_FACT

_MAP = ".context/story-map.md"
_MAP_TYPES = ("Epic", "SubEpic", "Story")


def _changed(project: BookshopProject, old: str, new: str) -> bool:
    """Change the project's story map outside the graph, old written as new, and read it again in place; whether the
    graph took it there."""
    path = project.root / _MAP
    path.write_text(path.read_text(encoding="utf-8").replace(old, new, 1), encoding="utf-8")
    return _read_in_place(project)


def _read_in_place(project: BookshopProject) -> bool:
    """Read the project's story map again in place, and then the story files it names to be read again by themselves,
    as an edit that finds its map changed outside does; whether the graph took the map in place."""
    read = MapReadInPlace(project.stories, _MAP)
    taken = read.taken(project.graph.practices.named("stories"))
    project.story_files = [path.relative_to(project.root).as_posix() for path in read.story_files]
    if taken and read.story_files:
        project.graph.reads.refresh([str(path) for path in read.story_files], apart=False, checks=False)
    return taken


def _moved(project: BookshopProject, heading: str, after: str, written: str) -> bool:
    """Take heading out of the project's story map and write written below the line after, outside the graph, and read
    the map again in place; whether the graph took it there. The project keeps the node moved as ``moved``."""
    path = project.root / _MAP
    name = heading.split("--> ")[1].split("](")[0].strip("[\n")
    project.moved = next(iter(project.node_named("Story", name, _MAP)), None)
    text = path.read_text(encoding="utf-8").replace(heading, "", 1)
    path.write_text(text.replace(after, after + written, 1), encoding="utf-8")
    return _read_in_place(project)


def _map_nodes(project: BookshopProject) -> list:
    return [node for kind in _MAP_TYPES for node in project.stories.nodes(kind) if node.source.file == _MAP]


def _misplaced(project: BookshopProject) -> list[str]:
    """The map's nodes whose first line is not the heading that names them."""
    lines = (project.root / _MAP).read_text(encoding="utf-8").splitlines()
    return [node.name for node in _map_nodes(project) if node.name not in lines[node.source.start_line - 1]]


def _stories_under(project: BookshopProject, epic: str) -> list[str]:
    held = project.node_named("SubEpic", epic, _MAP) or project.node_named("Epic", epic, _MAP)
    return [edge.child.name for edge in project.stories.edge_index.from_parent("decomposedInto", held[0])]


class _ReadWith(BookshopProject):
    """The Bookshop project loaded with the story map and story tests another copy of it holds now."""

    def __init__(self, copied: BookshopProject) -> None:
        self._copied = copied
        super().__init__()

    def _load(self, files, practices) -> None:
        (self.root / _MAP).write_text((self._copied.root / _MAP).read_text(encoding="utf-8"), encoding="utf-8")
        shutil.rmtree(self.root / "story_tests")
        shutil.copytree(self._copied.root / "story_tests", self.root / "story_tests")
        super()._load(files, practices)


# Loading the Bookshop project takes about a second, so the file loads it once and each context changes its story map
# further: the map read in place last is compared with a load of the map as it then reads.
with description("a story map changed outside the knowledge graph") as self:
    with before.all:
        self.project = BookshopProject()

    with context("that has a paragraph put in above its first epic"):
        with before.all:
            self.taken = _changed(self.project, "# (E) Browse Books", "A line.\n\nAnother line.\n\n# (E) Browse Books")

        with it("should be taken in place"):
            expect(self.taken).to(be_true)

        with it("should place each node on the heading that names it"):
            expect(_misplaced(self.project)).to(equal([]))

    with context("that has an epic's description written anew"):
        with before.all:
            self.taken = _changed(self.project, "A Customer finds a Book to buy.", "A Customer finds the Book they want.")

        with it("should give the epic its new description"):
            epic = self.project.node_named("Epic", "Browse Books", _MAP)[0]
            expect(epic.facts.get("description_text") or getattr(epic, "description_text", "")).to(equal("A Customer finds the Book they want."))

    with context("that has a story's actor changed"):
        with before.all:
            self.taken = _changed(self.project, "## (S) Shop Clerk --> Add Book", "## (S) Customer --> Add Book")

        with it("should give the story its new actor"):
            story = self.project.node_named("Story", "Add Book", _MAP)[0]
            expect(story.facts.get(ACTORS_FACT)).to(equal(["Customer"]))

    with context("that has two stories of an epic swapped"):
        with before.all:
            self.taken = _changed(self.project, "## (S) Customer --> View Book\n## (S) Customer --> Filter Books", "## (S) Customer --> Filter Books\n## (S) Customer --> View Book")

        with it("should hold the epic's stories in the order the file writes them"):
            expect(_stories_under(self.project, "Browse Books")).to(equal(["Search Books", "Filter Books", "View Book", "Add Book"]))

        with it("should place each node on the heading that names it"):
            expect(_misplaced(self.project)).to(equal([]))

    with context("that has a story added under an epic"):
        with before.all:
            self.taken = _changed(self.project, "## (S) Shop Clerk --> Mark Order Shipped", "## (S) Shop Clerk --> Mark Order Shipped\n## (S) Shop Clerk --> Print Packing Slip")

        with it("should be taken in place"):
            expect(self.taken).to(be_true)

        with it("should hold the story under its epic, where the file writes it"):
            expect(_stories_under(self.project, "Fulfil Order")).to(equal(["Pack Order", "Create Shipment", "Mark Order Shipped", "Print Packing Slip", "Track Shipment"]))

    with context("that has an epic added with its stories"):
        with before.all:
            self.taken = _changed(self.project, "\n---\n\n## Scope boundary", "\n# (E) Return Books\n\n## (S) Customer --> Request Return\n## (S) Shop Clerk --> Accept Return\n\n---\n\n## Scope boundary")

        with it("should be taken in place"):
            expect(self.taken).to(be_true)

        with it("should hold the epic's stories under it"):
            expect(_stories_under(self.project, "Return Books")).to(equal(["Request Return", "Accept Return"]))

    with context("that has a story taken out"):
        with before.all:
            self.taken = _changed(self.project, "## (S) Customer --> Filter Books\n", "")

        with it("should be taken in place"):
            expect(self.taken).to(be_true)

        with it("should drop the story"):
            expect(self.project.node_named("Story", "Filter Books", _MAP)).to(equal([]))

    with context("that has a story taken out whose story tests hold it"):
        with before.all:
            self.held_before = self.project.held()
            self.taken = _changed(self.project, "### (S) Customer --> Cancel Order\n", "")

        with it("should be left to a read of the map with its story files"):
            expect(self.taken).to(be_false)

        with it("should leave the graph as it held it"):
            expect(self.project.held() == self.held_before).to(be_true)

        with after.all:
            path = self.project.root / _MAP
            path.write_text(path.read_text(encoding="utf-8").replace("### (S) Customer --> View Order Confirmation\n", "### (S) Customer --> View Order Confirmation\n### (S) Customer --> Cancel Order\n", 1), encoding="utf-8")

    with context("that has a story renamed"):
        with before.all:
            self.taken = _changed(self.project, "## (S) Customer --> Track Shipment", "## (S) Customer --> Follow Shipment")

        with it("should call the story by its new name, where it was"):
            expect(_stories_under(self.project, "Fulfil Order")[-1]).to(equal("Follow Shipment"))

        with it("should hold no story by its old name"):
            expect(self.project.node_named("Story", "Track Shipment", _MAP)).to(equal([]))

    with context("that has a story moved under another epic"):
        with before.all:
            self.taken = _moved(self.project, "## (S) Shop Clerk --> Create Shipment\n", "### (S) Customer --> View Cart\n", "### (S) Shop Clerk --> Create Shipment\n")

        with it("should be taken in place"):
            expect(self.taken).to(be_true)

        with it("should hold the story under the epic the file now writes it under"):
            expect(_stories_under(self.project, "Review Cart")).to(equal(["View Cart", "Create Shipment", "Remove Cart Line"]))

        with it("should keep the story's node"):
            expect(self.project.node_named("Story", "Create Shipment", _MAP)[0] is self.project.moved).to(be_true)

        with it("should hold the story at its new path"):
            expect(self.project.moved.path).to(equal("fill-cart/review-cart/create-shipment"))

        with it("should no longer hold it under the epic it left"):
            expect(_stories_under(self.project, "Fulfil Order")).not_to(contain("Create Shipment"))

    with context("that has a story moved under another epic with its scenarios file moved to that epic's folder"):
        with before.all:
            (self.project.root / "story_tests/fill-cart/review-cart/change_cart_line_quantity_story.test.md").parent.mkdir(parents=True, exist_ok=True)
            (self.project.root / "story_tests/fill-cart/add-books/change_cart_line_quantity_story.test.md").rename(self.project.root / "story_tests/fill-cart/review-cart/change_cart_line_quantity_story.test.md")
            self.taken = _moved(self.project, "### (S) Customer --> [Change Cart Line Quantity](../story_tests/fill-cart/add-books/change_cart_line_quantity_story.test.md)\n", "### (S) Customer --> Remove Cart Line\n", "### (S) Customer --> [Change Cart Line Quantity](../story_tests/fill-cart/review-cart/change_cart_line_quantity_story.test.md)\n")

        with it("should be taken in place"):
            expect(self.taken).to(be_true)

        with it("should hold the story under the epic the file now writes it under"):
            expect(_stories_under(self.project, "Review Cart")[-1]).to(equal("Change Cart Line Quantity"))

        with it("should name the scenarios file where it now is to be read again"):
            expect(self.project.story_files).to(equal(["story_tests/fill-cart/review-cart/change_cart_line_quantity_story.test.md"]))

        with it("should hold no node read from the scenarios file where it was"):
            expect([node for node in self.project.stories.nodes() if node.source.file == "story_tests/fill-cart/add-books/change_cart_line_quantity_story.test.md"]).to(equal([]))

    with context("that has a sub-epic moved under another epic"):
        with before.all:
            path = self.project.root / _MAP
            text = path.read_text(encoding="utf-8")
            block = text[text.index("## (E) Confirm Order"):text.index("# (E) Fulfil Order")]
            text = text.replace(block, "", 1).replace("## (S) Customer --> Follow Shipment\n", "## (S) Customer --> Follow Shipment\n\n" + block.rstrip() + "\n", 1)
            path.write_text(text, encoding="utf-8")
            self.taken = _read_in_place(self.project)

        with it("should be taken in place"):
            expect(self.taken).to(be_true)

        with it("should hold the sub-epic under the epic the file now writes it under"):
            expect(_stories_under(self.project, "Fulfil Order")).to(contain("Confirm Order"))

        with it("should keep the sub-epic's stories under it"):
            expect(_stories_under(self.project, "Confirm Order")).to(equal(["View Order Confirmation", "Cancel Order"]))

        with it("should place each node on the heading that names it"):
            expect(_misplaced(self.project)).to(equal([]))


    with context("that has been read in place after each change above"):
        with before.all:
            self.read = _ReadWith(self.project)

        with it("should hold the nodes a load of the map as it now reads holds"):
            ids = lambda project: {node.node_id for node in project.stories.nodes()}
            expect(ids(self.project) ^ ids(self.read)).to(equal(set()))

        with it("should hold the edges a load of the map as it now reads holds"):
            edges = lambda project: {edge for edge in project.held()[1] if edge[0].startswith("stories:") and edge[1] != "holds"}
            expect(edges(self.project) ^ edges(self.read)).to(equal(set()))

        with it("should give the map's nodes the descriptions and actors a load gives them"):
            said = lambda project: {(node.node_id, getattr(node, "description_text", "") or node.facts.get("description_text") or "", tuple(node.facts.get(ACTORS_FACT) or ())) for node in _map_nodes(project)}
            expect(said(self.project) ^ said(self.read)).to(equal(set()))

        with it("should place the map's nodes on the lines a load places them"):
            lines = lambda project: {(node.node_id, node.source.start_line, node.source.end_line) for node in _map_nodes(project)}
            expect(lines(self.project) ^ lines(self.read)).to(equal(set()))

    with context("that has a story moved under another epic, its scenarios file left in the folder of the epic it left"):
        with before.all:
            self.map_before = (self.project.root / _MAP).read_text(encoding="utf-8")
            self.held_before = self.project.held()
            self.taken = _moved(self.project, "### (S) Customer --> [Add Book To Cart](../story_tests/fill-cart/add-books/add_book_to_cart_story.test.md)\n", "### (S) Customer --> Remove Cart Line\n", "### (S) Customer --> [Add Book To Cart](../story_tests/fill-cart/add-books/add_book_to_cart_story.test.md)\n")

        with it("should be left to a read of the map with its story files"):
            expect(self.taken).to(be_false)

        with it("should leave the graph as it held it"):
            expect(self.project.held() == self.held_before).to(be_true)

        with after.all:
            (self.project.root / _MAP).write_text(self.map_before, encoding="utf-8")

    with context("that has a story moved under an epic written anew"):
        with before.all:
            path = self.project.root / _MAP
            text = path.read_text(encoding="utf-8").replace("## (S) Shop Clerk --> Pack Order\n", "", 1)
            path.write_text(text.replace("## (S) Customer --> Follow Shipment\n", "## (S) Customer --> Follow Shipment\n\n# (E) Return Order\n\n## (S) Shop Clerk --> Pack Order\n", 1), encoding="utf-8")
            self.held_before = self.project.held()
            self.taken = _read_in_place(self.project)

        with it("should be left to a read of the map with its story files"):
            expect(self.taken).to(be_false)

        with it("should leave the graph as it held it"):
            expect(self.project.held() == self.held_before).to(be_true)
