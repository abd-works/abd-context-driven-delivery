"""An edit of a class or a DDD building block answered by a cdd server that stopped before it wrote the edit in the other
format: the next server writes it there as it starts. A class renamed on its card was passed as written with the code,
and every file naming the class, left calling it by its old name and nobody told; one renamed in its code was told as a
card changed by hand (card d8a4494eed73)."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.ddd.model.domain_on_graph import BASKET_CODE, BASKET_PY, BOOKSHOP, CODE, CONTEXT_FILES, DOCUMENT, ORDER_PY  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_TOOLSETS = ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "cdd_guidance.practices.ddd.model.building_blocks:DomainClass")
_CARDS, _LEDGER_PY = "shop/.context/shop-model.md", "shop/ledger.py"
_SHOP = {
    MAP_FILE: FILES[MAP_FILE],
    "shop/.context/module-context.md": "# shop\n",
    _CARDS: "# shop\n\n## Ledger\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n\n## Entry\n\n------\n+ amount: int\n",
    _LEDGER_PY: "class Ledger:\n    balance: int\n\n    def record(self, entry: str) -> str:\n        return entry\n\n\nclass Entry:\n    amount: int\n",
    "shop/desk.py": "from shop.ledger import Ledger\n\n\nclass Desk:\n    def __init__(self, ledger: Ledger) -> None:\n        self.ledger = ledger\n\n    def sell(self) -> str:\n        return self.ledger.record('a')\n",
}
_BOOKSHOP = {MAP_FILE: FILES[MAP_FILE], DOCUMENT: BOOKSHOP, CODE: ORDER_PY, BASKET_CODE: BASKET_PY, **CONTEXT_FILES}


def _renamed(file: str, path: str = "shop/ledger", name: str = "Journal") -> tuple:
    return "ooad-class.rename", {"file": file, "read_path": path, "name": name}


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

    with context("with the root of an aggregate renamed in the domain model document"):
        with before.all:
            self.both = _AtOnceAndWaited(_BOOKSHOP, [("domain-class.rename", {"file": DOCUMENT, "read_path": "ordering/basket/basket", "name": "Trolley"})])

        with it("should write its new name in its code"):
            expect([self.both.told, self.both.waited]).to(equal([["", ""], self.both.at_once]))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
