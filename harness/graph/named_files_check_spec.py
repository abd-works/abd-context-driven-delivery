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
from cdd_guidance.practices.clean_engineering.rules.fixtures.cross_file_examples import (
    COPIED_IN_TWO_FILES,
    SECOND_REGISTRY,
    SESSION_HANDED_DOWN,
    TOTALLED_IN_TWO_FILES,
    TWO_VERBS_FOR_ORDER,
)
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.graph import Graph
from harness.graph.saved_graph import SavedGraph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

UNUSED, TOO_MANY, NO_TYPE, UNREADABLE = "delete-unused-classes", "limit-operation-parameters", "use-typed-signatures", "source-parses"
TWO_VERBS = "use-consistent-naming"
COPIES, HANDED_DOWN, SECOND_LIST = "eliminate-duplication", "hold-state-on-the-object-not-in-parameters", "do-not-invent-parallel-object-models"
CART = "class Cart:\n    def add(self, title: str) -> str:\n        return title\n"
UNTYPED = "class Cart:\n    def add(self, title) -> str:\n        return title\n"
DESK = "from shop.cart import Cart\n\n\nclass Desk:\n    def open(self, cart: Cart) -> str:\n        return cart.add('a')\n"
SHUT_DESK = "class Desk:\n    def open(self, name: str) -> str:\n        return name\n"
OVER_LIMIT = "class Shelf3:\n    def put(self, a: str, b: str, c: str, d: str, e: str) -> str:\n        return a\n"


def shelf(at: int) -> str:
    return f"class Shelf{at}:\n    def put(self, book{at}: str) -> str:\n        return book{at}\n"


class CheckedShop:
    """A shop of a cart, a desk that uses it and other files, with a graph opened on it by names, whose whole check is
    asked of named files as a chat's validate asks it."""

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

    def written(self, file: str, text: str) -> None:
        """Write text over file by hand."""
        (self.root / file).parent.mkdir(parents=True, exist_ok=True)
        (self.root / file).write_text(text, encoding="utf-8")

    def validated(self, *paths: str, every_file: bool = False) -> dict[str, list[str]]:
        """The rules a chat's validate of paths finds broken in each file it reports; with every_file, as a validate at
        hardening asks, once a read of every file has begun."""
        checked, parsed = self.root / "checked.json", CodeRead._parsed
        self.parsed = []
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
            with patch.object(CodeRead, "_parsed", lambda read, file, resolved: (self.parsed.append(file.name), parsed(read, file, resolved))[1]):
                self.left = self.names.reads.refreshed(list(paths), checked, every_file=every_file)
        found: dict[str, list[str]] = {}
        for practice in SavedGraph.from_file(checked).practices.values():
            files = {node.node_id: node.file for node in practice.nodes}
            for violation in practice.violations:
                found.setdefault(files[violation.node_id], []).append(violation.rule)
        return {file: sorted(set(rules)) for file, rules in found.items()}

    def validated_holding_reads(self, path: str) -> str:
        """What a validate of path at hardening says of the read of every file it begins, with the graph's reads held, so
        the read waits to begin while the check answers."""
        held = self.names.reads.taken()
        held.__enter__()
        try:
            self.validated(path, every_file=True)
            return self.names.reads.every_file_said
        finally:
            held.__exit__(None, None, None)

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

    # A check reads the files it names and those that bear on them, and leaves every other file unread until a node of
    # it is opened or a check names it: the ground-level files are not read for a check of one file (card 23b4b00b0916).
    with it("should read the named file and the one that uses it for the first, and leave the others"):
        expect((sorted(set(self.shop.parsed)), self.shop.left, UNUSED in self.first.get("shop/cart.py", []))).to(equal((["cart.py", "desk.py"], len(SHELVES), False)))

    with context("of which one used what a named file declares and one has nothing to do with it"):
        with before.all:
            self.shop.written("shop/desk.py", SHUT_DESK)
            self.shop.written("shop/shelf3.py", OVER_LIMIT)
            self.found = self.shop.validated("shop/cart.py")
            self.read, self.left = list(self.shop.parsed), self.shop.left
            self.shown = self.shop.filtered()

        with it("should find what is broken now that the other uses it no more"):
            expect(self.found["shop/cart.py"]).to(contain(UNUSED))

        with it("should read again that one alone before it answers"):
            expect(self.read).to(equal(["desk.py"]))

        # Read after the answer, the files changed since kept the cdd server at work for half an hour after each validate,
        # in the interpreter every call shares, and an edit beside them took 22 s (card 33c0429ed024).
        with it("should say how many files are left, the ones no check read"):
            expect(self.left).to(equal(len(SHELVES)))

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
            expect((self.read, self.left)).to(equal((["cart.py"], len(SHELVES))))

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
            expect((set(self.read), self.left)).to(equal(({"shelf4.py"}, len(SHELVES) - 2)))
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
        # An empty file is said apart only when the check names it: one under a folder named is no file a check need name.
        self.reported = self.shop.validated("shop", "web", "shop/empty.py")
        self.shown, self.unchecked = self.shop.filtered(), self.shop.unchecked

    with after.all:
        self.shop.removed()

    with it("should show what is broken in a module, which is read from no one file"):
        expect(self.reported["shop"]).not_to(be_empty)
        expect(self.shown["shop"]).to(equal(self.reported["shop"]))

    with it("should show a script that does not parse as one"):
        expect(self.shown["web/open.ts"]).to(contain(UNREADABLE))

    with it("should say no graph rule ran on an empty file it names"):
        expect(self.unchecked).to(contain("No graph rule ran on 1 file: shop/empty.py"))


# The person, 2026-12-16: the rules that compare files see every file only when the panel's Cross-file switch is on, or at
# hardening; any other check reads the files it names and those that bear on them (card 66d34c3befd1).
with description("a check of a till that fetches the order a cart in another file gets, neither using the other") as self:
    with context("of the named file alone"):
        with before.all:
            self.shop = CheckedShop(TWO_VERBS_FOR_ORDER)
            self.found = self.shop.validated("store/till.py")
            self.left = self.shop.left
            self.said = self.shop.names.reads.every_file_said

        with after.all:
            self.shop.removed()

        with it("should not see the two verbs, as the cart's file was not read"):
            expect([file for file, rules in self.found.items() if TWO_VERBS in rules]).to(be_empty)

        with it("should say the file it did not read, and no read of every file"):
            expect((self.left, self.said)).to(equal((1, "")))

    with context("at hardening, or with the Cross-file switch on, which read every file in the background"):
        with before.all:
            self.shop = CheckedShop(TWO_VERBS_FOR_ORDER)
            self.under_way = self.shop.validated_holding_reads("store/till.py")
            self.shop.names.reads.every_file_read.wait()
            self.found = self.shop.validated("store/till.py", every_file=True)
            self.left, self.said = self.shop.left, self.shop.names.reads.every_file_said

        with after.all:
            self.shop.removed()

        with it("should answer at once, saying a read of every file is under way"):
            expect(self.under_way).to(contain("A read of every file for the rules that compare files is under way"))

        with it("should find the two verbs in the cart's file, which the check did not name, once every file is read"):
            expect([file for file, rules in self.found.items() if TWO_VERBS in rules]).to(equal(["store/cart.py"]))

        with it("should leave no file unread, and say nothing more once the read ended"):
            expect((self.left, self.said)).to(equal((0, "")))


def files_breaking(files: dict[str, str], rule: str, *paths: str, every_file: bool = False) -> list[str]:
    """The files a validate of paths on a shop of files finds rule broken in; with every_file, the validate of a check at
    hardening, once the read of every file it begins has ended."""
    shop = CheckedShop(files)
    try:
        if every_file:
            shop.validated(*paths, every_file=True)
            shop.names.reads.every_file_read.wait()
        found = shop.validated(*paths, every_file=every_file)
        return sorted(file for file, rules in found.items() if rule in rules)
    finally:
        shop.removed()


# The rules built on comparing files read facts the practice works out over every file once its read ends
# (*ComparedFacts*); a read that runs no rule leaves those facts to the next run of the rules, and a graph opened by names
# reads its files with no rule run, so no copy was ever found there (card e44671887e4f).
with description("a check of the whole working copy, on a graph opened by names, by the rules that compare files") as self:
    with before.all:
        self.copied = files_breaking(COPIED_IN_TWO_FILES, COPIES, ".")
        self.totalled = files_breaking(TOTALLED_IN_TWO_FILES, COPIES, ".")
        self.handed_down = files_breaking(SESSION_HANDED_DOWN, HANDED_DOWN, ".")
        self.second_registry = files_breaking(SECOND_REGISTRY, SECOND_LIST, ".")
        self.at_hardening = files_breaking(COPIED_IN_TWO_FILES, COPIES, "billing/invoice.py", every_file=True)

    with it("should find a body copied word for word into another file"):
        expect(self.copied).to(equal(["shipping/parcel.py"]))

    with it("should find the same work written under other names in another file"):
        expect(self.totalled).to(equal(["billing/invoice.py"]))

    with it("should find a value handed down unchanged through classes in other files"):
        expect(self.handed_down).to(equal(["desk/desk.py"]))

    with it("should find a second registry of the classes another file already lists"):
        expect(self.second_registry).to(equal(["checks"]))

    with it("should find the copy in a file the check did not name, once the read of every file at hardening ended"):
        expect(self.at_hardening).to(equal(["shipping/parcel.py"]))
