"""The classes of a model document that no code declares, edited on their cards: what the graph holds of the document
after each edit is what a fresh read of it holds. An edit of a member read the class's own card alone, which dropped each
link a type made between the document's classes, the other classes' too, until the next refresh; and a description put
above the members left the graph holding each member on the line it had before (card e8ba6f4fecb3)."""

from expects import be_empty, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

_CARDS = "work/.context/work-model.md"
_FILES = {
    _CARDS: "# work\n\n## Cart\n\n------\n+ items: list[Book]\n----\n+ add(book: Book): Cart\n+ go(): None\n\n## Book\n\n------\n+ cart: Cart\n+ price: int\n----\n+ own(cart: Cart): None\n\t-> [Cart](#cart).go()\n",
    "work/other.py": "class Other:\n    pass\n",
}
_EDITS = {
    "rename_member": {"member": "work/cart/add", "name": "put"},
    "edit_member": {"member": "work/cart/add", "declaration": "add(book: Book, at: int): Cart"},
    "remove_member": {"member": "work/cart/add"},
    "new_member": {"declaration": "more(book: Book): Cart"},
    "move_member_before": {"member": "work/cart/go", "other": "work/cart/add"},
    "edit_description": {"description": "Holds the books."},
}


def _on_cart(tool: str) -> dict:
    return {"file": _CARDS, "read_path": "work/cart", **_EDITS[tool]}


def _edit(tool: str, **arguments: str) -> dict:
    return {"tool": f"ooad-class.{tool}", "arguments": arguments}


with description("a class that no code declares, edited on its card"):
    with after.all:
        projects_closed()

    with context("alone"):
        with before.all:
            self.differences = {}
            for tool in _EDITS:
                project = EditedProject(_FILES)
                project.call(f"ooad-class.{tool}", **_on_cart(tool))
                self.differences[tool] = project.differences

        with it("should be held, with every other class of its document, as a fresh read holds them"):
            expect(self.differences).to(equal({tool: set() for tool in _EDITS}))

    with context("in a batch whose last edit is of another file"):
        with before.all:
            project = EditedProject(_FILES)
            other = {"file": "work/other.py", "read_path": "work/other", "declaration": "run(): None"}
            project.call("graph.batch", edits=[*(_edit(tool, **_on_cart(tool)) for tool in ("new_member", "edit_member")), _edit("new_member", **other)])
            self.differences = project.differences

        with it("should be held as a fresh read holds it, once the batch is answered"):
            expect(self.differences).to(be_empty)

    with context("in a batch that then renames a class its card names"):
        with before.all:
            self.project = EditedProject(_FILES)
            self.project.call("graph.batch", edits=[_edit("new_member", **_on_cart("new_member")), _edit("rename", file=_CARDS, read_path="work/book", name="Volume")])
            self.differences = self.project.differences

        with it("should name that class by its new name"):
            expect(self.project.texts[_CARDS].count("Book")).to(equal(0))

        with it("should be held as a fresh read holds it"):
            expect(self.differences).to(be_empty)
