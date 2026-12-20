"""A hand edit is a node edit like any other: a node a person renamed by hand in one file, matched by its place among
its siblings, is renamed in every other format as its node tool renames it, and a change its place does not settle is
told, never guessed (story Refresh Graph After Generate)."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import FILES as CLASS_FILES, LEDGER, SHOP_CARD
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import JAVASCRIPT, MAP, ONE_BOOK, OPENED, PYTHON, SCENARIOS, STORY, TYPESCRIPT, Shop
from harness.graph.change_log import ChangeSource
from harness.graph.hand_edits import HandEditsFound, NodeHeld


def _renamed_by_hand(shop: Shop, old: str, new: str) -> str:
    """Rename by hand in the scenarios file, as a person in an editor does, and answer the refresh's message."""
    path = shop.root / SCENARIOS
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")
    return shop.graph.refresh([SCENARIOS]).message


def _moved(*files: str) -> list[str]:
    """Each of files in the folder a rename of Add Book To Cart to Put Book In Cart moves its story tests to."""
    return [file.replace("/add-book-to-cart/", "/put-book-in-cart/") for file in files]


with description("a class holding a private and a public member of one path, read again after a hand edit beside them"):
    # A member's path drops its leading underscore, so _check_in and check_in share harness/chat/chat/check-in; compared
    # by path alone, the unchanged pair was logged as a rename of one to the other, written into the code and the card
    # (changes 5690 and 5691, issue 306, card 39467bf3015e).
    with before.all:
        def member(name: str, line: int) -> NodeHeld:
            return NodeHeld("clean_engineering", "Operation", "harness/chat/chat/check-in", name, line)

        found = HandEditsFound()
        found.compare("harness/chat/chat.py", [member("_check_in", 10), member("check_in", 20)], [member("_check_in", 11), member("check_in", 21)])
        self.found = found

    with it("should find no hand edit"):
        expect(self.found.said).to(equal([]))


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

    with context("a scenario added by hand to its scenarios file, before the story's last scenario, with a step"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            self.said = _renamed_by_hand(self.shop, "#### Scenario: Open the Cart", "#### Scenario: Add two books\n\n*When* the Customer adds two books\n\n#### Scenario: Open the Cart")
            self.changes = self.shop.graph.changes.after(0)

        with it("should add it, with its step, before Open the Cart in the Python, TypeScript and JavaScript story tests, as its add tools do"):
            texts = [self.shop.text(file) for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]
            expect([("the Customer adds two books" in text, 0 < text.find("Add two books") < text.find("Open the Cart")) for text in texts]).to(equal([(True, True)] * 3))

        with it("should keep the scenario's add, placed before Open the Cart, then its step's, in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments, change.source) for change in self.changes]).to(equal([
                ("new_scenario", STORY, {"name": "Add two books", "before": OPENED}, ChangeSource.HAND_EDIT),
                ("new_step", f"{STORY}/add-two-books", {"step_type": "When", "text": "the Customer adds two books"}, ChangeSource.HAND_EDIT),
            ]))

        with it("should say the add in the refresh's answer"):
            expect(self.said).to(contain("added by hand"))

    with context("a step added by hand at the end of a scenario"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            self.said = _renamed_by_hand(self.shop, "*When* the Customer opens the Cart\n", "*When* the Customer opens the Cart  \n*Then* the Cart shows no book\n")
            self.changes = self.shop.graph.changes.after(0)

        with it("should add it to the scenario in the Python, TypeScript and JavaScript story tests"):
            expect(["the Cart shows no book" in self.shop.text(file) for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([True] * 3))

        with it("should keep the step's add, with its keyword, in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments, change.source) for change in self.changes]).to(equal([("new_step", OPENED, {"step_type": "Then", "text": "the Cart shows no book"}, ChangeSource.HAND_EDIT)]))

    with context("a step chained by hand onto a scenario's step"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            self.said = _renamed_by_hand(self.shop, "*Then* the Cart total is 5\n", "*Then* the Cart total is 5  \n*And* the Cart holds one line\n")
            self.changes = self.shop.graph.changes.after(0)

        with it("should chain it onto the step in the Python, TypeScript and JavaScript story tests"):
            expect(["the Cart holds one line" in self.shop.text(file) for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([True] * 3))

        with it("should keep the step's continuation in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments, change.source) for change in self.changes]).to(equal([("new_continuation", f"{ONE_BOOK}/step-3", {"keyword": "And", "text": "the Cart holds one line"}, ChangeSource.HAND_EDIT)]))

    with context("a step put by hand before a step of its kind, whose path its place gives"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            self.python = self.shop.text(PYTHON)
            self.said = _renamed_by_hand(self.shop, "*Then* the Cart total is 5\n", "*Then* the Cart shows Tiny Tales  \n*Then* the Cart total is 5\n")

        with it("should add nothing"):
            expect([self.shop.text(PYTHON) == self.python, self.shop.graph.changes.last_position]).to(equal([True, 0]))

        with it("should say the steps changed whose places do not tell which edit it was"):
            expect(self.said).to(contain("their places not telling which edit it was"))

    with context("a scenario moved by hand before the first scenario of its story"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            opened = "#### Scenario: Open the Cart\n\n*When* the Customer opens the Cart\n\n"
            text = (self.shop.root / SCENARIOS).read_text(encoding="utf-8")
            self.said = _renamed_by_hand(self.shop, text, text.replace(opened, "").replace("#### Scenario: Add one book", f"{opened}#### Scenario: Add one book"))
            self.changes = self.shop.graph.changes.after(0)

        with it("should leave the story tests' order as its move tool leaves it, since code keeps no order of scenarios"):
            texts = [self.shop.text(file) for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]
            expect([0 < text.find("Add one book") < text.find("Open the Cart") for text in texts]).to(equal([True] * 3))

        with it("should keep the move in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments, change.source) for change in self.changes]).to(equal([("move_before", OPENED, {"other": ONE_BOOK}, ChangeSource.HAND_EDIT)]))

        with it("should say the move in the refresh's answer"):
            expect(self.said).to(contain("moved by hand"))

        with it("should tell no failed write"):
            expect(self.said).not_to(contain("could not write"))

    with context("a step's text changed by hand in its scenarios file"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            self.said = _renamed_by_hand(self.shop, "*When* the Customer adds Tiny Tales  \n", "*When* the Customer adds Grand Atlas  \n")
            self.changes = self.shop.graph.changes.after(0)

        with it("should rename it in the Python, TypeScript and JavaScript story tests"):
            expect([("the Customer adds Grand Atlas" in self.shop.text(file), "the Customer adds Tiny Tales" in self.shop.text(file)) for file in (PYTHON, TYPESCRIPT, JAVASCRIPT)]).to(equal([(True, False)] * 3))

        with it("should keep the step's rename at its path in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments.get("name"), change.source) for change in self.changes]).to(equal([("rename", f"{ONE_BOOK}/step-2", "the Customer adds Grand Atlas", ChangeSource.HAND_EDIT)]))

        with it("should tell no failed write"):
            expect(self.said).not_to(contain("could not write"))

    with context("more stories added by hand to the story map at once than one batch of node edits carries"):

        with before.all:
            self.shop = Shop()
            self.shop.said_by_the_graph()
            path = self.shop.root / MAP
            stories = "".join(f"### (S) Customer --> Wrap Gift {number}\n" for number in range(51))
            path.write_text(path.read_text(encoding="utf-8").replace("## (E) Check Out\n", f"{stories}\n## (E) Check Out\n"), encoding="utf-8")
            self.said = self.shop.graph.refresh([MAP]).message

        with it("should add none of them to the other formats"):
            expect(self.shop.graph.changes.last_position).to(equal(0))

        with it("should say they were too many to carry"):
            expect(self.said).to(contain("51 nodes in .context/story-map.md changed by hand at once, more than the 50 one batch of node edits carries"))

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

    with context("an operation added by hand to its class's card, before the class's last operation"):

        with before.all:
            self.project = EditedProject(CLASS_FILES)
            card = self.project.root / SHOP_CARD
            card.write_text(card.read_text(encoding="utf-8").replace("+ reopen(): None\n", "+ reopen(): None\n+ count(kind: str): int\n"), encoding="utf-8", newline="\n")
            self.said = self.project.graph.refresh([SHOP_CARD]).message
            self.code = (self.project.root / LEDGER).read_text(encoding="utf-8")

        with it("should add it to the code before empty, as the class's new_member and move_member_before write it"):
            expect(0 < self.code.find("def count(self, kind: str) -> int") < self.code.find("def empty(")).to(equal(True))

        with it("should keep the add and the move on the class in the change log as made by a hand edit, its parameter with it"):
            expect([(change.operation, change.node_path, change.arguments, change.source) for change in self.project.graph.changes.after(0)]).to(equal([
                ("new_member", "shop/ledger", {"declaration": "count(kind: str): int"}, ChangeSource.HAND_EDIT),
                ("move_member_before", "shop/ledger", {"member": "shop/ledger/count", "other": "shop/ledger/empty"}, ChangeSource.HAND_EDIT),
            ]))

        with it("should tell no failed write"):
            expect(self.said).not_to(contain("could not write"))

    with context("an operation moved by hand on its class's card"):

        with before.all:
            self.project = EditedProject(CLASS_FILES)
            card = self.project.root / SHOP_CARD
            card.write_text(card.read_text(encoding="utf-8").replace("+ close(): None\n+ reopen(): None\n", "+ reopen(): None\n+ close(): None\n"), encoding="utf-8", newline="\n")
            self.said = self.project.graph.refresh([SHOP_CARD]).message
            self.code = (self.project.root / LEDGER).read_text(encoding="utf-8")

        with it("should move it in the code, as the class's move_member_before writes it"):
            expect(0 < self.code.find("def reopen(") < self.code.find("def close(")).to(equal(True))

        with it("should keep the move on the class in the change log as made by a hand edit"):
            expect([(change.operation, change.node_path, change.arguments, change.source) for change in self.project.graph.changes.after(0)]).to(equal([("move_member_before", "shop/ledger", {"member": "shop/ledger/reopen", "other": "shop/ledger/close"}, ChangeSource.HAND_EDIT)]))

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
