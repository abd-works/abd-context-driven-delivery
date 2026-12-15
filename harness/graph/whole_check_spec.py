"""A whole check of a graph opened by names (*WholeCheck*): the graph opened by names holds a name for everything and has
run no rule, so a call that asks whether anything is broken is answered from a graph of the whole working copy, beside it."""

import json
from pathlib import Path
from typing import Callable
from unittest.mock import patch

from expects import be, be_empty, be_false, be_none, be_true, contain, equal, expect, have_len
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.measures.code_measures import PATHS_THROUGH
from cdd_guidance.practices.clean_engineering.reading.code_read import CodeRead
from cdd_guidance.practices.clean_engineering.rules.limit_operation_parameters import LimitOperationParameters
from harness.graph.graph import Graph, Node
from harness.graph.graph_reads import GraphReads
from harness.graph.rules_code import RulesCode
from harness.graph.saved_graph import GRAPH_FILE_NAME, SavedGraph
from harness.graph.kept_findings import FINDINGS_FILE_NAME
from harness.graph.whole_check import WHOLE_CHECK_FOLDER
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

TOO_MANY_PARAMETERS = "limit-operation-parameters"
OVER_LIMIT = "class Cart:\n    def add(self, title, author, price, count, shelf, shop, day):\n        return title\n"
UNPARSED = "class Cart(:\n"
WITHIN_LIMIT = "class Cart:\n    def add(self, title):\n        return title\n"


def broken_rules(graph: Graph) -> list[str]:
    """The rules graph says are broken, as a validate reads them."""
    return sorted({violation.rule for violation in SavedGraph.from_graph(graph).violations()})


def broken_in(file: Path) -> list[str]:
    """The rules the checked nodes a refresh wrote at file say are broken."""
    return sorted({violation.rule for violation in SavedGraph.from_file(file).violations()})


class NamedShop:
    """A shop of one code file, shop/cart.py, whose one operation takes too many parameters, with a graph opened on it by
    names and kept in a session's folder."""

    def __init__(self, beside: dict[str, str] | None = None) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        self.cart = self.root / "shop/cart.py"
        self.cart.parent.mkdir()
        self.cart.write_text(OVER_LIMIT, encoding="utf-8")
        for name, text in (beside or {}).items():
            (self.root / name).write_text(text, encoding="utf-8")
        self.opened()

    def opened(self) -> None:
        """Open the graph by names, as a server starting on the shop does."""
        self.names = Graph([practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key == "clean_engineering"])
        self.names.kept_in = self.root / ".sessions/main"
        self.names.kept_in.mkdir(parents=True, exist_ok=True)
        self.names.reads.open_names(self.root)

    def whole(self) -> Graph:
        return self.names.reads.whole_check.held(apart=False)

    def removed(self) -> None:
        self.names.reads.let_go()
        self._folder.cleanup()


with description("a whole check of a graph opened by names") as self:
    with before.all:
        self.shop = NamedShop()
        self.whole = self.shop.whole()

    with after.all:
        self.shop.removed()

    with it("should find what is broken in a file the graph opened by names has not read"):
        expect(broken_rules(self.whole)).to(contain(TOO_MANY_PARAMETERS))

    with it("should leave the graph opened by names without reading that file"):
        expect(self.shop.names.reads.has_read(self.shop.cart)).to(be_false)

    with it("should leave the graph opened by names with none of the violations it found, as it holds none of its nodes"):
        expect(broken_rules(self.shop.names)).to(be_empty)

    with it("should write no change log and no saved graph in the folder the graph opened by names is kept in"):
        kept = self.shop.names.kept_in
        expect([each.name for each in kept.iterdir() if each.is_file()]).to(be_empty)

    with it("should answer a caller that shows what the whole working copy finds broken"):
        expect(broken_rules(self.shop.names.reads.whole_check.held(False))).to(contain(TOO_MANY_PARAMETERS))

    with it("should hold the same graph for the next whole check"):
        expect(self.shop.whole()).to(be(self.whole))

# A till that uses the cart, and a file that neither uses the cart nor is used by it.
TILL = "from shop.cart import Cart\n\n\nclass Till:\n    def ring(self, cart: Cart):\n        return cart\n"
FAR = "class Far:\n    def go(self):\n        return 1\n"


def checked_by_names(shop: NamedShop, paths: list[str], checked: str) -> Path:
    """Check paths as a validate does, with no read of the whole working copy allowed; where the checked nodes are."""
    at = shop.root / checked
    with patch.object(GraphReads, "_read_whole", side_effect=AssertionError("the whole working copy was read")):
        shop.names.reads.refreshed(paths, at, practices=["clean_engineering"])
    return at


# Card 23b4b00b0916, the person, 2026-12-15: "why the f would i read every file".
with description("a check of one file of a graph opened by names") as self:
    with before.all:
        self.shop = NamedShop({"shop/till.py": TILL, "shop/far.py": FAR})
        self.checked = checked_by_names(self.shop, ["shop/cart.py"], "checked.json")
        self.read = self.shop.names.reads.whole_check.graph.reads.has_read

    with after.all:
        self.shop.removed()

    with it("should read the file it names"):
        expect(self.read(self.shop.cart)).to(be_true)

    with it("should read the file that uses what the named file declares"):
        expect(self.read(self.shop.root / "shop/till.py")).to(be_true)

    with it("should leave unread a file that neither uses the named file nor is used by it"):
        expect(self.read(self.shop.root / "shop/far.py")).to(be_false)

    with it("should find what is broken in the file it names"):
        expect(broken_in(self.checked)).to(contain(TOO_MANY_PARAMETERS))


with description("a check of the repository after a restart, nothing changed since the last") as self:
    with before.all:
        self.shop = NamedShop({"shop/till.py": TILL, "shop/far.py": FAR})
        checked_by_names(self.shop, ["."], "first.json")
        self.shop.names.reads.whole_check.let_go()
        self.checked = checked_by_names(self.shop, ["."], "again.json")
        self.read = self.shop.names.reads.whole_check.graph.reads.has_read

    with after.all:
        self.shop.removed()

    with it("should read no file again"):
        expect([name for name in ("shop/cart.py", "shop/till.py", "shop/far.py") if self.read(self.shop.root / name)]).to(be_empty)

    with it("should report what the last check found broken, from what it kept"):
        expect(broken_in(self.checked)).to(contain(TOO_MANY_PARAMETERS))


def mend_cart(shop: NamedShop) -> None:
    shop.cart.write_text(WITHIN_LIMIT, encoding="utf-8")


def mend_cart_beside_a_broken_till(shop: NamedShop) -> None:
    mend_cart(shop)
    (shop.root / "shop/till.py").write_text(OVER_LIMIT.replace("Cart", "Till"), encoding="utf-8")


def let_check_go(shop: NamedShop) -> None:
    shop.names.reads.whole_check.let_go()


def write_card_not_utf8(shop: NamedShop) -> None:
    module = shop.root / "shop/.context/module-context.md"
    module.parent.mkdir()
    module.write_bytes(b"# Shop\n\n## Purpose\n\nSells caf\xe9.\n")


class CheckedAgain:
    """What a whole check of the shop made after change finds too many parameters in, and what it tells of files not UTF-8, the
    check after it too."""

    def __init__(self, change: Callable[[NamedShop], None]) -> None:
        shop = NamedShop()
        shop.whole()
        self.told: list[str] = []
        shop.names.failures_told.not_utf8 = self.told.extend
        change(shop)
        whole = shop.whole()
        self.too_many = [violation for violation in SavedGraph.from_graph(whole).violations() if violation.rule == TOO_MANY_PARAMETERS]
        shop.whole()
        self.root = shop.root
        shop.removed()


with description("a whole check made again") as self:
    with before.all:
        self.mended, self.written, self.let_go, self.not_utf8 = (CheckedAgain(change) for change in (mend_cart, mend_cart_beside_a_broken_till, let_check_go, write_card_not_utf8))

    with it("should find nothing broken in a file mended since"):
        expect(self.mended.too_many).to(be_empty)

    with it("should find what is broken in a file written since"):
        expect(self.written.too_many).to(have_len(1))

    with it("should find the same after its graph was let go of, as an idle session's is"):
        expect(self.let_go.too_many).to(have_len(1))

    with it("should tell of a file that is not UTF-8 by its name, once, and find what is broken in the others"):
        card = self.not_utf8.root / "shop/.context/module-context.md"
        expect((self.not_utf8.told, len(self.not_utf8.too_many))).to(equal(([f"{card} is not UTF-8: byte 0xe9 at position 29 starts no UTF-8 character. Save it as UTF-8."], 1)))

# CDR 0007: the first whole check of a checkout read this repository whole, over four minutes, though the main checkout
# had saved one that held nearly all of it (a session.file with cross_file took 308 s on 2026-12-15).
with description("the first whole check of a checkout that starts from the one the repository's main checkout saved") as self:
    with before.all:
        self.repository, self.shop = NamedShop(), NamedShop()
        for checkout in (self.repository, self.shop):
            for at in range(4):  # more than a quarter of the files changed has the whole read again
                endings = "\r\n" if checkout is self.shop else "\n"  # as git writes a new worktree's on Windows
                (checkout.root / f"shop/shelf{at}.py").write_text(WITHIN_LIMIT.replace("Cart", f"Shelf{at}"), encoding="utf-8", newline=endings)
        self.repository.whole().reads.save_whole()
        (self.shop.root / "shop/till.py").write_text(OVER_LIMIT.replace("Cart", "Till"), encoding="utf-8")
        self.shop.names.reads.whole_check.starts_from(self.repository.names.kept_in, self.repository.root)
        with patch.object(GraphReads, "_read_whole", side_effect=AssertionError("the whole working copy was read")):
            self.found = {violation.location for violation in SavedGraph.from_graph(self.shop.whole()).violations() if violation.rule == TOO_MANY_PARAMETERS}

    with after.all:
        self.repository.removed()
        self.shop.removed()

    with it("should find what is broken in a file both hold and in one only it holds, without reading the whole again"):
        expect(self.found).to(equal({"shop/cart.py", "shop/till.py"}))

    with it("should keep what it found in its own folder"):
        expect((self.shop.names.kept_in / WHOLE_CHECK_FOLDER / GRAPH_FILE_NAME).is_file()).to(be_true)

with description("a call reading whether anything is broken from a graph opened by names") as self:
    with before.each:
        self.shop = NamedShop()
        self.saved = self.shop.names.saved_file.path

    with after.each:
        self.shop.removed()

    with it("should be answered nothing when no graph is saved, so it checks what was written instead"):
        expect(self.shop.names.reads.read_held(broken_rules)).to(be_none)

    with it("should be answered nothing when a graph put there keeps no manifest, so it checks that file"):
        SavedGraph.from_graph(self.shop.whole()).written_at(self.saved)
        expect(self.shop.names.reads.read_held(broken_rules)).to(be_none)

    with it("should be answered from a whole check when an earlier server saved the graph"):
        whole = self.shop.whole()
        whole.reads.save_whole()
        self.saved.write_bytes(whole.saved_file.path.read_bytes())
        expect(self.shop.names.reads.read_held(broken_rules)).to(contain(TOO_MANY_PARAMETERS))

with description("a node of a graph opened by names") as self:
    with before.each:
        self.shop = NamedShop()
        self.shop.cart.write_text(WITHIN_LIMIT, encoding="utf-8")

    with after.each:
        self.shop.removed()

    def status_of_add(self) -> str:
        nodes = next(iter(self.shop.names.practices.opened.values())).reading.in_graph
        return next(node for node in nodes.nodes() if node.name == "add").rules.of_slug(TOO_MANY_PARAMETERS).status

    with it("should say its rules are not checked when its file was read for a view or an edit"):
        self.shop.names.reads.open_files([self.shop.cart])
        expect(self.status_of_add()).to(equal("unchecked"))

    with it("should say they pass once the check after an edit ran them"):
        self.shop.names.reads.refreshed(["shop/cart.py"], self.shop.root / "checked.json", joins=True)
        expect(self.status_of_add()).to(equal("passing"))

with description("a filter for broken rules on a graph opened by names") as self:
    with before.each:
        self.shop = NamedShop()
        self.names = self.shop.names
        self.wanted = {"violations": True}

    with after.each:
        self.shop.removed()

    def unchecked(self, wanted: dict) -> list[str]:
        return [found.unchecked for found in self.names.return_nodes(wanted) if found.unchecked]

    with it("should say a file the graph has not read is not checked, rather than find nothing in it"):
        expect(self.unchecked(self.wanted)).to(contain(contain("1 file not checked: shop/cart.py")))

    with it("should say a file read for a view is not checked either"):
        self.names.reads.open_files([self.shop.cart])
        expect(self.unchecked(self.wanted)).to(contain(contain("1 file not checked: shop/cart.py")))

    with it("should find what is broken in a file a check read, and say nothing of it"):
        self.names.reads.refreshed(["shop/cart.py"], self.shop.root / "checked.json", joins=True)
        found = self.names.return_nodes(self.wanted)
        expect(([rule.slug for node in found for rule in node.rules if rule.slug == TOO_MANY_PARAMETERS], self.unchecked(self.wanted))).to(equal(([TOO_MANY_PARAMETERS], [])))

    with it("should leave out a file its paths do not reach"):
        expect(self.unchecked({**self.wanted, "paths": ["till"]})).to(be_empty)

    with it("should say nothing of files not checked when it does not ask for broken rules"):
        expect(self.unchecked({})).to(be_empty)

    with it("should say so on the practice's root of the explorer tree"):
        expect([tree.label for tree in self.names.explorer_trees(self.wanted)]).to(equal(["clean_engineering (1 file not checked)"]))

    with it("should say how many files are not read when it asks for a relationship or a metric"):
        expect([tree.label for tree in self.names.explorer_trees({"relationships": ["invokes"]})]).to(equal(["clean_engineering (1 file not read)"]))

    with it("should send the chat the files to check when Fix all finds nothing broken"):
        expect(self.names.fix_prompt(self.wanted)).to(contain("1 file not checked: shop/cart.py"))

# A person opens the folder on the Graph app's page after a check: what it found is shown, not worked out again.
with description("a class of code opened on the page after a whole check, its file as the check read it") as self:
    with before.all:
        self.shop = NamedShop()
        self.shop.whole()
        shop = next(node for node in self.shop.names.practices.named("clean_engineering").reading.in_graph.nodes() if node.path == "shop")
        cart = next(child for child in self.shop.names.explorer_branch(shop.node_id).children if child.node.name == "Cart")
        self.cart = self.shop.names.explorer_branch(cart.node.node_id)
        self.sell = next(child for child in self.cart.children if child.node.type == "Operation")

    with after.all:
        self.shop.removed()

    with it("should show the rule broken there, and no rule as unchecked"):
        statuses = {rule.slug: rule.status for rule in self.sell.rules}
        expect(statuses[TOO_MANY_PARAMETERS]).to(equal("violating"))
        expect([rule.status for rule in [*self.cart.rules, *self.sell.rules]]).not_to(contain("unchecked"))

with description("a search by name on a graph opened by names") as self:
    with before.each:
        self.shop = NamedShop()

    with after.each:
        self.shop.removed()

    with it("should have the file that declares a class of that name read"):
        self.shop.names.reads.open_files_naming("cart")
        expect(self.shop.names.reads.has_read(self.shop.cart)).to(be_true)

    with it("should leave a file that names nothing so not read"):
        self.shop.names.reads.open_files_naming("till")
        expect(self.shop.names.reads.has_read(self.shop.cart)).to(be_false)

class RefreshedFile:
    """What a refresh of the file at path, written as text when one is given, finds broken there, by rule and place: the
    check after an edit with edited_only, else a validate's."""

    def __init__(self, path: str, edited_only: bool, text: str = "") -> None:
        shop = NamedShop()
        if text:
            (shop.root / path).write_text(text, encoding="utf-8")
        if not edited_only:
            shop.names.reads.hold_whole()
        checked = shop.root / "checked.json"
        shop.names.reads.refreshed([path], checked, joins=edited_only)
        self.broken = broken_in(checked)
        self.parse_failures = [violation.location for violation in SavedGraph.from_file(checked).violations() if violation.rule == "source-parses"]
        self.is_held_by_names = shop.names.reads.has_read(shop.root / path)
        shop.removed()


with description("files refreshed on a graph opened by names") as self:
    with before.all:
        self.validated, self.edited = RefreshedFile("shop/cart.py", edited_only=False), RefreshedFile("shop/cart.py", edited_only=True)

    with it("should be read by the whole check when the call asks for one"):
        expect(self.validated.broken).to(contain(TOO_MANY_PARAMETERS))

    with it("should be read by the graph opened by names for the check after an edit, with their rules run"):
        expect((TOO_MANY_PARAMETERS in self.edited.broken, self.edited.is_held_by_names)).to(equal((True, True)))


def labels_below_a_broken_file() -> list[str]:
    """What the folder shop shows in the explorer tree of a whole check, one of its files not parsing."""
    shop = NamedShop()
    (shop.root / "shop/broken.py").write_text(UNPARSED, encoding="utf-8")
    whole = shop.whole()
    folder = next(node for node in next(iter(whole.practices.opened.values())).reading.in_graph.nodes() if node.name == "shop")
    labels = [child.label for child in whole.explorer_branch(folder.node_id, {"violations": True}).children]
    shop.removed()
    return labels


# The judge of 300fb6bcbc31: a validate of a file that does not parse said no graph rule ran on it, as its finding named
# the folder that held the file, and a file in no folder was never reported.
with description("a file that does not parse") as self:
    with before.all:
        self.validated = RefreshedFile("shop/broken.py", edited_only=False, text=UNPARSED)
        self.edited = RefreshedFile("shop/broken.py", edited_only=True, text=UNPARSED)
        self.in_no_folder = RefreshedFile("broken.py", edited_only=False, text=UNPARSED)
        self.labels = labels_below_a_broken_file()

    with it("should be reported at its own path when a validate names it"):
        expect(self.validated.parse_failures).to(equal(["shop/broken.py"]))

    with it("should be reported by the check after an edit"):
        expect(self.edited.parse_failures).to(equal(["shop/broken.py"]))

    with it("should be reported though no folder holds it"):
        expect(self.in_no_folder.parse_failures).to(equal(["broken.py"]))

    with it("should be reported in the explorer tree, in the folder that holds it"):
        expect(self.labels).to(contain("broken.py"))

class CheckedCart:
    """What the filter for broken rules shows on a graph opened by names, after a validate that named shop/cart.py and then
    each of after, beside shop/till.py holding till; opened_before opens that file before the validate."""

    def __init__(self, *after: Callable[["CheckedCart"], None], till: str = OVER_LIMIT.replace("Cart", "Till"), opened_before: bool = False) -> None:
        self.shop = NamedShop()
        self.names = self.shop.names
        self.till = self.shop.root / "shop/till.py"
        self.till.write_text(till, encoding="utf-8")
        if opened_before:
            self.open_till()
        self.names.reads.hold_whole()
        self.names.reads.refreshed(["shop/cart.py"], self.shop.root / "checked.json")
        for change in after:
            change(self)
        found = self.names.return_nodes({"violations": True})
        self.files = sorted({node.node.source.file for node in found if any(rule.slug == TOO_MANY_PARAMETERS for rule in node.rules)})
        self.unchecked = [node.unchecked for node in found if node.unchecked]
        self.shop.removed()

    def open_till(self) -> None:
        self.names.reads.open_files([self.till])

    def mend_till(self) -> None:
        self.till.write_text(WITHIN_LIMIT.replace("Cart", "Till"), encoding="utf-8")

    def read_cart_changed(self) -> None:
        self.shop.cart.write_text(OVER_LIMIT.replace("day", "week"), encoding="utf-8")
        self.names.reads.refresh(["shop/cart.py"], apart=False, checks=False)


# The judge of 300fb6bcbc31: a filter for broken rules still called a file just validated unchecked, and left out the
# violations the validate found in it.
with description("what a whole check found, on the graph opened by names") as self:
    with before.all:
        self.named = CheckedCart()
        self.mended = CheckedCart(CheckedCart.mend_till)
        self.read_again = CheckedCart(CheckedCart.read_cart_changed)
        self.opened_after = CheckedCart(CheckedCart.open_till)
        self.opened_before = CheckedCart(opened_before=True)
        self.clean = CheckedCart(till="DRAWERS = 1\n")

    with context("of a file a validate named"):
        with it("should show what is broken in it, and say the check found the rest broken"):
            expect((self.named.files, self.named.unchecked)).to(equal((["shop/cart.py"], ["1 file with broken rules not shown: shop/till.py. Open them, or read the report of a validate that names them."])))

        with it("should say a file changed since is not checked"):
            expect(self.mended.unchecked).to(contain(contain("1 file not checked: shop/till.py")))

        with it("should say that file is not checked once it is read again changed"):
            expect((self.read_again.files, self.read_again.unchecked[0].startswith("1 file not checked: shop/cart.py"))).to(equal(([], True)))

        with it("should show what is broken in a file opened after the check"):
            expect((self.opened_after.files, self.opened_after.unchecked)).to(equal((["shop/cart.py", "shop/till.py"], [])))

    with context("of a file nothing is broken in"):
        with it("should say nothing of it"):
            expect([said for said in self.clean.unchecked if "till" in said]).to(be_empty)

    with context("of a file opened before the check"):
        with it("should show what is broken in it"):
            expect((self.opened_before.files, self.opened_before.unchecked)).to(equal((["shop/cart.py", "shop/till.py"], [])))

with description("a validate of many files on a graph opened by names") as self:
    with before.all:
        self.shop = NamedShop()
        self.files = [f"shop/shelf{at}.py" for at in range(12)]
        for at, file in enumerate(self.files):
            (self.shop.root / file).write_text(WITHIN_LIMIT.replace("Cart", f"Shelf{at}"), encoding="utf-8")
        self.shop.names.reads.hold_whole()
        self.shop.names.reads.refreshed(self.files, self.shop.root / "checked.json")

    with after.all:
        self.shop.removed()

    with it("should have the graph opened by names read the first ten alone, so a validate of a folder never reads it all"):
        expect(sum(self.shop.names.reads.has_read(self.shop.root / file) for file in self.files)).to(equal(10))

def rules_made_by(code: str) -> object:
    """The rules' code standing in for the process's own, as another server would load it."""
    return patch.object(RulesCode, "with_choices_of", lambda _code, _project: code)


class FilesParsed:
    """The code files parsed while it stands."""

    def __init__(self) -> None:
        self.names: list[str] = []
        self._patch = patch.object(CodeRead, "_parsed", lambda read, file, resolved, parsed=CodeRead._parsed: (self.names.append(file.name), parsed(read, file, resolved))[1])

    def __enter__(self) -> "FilesParsed":
        self._patch.start()
        return self

    def __exit__(self, *_failed: object) -> None:
        self._patch.stop()


class RuleMadeStricter:
    """A shop checked whole once, then again as a server started on the rules as they are now would: its operation takes no
    more parameters than the rule as it was allowed, and one more than the rule allows now."""

    def __init__(self) -> None:
        self.shop = NamedShop()
        self.shop.cart.write_text(WITHIN_LIMIT, encoding="utf-8")
        self.found_before = self._broken_by("as before")
        self._operation.set_fact(PATHS_THROUGH.name, 99)
        self.shop.names.reads.whole_check.let_go()
        self.stricter = patch.object(LimitOperationParameters, "measure", lambda _rule, _operation: ["takes one too many"])
        with self.stricter, FilesParsed() as parsed:
            self.found_now = self._broken_by("now")
        self.parsed = parsed.names
        self.paths_kept = self._operation.has_fact(PATHS_THROUGH.name)

    def again_as_before(self) -> list[str]:
        """What the rule as it was finds, in the graph that holds what the stricter one found."""
        return self._broken_by("as before")

    def again_by_the_code_that_ran(self) -> list[str]:
        """What a rule changed under a server finds, when the server says its rules are made by the code that ran."""
        with patch.object(LimitOperationParameters, "measure", lambda _rule, _operation: []):
            return self._broken_by("now")

    def _broken_by(self, code: str) -> list[str]:
        with rules_made_by(code):
            self._whole = self.shop.whole()
        return broken_rules(self._whole)

    @property
    def _operation(self) -> Node:
        return next(iter(self._whole.practices.named("clean_engineering").reading.in_graph.nodes("Operation")))


# The judge of 300fb6bcbc31: after a rule's code changed, each file that did not change kept what the rule found before.
with description("a whole check whose rules are made by other code than the saved graph's") as self:
    with before.all:
        self.run = RuleMadeStricter()

    with after.all:
        self.run.shop.removed()

    with it("should find what the rule finds now in a file that did not change"):
        expect((TOO_MANY_PARAMETERS in self.run.found_before, TOO_MANY_PARAMETERS in self.run.found_now)).to(equal((False, True)))

    with it("should read no file again"):
        expect(self.run.parsed).to(be_empty)

    with it("should keep no figure a measuring tool gave before, as another version may give another"):
        expect(self.run.paths_kept).to(be_false)

    with it("should run no rule again whose results that code made"):
        expect(self.run.again_by_the_code_that_ran()).to(contain(TOO_MANY_PARAMETERS))

    with it("should no longer find what only the rule as it was found"):
        expect(self.run.again_as_before()).not_to(contain(TOO_MANY_PARAMETERS))

def rules_of_operation(names: Graph, class_name: str) -> dict[str, str]:
    """What each rule of the operation of class_name says once its folder is opened, by slug."""
    in_graph = names.practices.named("clean_engineering").reading.in_graph
    shop = next(node for node in in_graph.nodes() if node.path == "shop")
    declaring = next(child for child in names.explorer_branch(shop.node_id).children if child.node.name == class_name)
    operation = next(child for child in names.explorer_branch(declaring.node.node_id).children if child.node.type == "Operation")
    return {rule.slug: rule.status for rule in operation.rules}


class RestartedShop:
    """A shop of two folders checked whole and saved, then opened by names again, as a server started after it would, once
    change was made to it."""

    def __init__(self, change: Callable[["RestartedShop"], object] = lambda _shop: None) -> None:
        self.shop = NamedShop()
        self.till = self.shop.root / "shop/till.py"
        self.till.write_text(WITHIN_LIMIT.replace("Cart", "Till"), encoding="utf-8")
        # A file no node is read from, which no check names, as a story test whose steps stand in its scenarios file.
        (self.shop.root / "shop/drawers.py").write_text("DRAWERS = 1\n", encoding="utf-8")
        self.shop.whole()
        self.found = self.shop.names.kept_in / WHOLE_CHECK_FOLDER / FINDINGS_FILE_NAME
        self.shop.names.reads.let_go()
        change(self)
        self.shop.opened()
        self.names = self.shop.names

    @property
    def said(self) -> list[str]:
        """What the tree says of the files nothing opened."""
        return [tree.label for tree in self.names.explorer_trees({"violations": True})]

    def rules_of(self, class_name: str) -> dict[str, str]:
        return rules_of_operation(self.names, class_name)

    def mend_cart(self) -> None:
        self.shop.cart.write_text(WITHIN_LIMIT, encoding="utf-8")

    def cut_short(self) -> None:
        """Leave the file as a write stopped halfway through the line of shop/till.py would."""
        kept = self.found.read_bytes()
        self.found.write_bytes(kept[: kept.rindex(b'"shop/till.py"') + 40])

    def made_unreadable(self) -> None:
        self.found.write_bytes(b"\xff\xfe not json")

    def made_by_other_rules(self) -> None:
        said, _, files = self.found.read_text(encoding="utf-8").partition("\n")
        rules = {practice: f"other than {rules}" for practice, rules in json.loads(said)["rules"].items()}
        self.found.write_text(json.dumps({**json.loads(said), "rules": rules}) + "\n" + files, encoding="utf-8")

    def removed(self) -> None:
        self.shop.removed()


def opened_after(change: Callable[[RestartedShop], object]) -> tuple[list[str], str, str]:
    """What the tree says after change and a restart, and what the rule of too many parameters says in each file."""
    restarted = RestartedShop(change)
    said = restarted.said, restarted.rules_of("Cart")[TOO_MANY_PARAMETERS], restarted.rules_of("Till")[TOO_MANY_PARAMETERS]
    restarted.removed()
    return said


# Card b87917ef2e1a: a restart left every file of this repository unchecked until it was validated again.
with description("what a whole check found, after a restart of the server") as self:
    with before.all:
        self.restarted = RestartedShop()
        self.said = self.restarted.said
        self.cart, self.till = self.restarted.rules_of("Cart"), self.restarted.rules_of("Till")
        self.changed, self.other_rules = opened_after(RestartedShop.mend_cart), opened_after(RestartedShop.made_by_other_rules)
        self.cut_short, self.unreadable = opened_after(RestartedShop.cut_short), opened_after(RestartedShop.made_unreadable)

    with after.all:
        self.restarted.removed()

    with it("should be counted on the tree before any file is opened, and say nothing of a file no node is read from"):
        expect(self.said).to(equal(["clean_engineering (2 files with broken rules not shown)"]))

    with it("should be shown on a file opened since, and no rule there as unchecked"):
        expect((self.cart[TOO_MANY_PARAMETERS], self.till[TOO_MANY_PARAMETERS])).to(equal(("violating", "passing")))
        expect([*self.cart.values(), *self.till.values()]).not_to(contain("unchecked"))

    with it("should leave a file changed since not checked, and say what it found in the others"):
        expect(self.changed).to(equal((["clean_engineering (1 file not checked, 1 file with broken rules not shown, 1 file changed since the whole check)"], "unchecked", "passing")))

    with it("should leave every file not checked once the practice's rules are others"):
        expect(self.other_rules).to(equal((["clean_engineering (3 files not checked)"], "unchecked", "unchecked")))

    with it("should open the page all the same when the file that keeps it is cut short, what it says nothing of not checked"):
        expect(self.cut_short[0]).to(equal(["clean_engineering (1 file not checked, 1 file with broken rules not shown)"]))

    with it("should open the page all the same when the file that keeps it cannot be read, every file not checked"):
        expect(self.unreadable).to(equal((["clean_engineering (3 files not checked)"], "unchecked", "unchecked")))


# The judge of b87917ef2e1a: what a validate of named files found was kept on disk only when the server stopped cleanly,
# so a server that was killed lost it.
with description("what a validate of named files found, after the server was killed") as self:
    with before.all:
        self.shop = NamedShop()
        self.shop.whole()
        self.shop.cart.write_text(WITHIN_LIMIT, encoding="utf-8")
        self.shop.names.reads.refreshed(["shop/cart.py"], self.shop.root / "checked.json")
        self.killed = self.shop.names
        self.shop.opened()
        self.cart = rules_of_operation(self.shop.names, "Cart")

    with after.all:
        self.killed.reads.let_go()
        self.shop.removed()

    with it("should be shown on the file it checked"):
        expect(self.cart[TOO_MANY_PARAMETERS]).to(equal("passing"))
