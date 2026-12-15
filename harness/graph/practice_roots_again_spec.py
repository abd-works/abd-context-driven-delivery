"""The Graph app's load of the practices' session roots, made again at each window focus, on the graph the node tools edit:
it reads what changed since, and an edit leaves the graph holding what the load gave it (card 33c0429ed024)."""

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

CARD, CART, LEDGER, STYLE = "shop/.context/shop-model.md", "shop/cart.py", "shop/ledger.py", "shop/page.css"
STORIES = "story_tests/sell-books/fill-cart/add_book_story.test.md"
FILES = {
    CARD: "# shop\n\n## Cart\n\nWhat a shopper buys.\n\n------\n----\n+ add(title: str): None\n\n## Ledger\n\nKeeps each.\n\n------\n----\n+ record(title: str): None\n",
    "shop/.context/module-context.md": "# Shop\n\n## Purpose\n\nSells books.\n",
    CART: "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    LEDGER: "class Ledger:\n    def record(self, title: str) -> None:\n        self.title = title\n",
    ".context/story-map.md": "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book\n",
    STORIES: "# Add Book\n\n## Scenario: Add one book\n\n- Given a shopper\n- When the shopper adds a book\n- Then the cart holds one book\n",
}


class _OpenedInApp:
    """A bookshop whose practices' roots the Graph app has loaded once."""

    def __init__(self) -> None:
        self.project = EditedProject(FILES, is_read=False)
        self.loaded()
        # The files each read since names.
        self.read: list[str] = []

    def loaded(self) -> str:
        return self.project.call("graph.load_practice_roots")["message"]

    @contextmanager
    def reading(self) -> Iterator[None]:
        """Keep the files each build of the graph reads while the block runs."""
        build, root = self.project.graph.build, Path(self.project.root).resolve()
        run = build.run

        def kept(task, *others, **named):
            self.read += [path.relative_to(root).as_posix() for path in self.project.graph.scope.edited_files or []]
            return run(task, *others, **named)

        with patch.object(build, "run", side_effect=kept):
            yield

    def loaded_again(self) -> None:
        with self.reading():
            self.loaded()

    def write(self, file: str, text: str) -> None:
        (self.project.root / file).write_text(text, encoding="utf-8", newline="\n")

    def nodes(self, *types: str) -> dict[str, str]:
        """The file of each node of types graph.return_nodes answers, by its id."""
        found = self.project.call("graph.return_nodes", filter={"types": list(types)})
        return {each["node"]["node_id"]: each["node"]["source"]["file"] for each in found}


with description("the practice roots loaded again on a graph the node tools edit") as self:
    with before.all:
        self.app = _OpenedInApp()

    with after.all:
        projects_closed()

    with context("with nothing changed since"):
        with it("should read no file"):
            self.app.loaded_again()
            expect(self.app.read).to(be_empty)

    with context("after a tool edited one class"):
        with before.all:
            self.held = self.app.nodes("OoadClass", "Story", "Scenario")
            self.app.project.call("ooad-class.edit_description", file=CARD, read_path="shop/ledger", description="Keeps every sale.")
            self.after_edit = self.app.nodes("OoadClass", "Story", "Scenario")
            self.app.read.clear()
            self.app.loaded_again()

        with it("should hold each class at its code and each story with its scenarios from the edit on, as loaded"):
            expect(list(self.held.values())).to(contain(CART, LEDGER, STORIES))
            expect(self.after_edit).to(equal(self.held))

        with it("should read none of the files again"):
            expect(self.app.read).to(be_empty)

    with context("after one file of code changed and another was added"):
        with before.all:
            self.app.read.clear()
            self.app.write(CART, FILES[CART] + "\n    def empty(self) -> None:\n        self.title = ''\n")
            self.app.write("shop/till.py", "class Till:\n    def open(self) -> None:\n        self.is_open = True\n")
            self.app.loaded_again()

        with it("should read those two alone"):
            expect(sorted(set(self.app.read))).to(equal([CART, "shop/till.py"]))

        with it("should hold what they say now"):
            expect(list(self.app.nodes("OoadClass").values())).to(contain("shop/till.py"))
            expect(list(self.app.nodes("Operation"))).to(contain(f"clean_engineering:Operation:{CART}:empty:Cart"))

    with context("after a file no practice reads changed"):
        with it("should read no file"):
            self.app.read.clear()
            self.app.write(STYLE, "a { color: red }\n")
            self.app.loaded_again()
            expect(self.app.read).to(be_empty)
