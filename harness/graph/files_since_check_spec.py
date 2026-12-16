"""What a whole check found, once a file another than the node's own changed (*FilesSinceCheck*): a rule that looks at the
whole working copy, such as whether anything calls an operation, is never shown passing on what it read before."""

from pathlib import Path
from typing import Callable, NamedTuple

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.graph import Graph
from harness.graph.saved_graph import SavedGraph
from harness.graph.two_module_shop_spec_support import CART, CART_CODE, ShopOfTwoModules
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.guidance.worked_session import NO_SESSION_OUTPUT, NoSessionOutput
from space.session.spec_support.spec_folders import SPEC_FOLDERS

UNUSED = "delete-unused-operations"
SMALL = "keep-operations-small-focused"
# A drawing of one class card, as a module keeps beside its code.
SHOP_DRAWING = (
    '<mxfile><diagram name="shop"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
    '<mxCell id="cart" value="Cart" style="swimlane" vertex="1" parent="1"><mxGeometry width="160" height="60" as="geometry"/></mxCell>'
    "</root></mxGraphModel></diagram></mxfile>\n"
)
CART_OF_TWO = "class Cart:\n    def add(self, title: str) -> str:\n        return title\n\n    def clear(self) -> None:\n        return None\n"


def caller_of(name: str, operation: str) -> str:
    """A class called name that calls operation of the cart."""
    return f"from shop.cart import Cart\n\n\nclass {name}:\n    def run(self, cart: Cart) -> None:\n        cart.{operation}\n"


def rules_of_cart(names: Graph) -> set[str]:
    """Each status a rule has on the cart of *ShopOfTwoModules*, its code opened."""
    in_graph = names.practices.named("clean_engineering").reading.in_graph
    names.reads.open_path("clean_engineering", CART)
    declared = next(node for node in in_graph.nodes("OoadClass") if node.name == "Cart" and node.source_file.endswith(".py"))
    return {rule.status for rule in names.explorer_branch(declared.node_id).rules}


class Said(NamedTuple):
    """What one rule says of an operation of the cart, and whether that may be out of date."""

    status: str
    may_be_outdated: bool


class CheckedShop:
    """A shop checked whole, whose till calls the cart's ``add`` and nothing its ``clear``, opened by names; with restarted,
    the server started again after each change made to it."""

    def __init__(self, change: Callable[[Path], object], restarted: bool = False, then: Callable[[Graph], object] = lambda _names: None, made_first: Callable[[Path], object] = lambda _root: None) -> None:
        self._folder = SPEC_FOLDERS.temporary()
        self.root = Path(self._folder.name).resolve()
        (self.root / "shop").mkdir()
        (self.root / "shop/cart.py").write_text(CART_OF_TWO, encoding="utf-8")
        (self.root / "shop/till.py").write_text(caller_of("Till", "add('a')"), encoding="utf-8")
        made_first(self.root)
        self._opened()
        self.names.reads.whole_check.checked_at(["."], None, self.root / "whole.json")
        self.said()
        if restarted:
            self.names.reads.saving.wait_until_saved()
            self.names.reads.let_go()
        change(self.root)
        if restarted:
            self._opened()
        then(self.names)
        self.found = self.said()
        root = self.names.explorer_trees({"violations": True})[0]
        self.root_says = root.files_changed_since_check, root.label
        self.names.reads.let_go()
        self._folder.cleanup()

    def _opened(self) -> None:
        self.names = Graph([practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key == "clean_engineering"])
        self.names.kept_in = self.root / ".sessions/main"
        self.names.kept_in.mkdir(parents=True, exist_ok=True)
        self.names.reads.open_names(self.root)

    def said(self) -> dict[str, Said]:
        """What the rule for operations nothing calls says of each operation of the cart once it is opened."""
        return said_of(self.names, UNUSED)


def said_of(names: Graph, slug: str, class_name: str = "Cart") -> dict[str, Said]:
    in_graph = names.practices.named("clean_engineering").reading.in_graph
    names.reads.open_path("clean_engineering", f"shop/{class_name.lower()}")
    declaring = next(node for node in in_graph.nodes("OoadClass") if node.name == class_name and node.source_file.endswith(".py"))
    return {child.node.name: Said(rule.status, slug in child.outdated_rules) for child in names.explorer_branch(declaring.node_id).children for rule in child.rules if rule.slug == slug}


def sell_nothing(root: Path) -> None:
    (root / "shop/till.py").unlink()


def clear_from_a_drawer(root: Path) -> None:
    (root / "shop/drawer.py").write_text(caller_of("Drawer", "clear()"), encoding="utf-8")


def check_cart(names: Graph) -> None:
    names.reads.refreshed(["shop/cart.py"], Path(names.folder) / "checked.json")


# The judge of 7b16f601a: with validation_reports_spec.py deleted, ValidationReport.remove still passed the rule that asks
# for a proving test, and a new spec that called HeldForAnswer.drop left the finding there as current.
with description("what a whole check found on an operation, once another file changed") as self:
    with before.all:
        self.same = CheckedShop(lambda _root: None)
        self.gone, self.gone_restarted = CheckedShop(sell_nothing), CheckedShop(sell_nothing, restarted=True)
        self.added, self.added_restarted = CheckedShop(clear_from_a_drawer), CheckedShop(clear_from_a_drawer, restarted=True)
        self.checked_again = CheckedShop(clear_from_a_drawer, then=check_cart)

    with it("should be shown as found while no file changed"):
        expect(self.same.found).to(equal({"add": Said("passing", False), "clear": Said("violating", False)}))
        expect(self.same.root_says).to(equal((0, "clean_engineering")))

    with context("whose only caller is gone"):
        with it("should say it is not checked, never that it passes"):
            expect([shop.found["add"] for shop in (self.gone, self.gone_restarted)]).to(equal([Said("unchecked", False)] * 2))

    with context("that a new file calls"):
        with it("should show what was found, and say it may be out of date"):
            expect([shop.found["clear"] for shop in (self.added, self.added_restarted)]).to(equal([Said("violating", True)] * 2))

        with it("should say how many files changed on the practice's root"):
            said = 1, "clean_engineering (1 file not checked, 1 file changed since the whole check)"
            expect([self.added.root_says, self.added_restarted.root_says]).to(equal([said, said]))

    with context("whose own file was checked again"):
        with it("should be as the check found it"):
            expect(self.checked_again.found).to(equal({"add": Said("passing", False), "clear": Said("passing", False)}))


# The judge of 7b16f601a: 45 ooad-class.new_member on one class changed no rule of it, where a change by hand shows them
# as not checked.
with description("a class a node tool edits after a whole check") as self:
    with before.all:
        shop = ShopOfTwoModules()
        names = shop.graph
        names.reads.whole_check.checked_at(["."], None, Path(names.folder) / "whole.json")
        self.before = rules_of_cart(names)
        shop.new_member(CART_CODE, CART, "late(): None")
        self.after = rules_of_cart(names)

    with it("should hold what the check found before the edit"):
        expect(self.before).not_to(contain("unchecked"))

    with it("should have no rule passing on what the check read"):
        expect(self.after & {"passing", "violating", "candidate"}).to(be_empty)


class SessionRoot:
    """What a practice has in a session that names one folder for it, root, and nothing for its fidelities."""

    session = None

    def __init__(self, root: Path) -> None:
        self.folder = root

    def of_fidelity(self, fidelity) -> NoSessionOutput:
        return NO_SESSION_OUTPUT


# The judge of b87917ef2e1a: on this repository, with nothing changed, the tree counted 44 files changed since the whole
# check, so the 15 rules that read the whole copy never said "passing". The session names a folder for each practice, and
# the module drawings it leaves out were taken as deleted. The whole check now runs on the graph opened by names
# (68c063cf7), so it reads only what that graph lists, and a code file it read is the one that can go.
with description("a whole check of practices their session gives a folder each") as self:
    with before.all:
        self._folder = SPEC_FOLDERS.temporary()
        root = Path(self._folder.name).resolve()
        (root / "shop/.context").mkdir(parents=True)
        (root / ".context").mkdir()
        (root / "shop/cart.py").write_text(CART_OF_TWO, encoding="utf-8")
        (root / "shop/till.py").write_text("class Till:\n    def ring(self) -> None:\n        return None\n", encoding="utf-8")
        (root / "shop/.context/shop-model.drawio").write_text(SHOP_DRAWING, encoding="utf-8")
        (root / ".context/story-map.md").write_text("# Story map\n\n## Sell\n\n### Fill cart\n", encoding="utf-8")
        practices = [practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key in ("stories", "clean_engineering")]
        for practice in practices:
            practice.work_in(SessionRoot(root / ".context" if practice.key == "stories" else root))
        self.engineering = next(practice for practice in practices if practice.key == "clean_engineering")
        names = Graph(practices)
        names.kept_in = root / ".sessions/main"
        names.kept_in.mkdir(parents=True, exist_ok=True)
        names.reads.open_names(root)
        check = names.reads.whole_check
        check.checked_at(["."], None, root / "whole.json")
        check.look_again()
        self.changed = check.files_changed_since(self.engineering)
        (root / "shop/till.py").unlink()
        check.look_again()
        self.gone = check.files_changed_since(self.engineering)
        names.reads.let_go()

    with after.all:
        self._folder.cleanup()

    with it("should count no file changed while none did"):
        expect(self.changed).to(be_empty)

    with it("should count a file the check read as gone once it is gone from disk"):
        expect(self.gone).to(equal(["shop/till.py"]))


def measures_of_cart(names: Graph) -> dict[str, object]:
    """Each measure the tree shows on the cart of *ShopOfTwoModules*, its code opened, by name."""
    in_graph = names.practices.named("clean_engineering").reading.in_graph
    names.reads.open_path("clean_engineering", CART)
    declared = next(node for node in in_graph.nodes("OoadClass") if node.name == "Cart" and node.source_file.endswith(".py"))
    return {metric.name: metric.value for metric in names.explorer_branch(declared.node_id).metrics}


# The judge of b87917ef2e1a: after 24 operations were added to a class by ooad-class.new_member, the tree still said it had
# 6 methods, where it had 30, and no validate or whole check mended it.
with description("the measures of a class a node tool edits") as self:
    with before.all:
        shop = ShopOfTwoModules({".context/config.json": '{"code_measures": {}}'})
        names = shop.graph
        self.before = measures_of_cart(names)
        shop.new_member(CART_CODE, CART, "late(): None")
        self.after = measures_of_cart(names)

    with it("should count the member the edit added"):
        expect((self.before.get("method_count"), self.after.get("method_count"))).to(equal((1, 2)))


def cart_totals(root: Path) -> None:
    (root / "shop/cart.py").write_text(CART_OF_TWO + "\n    def total(self) -> int:\n        return 0\n", encoding="utf-8")


# The judge of b87917ef2e1a: a rule that reads another file than its node's, such as interaction-carries-a-whole-pair, which
# reads the steps of a scenarios file, kept saying "passing" once that file changed.
with description("what a whole check found on an operation, once a file holding what it calls changed") as self:
    with before.all:
        said: dict[str, dict[str, Said]] = {}
        CheckedShop(lambda _root: None, then=lambda names: said.update(same=said_of(names, SMALL, "Till")))
        CheckedShop(cart_totals, then=lambda names: said.update(changed=said_of(names, SMALL, "Till")))
        self.said = said

    with it("should say a rule that may read that file is not checked, never that it passes"):
        expect(self.said["changed"]["run"]).to(equal(Said("unchecked", False)))

    with it("should say nothing may be out of date while no file it links to changed"):
        expect(self.said["same"]["run"]).to(equal(Said("passing", False)))


TOO_MANY_PARAMETERS = "limit-operation-parameters"
TILL_OF_MANY_PARAMETERS = "class Till:\n    def ring(self, title, author, price, count, shelf, shop, day):\n        return title\n"


def till_calls(operation: str) -> Callable[[Path], object]:
    return lambda root: (root / "shop/till.py").write_text(caller_of("Till", operation), encoding="utf-8")


def till_calls_nothing(root: Path) -> None:
    (root / "shop/till.py").write_text("class Till:\n    def run(self) -> None:\n        return None\n", encoding="utf-8")


def till_of_many_parameters(root: Path) -> None:
    (root / "shop/till.py").write_text(TILL_OF_MANY_PARAMETERS, encoding="utf-8")


class RepositoryCheckedAgain:
    """What a check of the repository reports, made after change and a restart of the server, on a shop checked whole
    before: change is made after before, which is made before that first check."""

    def __init__(self, change: Callable[[Path], object], made_first: Callable[[Path], object] = lambda _root: None) -> None:
        self.found: list[tuple[str, str]] = []
        CheckedShop(change, restarted=True, then=self._checked, made_first=made_first)

    def _checked(self, names: Graph) -> None:
        at = Path(names.folder) / "again.json"
        names.reads.refreshed(["."], at)
        self.found = sorted((violation.rule, violation.node_id) for violation in SavedGraph.from_file(at).violations())

    def unused(self, operation: str) -> bool:
        return any(rule == UNUSED and node.endswith(f":{operation}:Cart") for rule, node in self.found)

    def unused_class(self, name: str) -> bool:
        return any(rule == "delete-unused-classes" and node.endswith(f":{name}") for rule, node in self.found)

    def broken_in(self, file: str) -> list[str]:
        return [rule for rule, node in self.found if file in node]


# The review of 23b4b00b0916: a check of the repository reads a file whose kept findings stand only when a changed file
# uses what it declares by name; one that changed so it no longer calls it at all changes what the rules find there too.
with description("a check of the repository after a restart, a file beside one whose findings stand changed") as self:
    with before.all:
        self.calls_clear = RepositoryCheckedAgain(till_calls("clear()"))
        self.calls_nothing = RepositoryCheckedAgain(till_calls_nothing)

    with context("so that it still names the class but calls another of its operations"):
        with it("should find the operation nothing calls now"):
            expect(self.calls_clear.unused("add")).to(equal(True))

        with it("should no longer find the operation it calls now"):
            expect(self.calls_clear.unused("clear")).to(equal(False))

    with context("so that it no longer names the class at all"):
        with it("should find the class nothing uses now"):
            expect(self.calls_nothing.unused_class("Cart")).to(equal(True))


# The review of 23b4b00b0916: a file the last check found broken, deleted since.
with description("a check of the repository after a restart, a file the last check found broken deleted since") as self:
    with before.all:
        self.checked = RepositoryCheckedAgain(sell_nothing, made_first=till_of_many_parameters)

    with it("should report none of its old violations"):
        expect(self.checked.broken_in("till")).to(be_empty)
