"""A check that names files, on a graph opened by names (*WholeCheck* ``checked_at``): it reads only the changed files that
bear on those it names, says how many are left, and the filter for broken rules then says what its report said. A check of
one file read the whole repository again, and after a file was mended by hand and checked again the filter still showed
what the check before had found (card 300fb6bcbc31)."""

from pathlib import Path
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.reading.code_read import CodeRead
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.put_off_reads import PutOffReads
from harness.graph.saved_graph import SavedGraph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

UNUSED, TOO_MANY, NO_TYPE, UNREADABLE = "delete-unused-classes", "limit-operation-parameters", "use-typed-signatures", "source-parses"
CART = "class Cart:\n    def add(self, title: str) -> str:\n        return title\n"
UNTYPED = "class Cart:\n    def add(self, title) -> str:\n        return title\n"
DESK = "from shop.cart import Cart\n\n\nclass Desk:\n    def open(self, cart: Cart) -> str:\n        return cart.add('a')\n"
SHUT_DESK = "class Desk:\n    def open(self, name: str) -> str:\n        return name\n"
OVER_LIMIT = "class Shelf3:\n    def put(self, a: str, b: str, c: str, d: str, e: str) -> str:\n        return a\n"


def shelf(at: int) -> str:
    return f"class Shelf{at}:\n    def put(self, book{at}: str) -> str:\n        return book{at}\n"


class CheckedShop:
    """A shop of a cart, a desk that uses it and other files, with a graph opened on it by names, whose whole check is
    asked of named files as a chat's validate asks it, with what it has read after its answer kept in ``waiting``."""

    def __init__(self, files: dict[str, str]) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        for file, text in files.items():
            self.written(file, text)
        self.names = Graph([practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key == "clean_engineering"])
        self.names.kept_in = self.root / ".sessions/main"
        self.names.kept_in.mkdir(parents=True)
        self.names.reads.open_names(self.root)
        self.left, self.parsed = 0, []
        self._put_off: PutOffReads | None = None

    def written(self, file: str, text: str) -> None:
        """Write text over file by hand."""
        (self.root / file).parent.mkdir(parents=True, exist_ok=True)
        (self.root / file).write_text(text, encoding="utf-8")

    def validated(self, *paths: str) -> dict[str, list[str]]:
        """The rules a chat's validate of paths finds broken in each file it reports."""
        checked, parsed = self.root / "checked.json", CodeRead._parsed
        self.parsed = []
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))), patch.object(PutOffReads, "_start", lambda put_off: self._left_unread(put_off)):
            with patch.object(CodeRead, "_parsed", lambda read, file, resolved: (self.parsed.append(file.name), parsed(read, file, resolved))[1]):
                self.left = self.names.reads.refreshed(list(paths), checked)
        found: dict[str, list[str]] = {}
        for practice in SavedGraph.from_file(checked).practices.values():
            files = {node.node_id: node.file for node in practice.nodes}
            for violation in practice.violations:
                found.setdefault(files[violation.node_id], []).append(violation.rule)
        return {file: sorted(set(rules)) for file, rules in found.items()}

    def filtered(self) -> dict[str, list[str]]:
        """The rules a filter for broken rules shows broken in each file."""
        shown: dict[str, list[str]] = {}
        for found in self.names.return_nodes({"violations": True}):
            if found.node.source is not None and found.rules:
                shown.setdefault(found.node.source.file, []).extend(rule.slug for rule in found.rules)
        return {file: sorted(set(rules)) for file, rules in shown.items()}

    @property
    def unchecked(self) -> str:
        """What the filter says of the files it shows nothing of."""
        return " ".join(found.unchecked for found in self.names.return_nodes({"violations": True}) if found.unchecked)

    @property
    def waiting(self) -> list[str]:
        """The files the last check had read after its answer."""
        return sorted(Path(file).name for file in self._put_off.waiting) if self._put_off is not None else []

    def _left_unread(self, put_off: PutOffReads) -> None:
        self._put_off = put_off

    def removed(self) -> None:
        self.names.reads.let_go()
        self._folder.cleanup()


SHELVES = {f"shop/shelf{at}.py": shelf(at) for at in range(12)}

with description("a chat's check of named files, with other files changed since the last") as self:
    with before.all:
        self.shop = CheckedShop({"shop/cart.py": CART, "shop/desk.py": DESK, **SHELVES})
        self.first = self.shop.validated("shop/cart.py")

    with after.all:
        self.shop.removed()

    with it("should read every file for the first, and leave none"):
        expect((len(self.shop.parsed) >= 14, UNUSED in self.first.get("shop/cart.py", []))).to(equal((True, False)))

    with context("of which one used what a named file declares and one has nothing to do with it"):
        with before.all:
            self.shop.written("shop/desk.py", SHUT_DESK)
            self.shop.written("shop/shelf3.py", OVER_LIMIT)
            self.found = self.shop.validated("shop/cart.py")
            self.read, self.left = list(self.shop.parsed), self.shop.left
            self.waiting, self.shown = self.shop.waiting, self.shop.filtered()

        with it("should find what is broken now that the other uses it no more"):
            expect(self.found["shop/cart.py"]).to(contain(UNUSED))

        with it("should read again that one alone before it answers"):
            expect(self.read).to(equal(["desk.py"]))

        # Read after the answer, the files changed since kept the cdd server at work for half an hour after each validate,
        # in the interpreter every call shares, and an edit beside them took 22 s (card 33c0429ed024).
        with it("should say how many files are left, and read none of them after it answered"):
            expect((self.left, self.waiting)).to(equal((1, [])))

        with it("should have the filter say the same of the named file"):
            expect(self.shown["shop/cart.py"]).to(equal(self.found["shop/cart.py"]))

    with context("of which one declares what a named file uses, and one left before changed again"):
        with before.all:
            self.shop.written("shop/desk.py", DESK)
            self.shop.validated("shop/desk.py")
            self.shop.written("shop/cart.py", CART.replace("title: str", "title: str, b: str, c: str, d: str, e: str"))
            self.shop.written("shop/shelf3.py", OVER_LIMIT.replace(": str, b", ", b"))
            self.shop.validated("shop/desk.py")
            self.read, self.left = list(self.shop.parsed), self.shop.left
            self.newest = self.shop.validated("shop/shelf3.py")

        with it("should read that one before it answers"):
            expect((self.read, self.left)).to(equal((["cart.py"], 1)))

        with it("should read the one left as it is now, once a check names it"):
            expect(self.newest["shop/shelf3.py"]).to(contain(NO_TYPE, TOO_MANY))

    # Reading the whole again was as quick then, but this repository changes that much in a day, and the read held the cdd
    # server for over four minutes in the middle of a validate of one file (card 5596f56e27ef).
    with context("that are more than a quarter of the project's"):
        with before.all:
            for at in range(4, 12):
                self.shop.written(f"shop/shelf{at}.py", OVER_LIMIT.replace("Shelf3", f"Shelf{at}"))
            self.found = self.shop.validated("shop/shelf4.py")
            self.read, self.left = list(self.shop.parsed), self.shop.left

        with it("should read the named one alone before it answers, and leave the others"):
            expect((set(self.read), self.left)).to(equal(({"shelf4.py"}, 7)))
            expect(self.found["shop/shelf4.py"]).to(contain(TOO_MANY))


class Remade:
    """What a shop's report and its filter say of file once it was validated, changed by hand to each of texts in turn,
    and validated after each."""

    def __init__(self, files: dict[str, str], file: str, *changes: dict[str, str], opened: bool = False, named: str = "") -> None:
        self.shop = CheckedShop({**SHELVES, **files})
        if opened:
            self.shop.names.reads.open_files([self.shop.root / file])
        self.reported, self.shown, self.unchecked = [], [], []
        for change in ({}, *changes):
            for changed, text in change.items():
                self.shop.written(changed, text)
            self.reported.append(self.shop.validated(named or file).get(file, []))
            self.shown.append(self.shop.filtered().get(file, []))
            self.unchecked.append(self.shop.unchecked)
        self.shop.removed()


with description("the filter for broken rules after a file is checked, changed by hand and checked again") as self:
    with before.all:
        self.mended = Remade({"shop/cart.py": UNTYPED, "shop/desk.py": DESK}, "shop/cart.py", {"shop/cart.py": CART}, {"shop/cart.py": UNTYPED})
        self.unread = Remade({"shop/cart.py": "class Cart(:\n", "shop/desk.py": DESK}, "shop/cart.py", {"shop/cart.py": CART}, {"shop/cart.py": "class Cart(:\n"})
        self.used = Remade({"shop/cart.py": CART, "shop/desk.py": SHUT_DESK}, "shop/cart.py", {"shop/desk.py": DESK}, {"shop/desk.py": SHUT_DESK})
        config, at_most = ".context/config.json", '{"code_measures": {"limits": {"parameters_taken": %d}}}'
        self.limited = Remade({"shop/shelf3.py": OVER_LIMIT, "shop/desk.py": DESK, "shop/cart.py": CART}, "shop/shelf3.py", {config: at_most % 9}, {config: at_most % 2})
        self.opened = Remade({"shop/cart.py": CART, "shop/desk.py": DESK}, "shop/cart.py", {"shop/cart.py": UNTYPED}, opened=True)

    with it("should show no rule broken in a file mended, and those broken again"):
        expect(self.mended.shown).to(equal(self.mended.reported))
        expect([NO_TYPE in rules for rules in self.mended.shown]).to(equal([True, False, True]))

    with it("should show a file that did not parse as it reads now"):
        expect(self.unread.shown).to(equal(self.unread.reported))
        expect([UNREADABLE in rules for rules in self.unread.shown]).to(equal([True, False, True]))

    with it("should follow a file another one begins or ceases to use"):
        expect(self.used.shown).to(equal(self.used.reported))
        expect([UNUSED in rules for rules in self.used.shown]).to(equal([True, False, True]))

    with it("should follow a limit the project's configuration changes"):
        expect(self.limited.shown).to(equal(self.limited.reported))
        expect([TOO_MANY in rules for rules in self.limited.shown]).to(equal([True, False, True]))

    with it("should show a file a view had read, changed since, as checked"):
        expect(self.opened.shown).to(equal(self.opened.reported))
        expect("cart.py" in self.opened.unchecked[-1]).to(equal(False))

with description("the filter for broken rules after a check of files no class is read from, and of a module") as self:
    with before.all:
        card = "# Shop\n\n**Purpose:** sells books.\n"
        self.shop = CheckedShop({"shop/cart.py": CART, "shop/.context/module-context.md": card, "shop/empty.py": "", "web/open.ts": "export class Open { go(: { \n"})
        self.reported = self.shop.validated("shop", "web")
        self.shown, self.unchecked = self.shop.filtered(), self.shop.unchecked

    with after.all:
        self.shop.removed()

    with it("should show what is broken in a module, which is read from no one file"):
        expect(self.reported["shop"]).not_to(be_empty)
        expect(self.shown["shop"]).to(equal(self.reported["shop"]))

    with it("should show a script that does not parse as one"):
        expect(self.shown["web/open.ts"]).to(contain(UNREADABLE))

    with it("should say no graph rule ran on an empty file"):
        expect(self.unchecked).to(contain("No graph rule ran on 1 file: shop/empty.py"))
