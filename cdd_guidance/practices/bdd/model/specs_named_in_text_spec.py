"""The specs and their descriptions a graph opened by names holds before it reads a spec file, from each file's text
(card 300fb6bcbc31)."""

from pathlib import Path

from expects import be_empty, be_false, be_true, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.bdd.model.specs_named_in_text import spec_names_in
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

CART_SPEC, PAGE_SPEC, DRAWN = "shop/cart_spec.py", "shop/page.spec.ts", "shop/.context/till-bdd-realization.md"
CART = '''"""A sample:

with description("a sample in a comment"):
"""
from mamba import description, it

with description("a cart") as self:
    with it("should hold a book"):
        pass


with description(
    "a cart of "
    "two books"
):
    with it("should add them up"):
        pass
'''
PAGE = "import { describe, it } from 'vitest';\n\ndescribe('the shop\\'s page', () => {\n  describe('with a book', () => {\n    it('should show it', () => {});\n  });\n});\n"
FILES = {
    "shop/.context/module-context.md": "# Shop\n\n## Purpose\n\nSells books.\n",
    "shop/cart.py": "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    "shop/test_runs.py": "class TestRun:\n    def run(self) -> None:\n        self.ran = True\n",
    CART_SPEC: CART,
    PAGE_SPEC: PAGE,
    DRAWN: "# BDD Realization - Till\n\n## behavior driven development:\n\n### a till\n\n```\nit should ring\n-> Till.ring()\n```\n",
}


def _names(file: str, text: str) -> list[tuple[str, int, str]]:
    return [tuple(found) for found in spec_names_in(Path(file), text)]


class _Shop:
    """A shop with a spec in Python, one in TypeScript and one only a realization draws, on a graph opened by names."""

    def __init__(self) -> None:
        self.project = EditedProject(FILES, is_read=False)
        self.project.call("graph.load_practice_roots")
        self.in_graph = self.project.graph.practices.named("bdd").reading.in_graph

    def root(self) -> dict:
        return next(tree for tree in self.project.call("graph.explorer_trees", filter={"practices": ["bdd"]}))

    def branch(self, node_id: str) -> dict:
        return self.project.call("graph.explorer_branch", node_id=node_id, filter={})

    def named(self, node_type: str) -> set[str]:
        return {node.node_id for node in self.in_graph.named_only(node_type)}

    def read(self, node_type: str) -> set[str]:
        return {node.node_id for node in self.in_graph.nodes(node_type)}


with description("the names the text of a spec gives"):
    with it("should be the spec, by its file, and each describe at its top, at the line that opens it"):
        expect(_names(CART_SPEC, CART)).to(equal([("cart_spec", 1, "Spec"), ("a cart", 7, "Description"), ("a cart of two books", 12, "Description")]))

    with it("should leave out a describe inside another of a script"):
        expect(_names(PAGE_SPEC, PAGE)).to(equal([("page.spec", 1, "Spec"), ("the shop\\'s page", 3, "Description")]))


with description("BDD's specs on a graph that has read no spec file") as self:
    with before.all:
        self.shop = _Shop()
        self.at_first = self.shop.root()
        self.opened = self.shop.branch(self.shop.in_graph.root.node_id)
        self.specs, self.descriptions = self.shop.named("Spec"), self.shop.named("Description")
        self.none_read = self.shop.read("Spec")

    with after.all:
        projects_closed()

    with it("should not be listed by the opening, the practice saying it is not read yet"):
        expect(self.at_first["is_unread"]).to(be_true)
        expect(self.at_first["children"]).to(be_empty)

    with it("should be listed as the practice is opened, each by its name, with no file read"):
        expect(sorted(child["label"] for child in self.opened["children"])).to(equal(["Till", "cart_spec", "page.spec"]))
        expect(self.none_read).to(be_empty)
        expect(self.opened["is_unread"]).to(be_false)

    with context("once each file is read"):
        with before.all:
            for node_id in sorted(self.specs):
                self.shop.branch(node_id)

        with it("should be the same specs and descriptions, under the ids their names had"):
            expect((self.shop.read("Spec"), self.shop.read("Description"))).to(equal((self.specs, self.descriptions)))
            expect(self.shop.named("Spec") | self.shop.named("Description")).to(be_empty)
