"""A hand edit is a node edit like any other: a node a person renamed by hand in one file, matched by its place among
its siblings, is renamed in every other format as its node tool renames it, and a change its place does not settle is
told, never guessed (story Refresh Graph After Generate)."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import FILES as CLASS_FILES, LEDGER, SHOP_CARD
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import JAVASCRIPT, MAP, ONE_BOOK, OPENED, PYTHON, SCENARIOS, STORY, TYPESCRIPT, Shop
from harness.graph.change_log import ChangeSource


def _renamed_by_hand(shop: Shop, old: str, new: str) -> str:
    """Rename by hand in the scenarios file, as a person in an editor does, and answer the refresh's message."""
    path = shop.root / SCENARIOS
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    return shop.graph.refresh([SCENARIOS]).message


def _moved(*files: str) -> list[str]:
    """Each of files in the folder a rename of Add Book To Cart to Put Book In Cart moves its story tests to."""
    return [file.replace("/add-book-to-cart/", "/put-book-in-cart/") for file in files]


with description("a hand edit found as the graph reads a file again") as self:

    with after.all:
        projects_closed()

    with context("a scenario renamed by hand in its scenarios file"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            self.said = _renamed_by_hand(self.shop, "Scenario: Add one book", "Scenario: Add a single book")
            self.changes = self.shop.graph.changes.after(0)

        with it("should rename it in the Python, TypeScript and JavaScript story tests"):
            expect([("Add a single book" in self.shop.text(file), "Add one book" in self.shop.text(file)) for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([(True, False)] * 3))

        with it("should keep the rename in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments.get("name"), change.source) for change in self.changes]).to(equal([("rename", ONE_BOOK, "Add a single book", ChangeSource.HAND_EDIT)]))

        with it("should hold one scenario of the new name in the graph"):
            stories = self.shop.graph.practices.named("stories").reading.in_graph
            expect([len(stories.nodes_at_path(f"{STORY}/add-a-single-book")), len(stories.nodes_at_path(ONE_BOOK))]).to(equal([1, 0]))

        with it("should say the rename in the refresh's answer"):
            expect(self.said).to(contain("renamed by hand to Add a single book"))

    with context("a story renamed by hand on the story map"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            path = self.shop.root / MAP
            path.write_text(path.read_text(encoding="utf-8").replace("--> Add Book To Cart", "--> Put Book In Cart"), encoding="utf-8")
            self.said = self.shop.graph.refresh([MAP]).message
            self.changes = self.shop.graph.changes.after(0)

        with it("should rename it in the scenarios file and the Python, TypeScript and JavaScript story tests"):
            expect([("Put Book In Cart" in self.shop.text(file), "Add Book To Cart" in self.shop.text(file)) for file in (SCENARIOS, *_moved(PYTHON, TYPESCRIPT, JAVASCRIPT))]).to(equal([(True, False)] * 4))

        with it("should move the story's folder to the one its new name gives, as its rename tool does"):
            expect([file in self.shop.files for file in (*_moved(PYTHON, TYPESCRIPT, JAVASCRIPT), PYTHON)]).to(equal([True, True, True, False]))

        with it("should keep the rename in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments.get("name"), change.source) for change in self.changes]).to(equal([("rename", STORY, "Put Book In Cart", ChangeSource.HAND_EDIT)]))

    with context("a scenario removed by hand from its scenarios file"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            self.said = _renamed_by_hand(self.shop, "#### Scenario: Open the Cart\n\n*When* the Customer opens the Cart\n\n", "")
            self.changes = self.shop.graph.changes.after(0)

        with it("should take it out of the Python, TypeScript and JavaScript story tests, as its remove tool does"):
            expect([("Open the Cart" in self.shop.text(file), "Add one book" in self.shop.text(file)) for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([(False, True)] * 3))

        with it("should keep the removal in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.source) for change in self.changes]).to(equal([("remove", OPENED, ChangeSource.HAND_EDIT)]))

        with it("should keep the story test files that declared it with the removal"):
            expect(sorted(each for files in self.changes[0].written_at.code.values() for each in files)).to(equal(sorted([PYTHON, TYPESCRIPT, JAVASCRIPT])))

        with it("should hold no scenario at its path in the graph"):
            expect(self.shop.graph.practices.named("stories").reading.in_graph.nodes_at_path(OPENED)).to(equal([]))

        with it("should say the removal in the refresh's answer"):
            expect(self.said).to(contain("removed by hand"))

    with context("two scenarios renamed by hand at once and swapped"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            self.python = self.shop.text(PYTHON)
            text = (self.shop.root / SCENARIOS).read_text(encoding="utf-8")
            self.said = _renamed_by_hand(self.shop, text, text.replace("Scenario: Add one book", "Scenario: Open a full Cart").replace("Scenario: Open the Cart", "Scenario: Add one novel"))

        with it("should rename nothing"):
            expect([self.shop.text(PYTHON) == self.python, self.shop.graph.changes.last_position]).to(equal([True, 0]))

        with it("should say the scenarios changed whose places do not tell which edit it was"):
            expect(self.said).to(contain("their places not telling which edit it was: gone Add one book, Open the Cart; new Open a full Cart, Add one novel"))

    with context("an operation renamed by hand on its class's card"):

        with before.all:
            self.project = EditedProject(CLASS_FILES)
            card = self.project.root / SHOP_CARD
            card.write_text(card.read_text(encoding="utf-8").replace("+ record(entry: str): str", "+ note(entry: str): str"), encoding="utf-8", newline="\n")
            self.said = self.project.graph.refresh([SHOP_CARD]).message
            self.code = (self.project.root / LEDGER).read_text(encoding="utf-8")

        with it("should rename it in the code, as the class's rename_member writes it"):
            expect(["def note(" in self.code, "def record(" in self.code]).to(equal([True, False]))

        with it("should keep the rename on the class in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments, change.source) for change in self.project.graph.changes.after(0)]).to(equal([("rename_member", "shop/ledger", {"member": "shop/ledger/record", "name": "note"}, ChangeSource.HAND_EDIT)]))

        with it("should tell no failed write"):
            expect(self.said).not_to(contain("could not write"))

    with context("an operation removed by hand from its class's card"):

        with before.all:
            self.project = EditedProject(CLASS_FILES)
            card = self.project.root / SHOP_CARD
            card.write_text(card.read_text(encoding="utf-8").replace("+ reopen(): None\n", ""), encoding="utf-8", newline="\n")
            self.said = self.project.graph.refresh([SHOP_CARD]).message
            self.code = (self.project.root / LEDGER).read_text(encoding="utf-8")

        with it("should take it out of the code, as the class's remove_member writes it"):
            expect(["def reopen(" in self.code, "def close(" in self.code]).to(equal([False, True]))

        with it("should keep the removal on the class in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments, change.source) for change in self.project.graph.changes.after(0)]).to(equal([("remove_member", "shop/ledger", {"member": "shop/ledger/reopen"}, ChangeSource.HAND_EDIT)]))
