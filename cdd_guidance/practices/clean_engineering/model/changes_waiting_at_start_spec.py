"""An edit of a class or a DDD building block answered by a cdd server that stopped before it wrote the edit in the other
format: the next server writes it there as it starts. A class renamed on its card was passed as written with the code,
and every file naming the class, left calling it by its old name and nobody told; one renamed in its code was told as a
card changed by hand (card d8a4494eed73)."""

from pathlib import Path

from expects import contain, equal, expect, have_length
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

from harness.agent_tools.tool_call import ToolCall  # noqa: E402
from harness.graph.persistent_node import DRAWN_FORMATS  # noqa: E402
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER  # noqa: E402
import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_CODE, BASKET_PY, BOOKSHOP, CODE, CONTEXT_FILES, DOCUMENT, ORDER_PY  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_TOOLSETS = tuple(f"cdd_guidance.practices.{each}" for each in (
    "clean_engineering.model.base_class_model:OoadClass",
    "ddd.model.building_blocks:DomainClass",
    "clean_engineering.model.base_class_model:Module",
    "ddd.model.nodes:Aggregate",
    "ddd.model.nodes:BoundedContext",
    "bdd.model.bdd_model:BddModel",
    "bdd.model.nodes:Description",
))
_CARDS, _LEDGER_PY = "shop/.context/shop-model.md", "shop/ledger.py"
_SHOP = {
    MAP_FILE: FILES[MAP_FILE],
    "shop/.context/module-context.md": "# shop\n",
    _CARDS: "# shop\n\n## Ledger\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n\n## Entry\n\n------\n+ amount: int\n",
    _LEDGER_PY: "class Ledger:\n    balance: int\n\n    def record(self, entry: str) -> str:\n        return entry\n\n\nclass Entry:\n    amount: int\n",
    "shop/desk.py": "from shop.ledger import Ledger\n\n\nclass Desk:\n    def __init__(self, ledger: Ledger) -> None:\n        self.ledger = ledger\n\n    def sell(self) -> str:\n        return self.ledger.record('a')\n",
}
# A second module, with a class and a card of its own, that a class of the shop is moved to.
_TWO_MODULES = {
    **_SHOP,
    "till/.context/module-context.md": "# till\n",
    "till/.context/till-model.md": "# till\n\n## Till\n\n------\n+ float: int\n",
    "till/till.py": "class Till:\n    float: int\n",
}
_SPEC = "shop/ledger_spec.py"
_SPECIFIED = {MAP_FILE: FILES[MAP_FILE], _SPEC: 'from mamba import description, it\n\n\nwith description("a ledger"):\n    with it("should be empty"):\n        pass\n'}
_BOOKSHOP = {MAP_FILE: FILES[MAP_FILE], DOCUMENT: BOOKSHOP, CODE: ORDER_PY, BASKET_CODE: BASKET_PY, **CONTEXT_FILES}


def _renamed(file: str, path: str = "shop/ledger", name: str = "Journal") -> tuple:
    return "ooad-class.rename", {"file": file, "read_path": path, "name": name}


def _moved(file: str, path: str, to: str) -> tuple:
    return "ooad-class.move_to", {"file": file, "read_path": path, "to": to}


def _block_renamed(path: str, name: str) -> tuple:
    return "domain-class.rename", {"file": DOCUMENT, "read_path": path, "name": name}


def _aggregate_renamed(path: str, name: str) -> tuple:
    return "aggregate.rename", {"file": DOCUMENT, "read_path": path, "name": name}


def _ledger_called(root: Path, before: str, name: str) -> None:
    """Give the class the shop's ledger file calls before the name name, as a person does by hand."""
    file = root / _LEDGER_PY
    file.write_text(file.read_text(encoding="utf-8").replace(f"class {before}:", f"class {name}:"), encoding="utf-8")


def _ledger_started_again_with(name: str) -> BoardsProject:
    """The shop as the next server starts on it, Ledger renamed Journal on its card and called name in its code by hand
    while the rename waited."""
    return BoardsProject(_SHOP, shown_first=MAP_FILE, toolsets=_TOOLSETS).started_again_after([_renamed(_CARDS)], lambda root: _ledger_called(root, "Ledger", name))


def _drawings_switched_on(project: BoardsProject) -> None:
    """Have the clean engineering fidelities of project's session write their drawings too, caught up with every change."""
    # A change of another practice's files, which keeps the drawings' formats in the log once they are switched on.
    project.call_from_chat("ooad-class.rename", file="shop/desk.py", read_path="shop/desk", name="Counter")
    for fidelity in ToolCall({}, project.root).session.graph.practices.named("clean_engineering").fidelities:
        for format in set(DRAWN_FORMATS) & set(fidelity.declared.outputs):
            fidelity.session_output.choose_format(format, True)
    project.call_from_chat("graph.synch")


class _AtOnceAndWaited:
    """edits made on files twice: each written in every format at once, and each left waiting by a server that stopped
    for the next to write; the files either leaves, and each failure the second tells."""

    def __init__(self, files: dict[str, str], edits: list[tuple]) -> None:
        at_once = BoardsProject(files, shown_first=MAP_FILE, toolsets=_TOOLSETS)
        for tool, arguments in edits:
            at_once.call_from_chat(tool, **arguments)
        waited = BoardsProject(files, shown_first=MAP_FILE, toolsets=_TOOLSETS).started_again_after(edits)
        self.at_once = at_once.sources
        self.waited = waited.sources
        self.told = [waited.failure_of(format) for format in ("python", "markdown")]


with description("an edit of a class left to be written by the next cdd server that starts") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with the class renamed on its card"):
        with before.all:
            self.both = _AtOnceAndWaited(_SHOP, [_renamed(_CARDS)])

        with it("should write its new name in its code and in each file that names it"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with the class renamed in its code"):
        with before.all:
            self.both = _AtOnceAndWaited(_SHOP, [_renamed(_LEDGER_PY)])

        with it("should write its new name on its card"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with the class renamed twice"):
        with before.all:
            self.both = _AtOnceAndWaited(_SHOP, [_renamed(_CARDS), _renamed(_CARDS, "shop/journal", "Book")])

        with it("should write the last name everywhere"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with a member of the class renamed, then the class"):
        with before.all:
            self.both = _AtOnceAndWaited(_SHOP, [("ooad-class.rename_member", {"file": _CARDS, "read_path": "shop/ledger", "member": "shop/ledger/record", "name": "keep"}), _renamed(_CARDS)])

        with it("should write both names everywhere"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with the class renamed, then removed"):
        with before.all:
            self.both = _AtOnceAndWaited(_SHOP, [_renamed(_CARDS), ("ooad-class.remove", {"file": _CARDS, "read_path": "shop/journal"})])

        with it("should take it out of its code"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    # Change 3541 of this repository: a class renamed, then moved to a file of its own, in one batch, was told as a file
    # changed by hand, the person asked to put back the class the next change had moved.
    with context("with the class renamed, then moved to a file of its own"):
        with before.all:
            self.both = _AtOnceAndWaited(_SHOP, [_renamed(_LEDGER_PY), _moved(_LEDGER_PY, "shop/journal", "shop/journal.py")])

        with it("should write its new name on its card"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with the class renamed, then moved to a file of its own, its drawings waiting for both"):
        with before.all:
            project = BoardsProject(_SHOP, shown_first=MAP_FILE, toolsets=_TOOLSETS)
            _drawings_switched_on(project)
            self.project = project.started_again_after([_renamed(_LEDGER_PY), _moved(_LEDGER_PY, "shop/journal", "shop/journal.py")])
            WRITES_AFTER_ANSWER.of(ToolCall({}, self.project.root).session.graph.changes).write_waiting()

        with it("should tell of no drawing that could not be written"):
            expect([self.project.failure_of(format) for format in DRAWN_FORMATS]).to(equal(["", ""]))

        with it("should leave nothing waiting for the next synch"):
            expect(self.project.synch()).to(equal([]))

    with context("with the class renamed, moved to another module, then renamed there"):
        with before.all:
            self.both = _AtOnceAndWaited(_TWO_MODULES, [_renamed(_LEDGER_PY), _moved(_LEDGER_PY, "shop/journal", "till/journal.py"), _renamed("till/journal.py", "till/journal", "Book")])

        with it("should write its last name on the card that moved with it"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with a member of the class renamed on its card, then the class moved to another module"):
        with before.all:
            self.both = _AtOnceAndWaited(_TWO_MODULES, [("ooad-class.rename_member", {"file": _CARDS, "read_path": "shop/ledger", "member": "shop/ledger/record", "name": "keep"}), _moved(_CARDS, "shop/ledger", "till")])

        with it("should rename the member in the code that moved, and where it is called"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    # Change 3643 of this repository: a member's rename was passed as written while a model document held the old name.
    with context("with a member of the class renamed, where a second model document writes a card of the class"):
        with before.all:
            again = "shop/.context/books-model.md"
            files = {**_SHOP, again: _SHOP[_CARDS]}
            self.project = BoardsProject(files, shown_first=MAP_FILE, toolsets=_TOOLSETS).started_again_after([("ooad-class.rename_member", {"file": _LEDGER_PY, "read_path": "shop/ledger", "member": "shop/ledger/record", "name": "keep"})])
            self.left = [file for file in (again, _CARDS) if "record" in self.project.text_of(file)]

        with it("should tell which document still holds the member by its old name"):
            expect(self.left).to(have_length(1))
            expect(self.project.failure_of("markdown")).to(contain(f"{self.left[0]} still holds record of Ledger"))

    with context("with a member of the class taken out, where a second model document writes a card of the class"):
        with before.all:
            files = {**_SHOP, "shop/.context/books-model.md": _SHOP[_CARDS]}
            self.project = BoardsProject(files, shown_first=MAP_FILE, toolsets=_TOOLSETS).started_again_after([("ooad-class.remove_member", {"file": _LEDGER_PY, "read_path": "shop/ledger", "member": "shop/ledger/record"})])

        with it("should keep the change waiting for the document that still holds the member"):
            expect(self.project.failure_of("markdown")).to(contain("still holds record of Ledger"))

    with context("with the last member of the class moved before its first"):
        with before.all:
            files = {**_SHOP, _LEDGER_PY: _SHOP[_LEDGER_PY].replace("        return entry\n", "        return entry\n\n    def close(self) -> str:\n        return ''\n"), _CARDS: _SHOP[_CARDS].replace("): str\n", "): str\n+ close(): str\n")}
            self.both = _AtOnceAndWaited(files, [("ooad-class.move_member_before", {"file": _CARDS, "read_path": "shop/ledger", "member": "shop/ledger/close", "other": "shop/ledger/record"})])

        with it("should move it in its code"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with a spec's describe renamed, then the spec moved to another file"):
        with before.all:
            self.both = _AtOnceAndWaited(_SPECIFIED, [("description.rename", {"file": _SPEC, "read_path": "ledger-spec/a-ledger", "name": "an account"}), ("spec.move_to", {"file": _SPEC, "read_path": "ledger-spec", "new_file": "shop/account_spec.py"})])

        with it("should find both where the move left them, and tell of no failure"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    # Every file was written and the edit was then refused, its new file's class looked for among another practice's nodes.
    with context("with a building block moved to a file of its own"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [("domain-class.move_to", {"file": CODE, "read_path": "ordering/order/order-line", "to": "ordering/order/line.py"})])

        with it("should answer the move as made, and tell of no failure"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with an aggregate moved to another bounded context"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [("aggregate.move_under", {"file": DOCUMENT, "read_path": "ordering/basket", "parent": "catalogue"})])

        with it("should find its code moved with it, and tell of no failure"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with the root of an aggregate renamed in the domain model document"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [("domain-class.rename", {"file": DOCUMENT, "read_path": "ordering/basket/basket", "name": "Trolley"})])

        with it("should write its new name in its code"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    # The folder of an aggregate's code moves with it at once, and keeps its old name until then; a class in it renamed
    # before was looked for under the aggregate's new name alone, so its rename was lost with nobody told.
    with context("with the root of an aggregate renamed, then the aggregate"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [_block_renamed("ordering/basket/basket", "Trolley"), _aggregate_renamed("ordering/basket", "Trolley")])

        with it("should write the root's new name in the code that moved"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with the root of an aggregate renamed, then the aggregate moved to another bounded context"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [_block_renamed("ordering/basket/basket", "Trolley"), ("aggregate.move_under", {"file": DOCUMENT, "read_path": "ordering/basket", "parent": "catalogue"})])

        with it("should write the root's new name in the code that moved"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with an entity renamed, then its aggregate renamed and moved to another bounded context"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [_block_renamed("ordering/order/order-line", "Row"), _aggregate_renamed("ordering/order", "Purchase"), ("aggregate.move_under", {"file": DOCUMENT, "read_path": "ordering/purchase", "parent": "catalogue"})])

        with it("should write the entity's new name in the code that moved"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with an aggregate renamed, then the entity in it"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [_aggregate_renamed("ordering/order", "Purchase"), _block_renamed("ordering/purchase/order-line", "Row")])

        with it("should write the entity's new name in the code that moved"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with an entity removed, then its aggregate renamed"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [("domain-class.remove", {"file": DOCUMENT, "read_path": "ordering/order/order-line"}), _aggregate_renamed("ordering/order", "Purchase")])

        with it("should take the entity out of the code that moved"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with a class renamed, then the bounded context it lies in"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [_block_renamed("ordering/basket/basket", "Trolley"), ("bounded-context.rename", {"file": "ordering/.context/bounded-context.md", "read_path": "ordering", "name": "Buying"})])

        with it("should write the class's new name in its code"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with context("with a class renamed, then its module"):
        with before.all:
            self.both = _AtOnceAndWaited(_SHOP, [_renamed(_CARDS), ("module.rename", {"file": "shop/.context/module-context.md", "read_path": "shop", "name": "Store"})])

        with it("should write the class's new name in its code"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    # The person gave the class another name in its code while its card's rename waited: the rename was passed as written,
    # the card saying Journal and the code Account.
    with context("with the class renamed on its card, then given another name in its code by hand"):
        with before.all:
            self.project = _ledger_started_again_with("Account")
            self.told = self.project.failure_of("python")
            _ledger_called(self.project.root, "Account", "Ledger")
            self.synched = self.project.call_from_chat("graph.synch")
            self.left_once_put_back = [each["failure"] for each in self.synched["waiting"]]
            self.written_next = self.project.call_from_chat("graph.synch")["files_written"]

        with it("should tell that the code no longer holds the class"):
            expect(self.told).to(contain(f"{_LEDGER_PY} was changed by hand and no longer holds Ledger"))

        with it("should write the rename once the class is put back"):
            expect([self.left_once_put_back, self.project.text_of(_LEDGER_PY)]).to(equal([[], _SHOP[_LEDGER_PY].replace("Ledger", "Journal")]))

        with it("should answer the class's file and the one that calls it, and none once nothing waits"):
            expect([self.synched["files_written"], self.written_next]).to(equal([[_LEDGER_PY, "shop/desk.py"], []]))

    with context("with the class renamed on its card, then given the same name in its code by hand"):
        with before.all:
            self.project = _ledger_started_again_with("Journal")

        with it("should have nothing left to write, and tell of no failure"):
            expect([self.project.failure_of("python"), self.project.synch()]).to(equal(["", []]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
