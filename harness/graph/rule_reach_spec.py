"""The rules a refresh runs again: a refresh of a file checks the node rules again only on the nodes the change reaches,
the nodes read from the files it read and those one edge away from them, before the change and after it, and each
node whose facts or place changed; every other node keeps the violations found on it before. A check over the whole
practice runs again only when a fact it reads changed, or a node of its types came or went. CDR 0005, build step 6
(harness/graph/.context/cdr/0005-session-graph-is-cached-and-filters-never-build.md)."""

import sys
import time
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_below, be_empty, contain, equal, expect  # noqa: E402
from mamba import before, context, description, it  # noqa: E402

from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files  # noqa: E402
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall  # noqa: E402
from harness.graph.rule_fixture import RuleFixture  # noqa: E402
from harness.graph.saved_graph import SavedGraph  # noqa: E402

_PRICE_LIST = "class PriceList:\n    def price(self, sku: str) -> int:\n        return len(sku)\n"
# A shop whose cart holds the price list it is handed, and a ledger nothing uses, whose operation takes five parameters.
_SHOP = {
    "shop/price_list.py": _PRICE_LIST,
    "shop/cart.py": (
        "from shop.price_list import PriceList\n\n\n"
        "class Cart:\n"
        "    def __init__(self, prices: PriceList) -> None:\n        self.prices = prices\n\n"
        "    def total(self, sku: str) -> int:\n        return self.prices.price(sku)\n"
    ),
    "shop/ledger.py": "class Ledger:\n    def record(self, day, amount, payer, payee, note):\n        return day\n",
}
_PRICE_LIST_IN_CENTS = _PRICE_LIST + "\n# priced in cents\n"
# The shop as a module whose card names a seam term, Basket, that no class of it declares: a finding of the check over the
# whole practice that compares each module's card with its code (``card_drift``).
_SHOP_MODULE = {
    **_SHOP,
    "shop/.context/module-context.md": (
        "# shop\n*Shop* is what shop keeps.\n\n- **Seam (terms):** Cart, Basket\n- **Dependencies (one-way):** *(none)*\n\n"
        "## Constraint\n\nUse the seam only.\n"
    ),
}
_CARD_CHECK = "seam-names-current-code"
_PRICE_LIST_WITH_BASKET = _PRICE_LIST + "\n\nclass Basket:\n    def size(self) -> int:\n        return 0\n"


def _violations(fixture: RuleFixture) -> list[tuple[str, str, str]]:
    """Every violation on the fixture's nodes, as the node, the rule and the message, sorted."""
    nodes = fixture.practice.reading.in_graph.nodes()
    return sorted((node.node_id, violation.rule, violation.message) for node in nodes for violation in node.rules.violations)


def _checked_nodes(lines: list[str]) -> list[str]:
    """The names of the nodes whose rules a refresh's progress says it checked: ``clean_engineering · rules · 2/9 ·
    OoadClass Cart``."""
    return [line.rsplit(" ", 1)[-1] for line in lines if " · rules · " in line]


def _checks_run(lines: list[str]) -> list[str]:
    """The slugs of the checks over the whole practice a refresh's progress says it ran: ``clean_engineering · rule
    deep-module · 3/40``."""
    return [line.split(" · ")[1].removeprefix("rule ") for line in lines if " · rule " in line]


def _refreshed(files: dict[str, str], price_list: str, file: str = "shop/price_list.py") -> tuple[RuleFixture, list[str]]:
    """The files read whole, then refreshed after the price list, or file, is written as price_list, with the refresh's
    progress."""
    held = practice_from_files(files)
    written = held.root / file
    written.write_text(price_list, encoding="utf-8")
    progress: list[str] = []
    with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=progress.append)):
        held.practice.reading.graph.refresh([str(written)])
    return held, progress


with description("a graph refreshed with one changed file") as self:
    with before.all:
        self.held, self.progress = _refreshed(_SHOP, _PRICE_LIST_IN_CENTS)
        self.fresh = practice_from_files({**_SHOP, "shop/price_list.py": _PRICE_LIST_IN_CENTS})

    with it("should check the rules again on the nodes read from that file"):
        expect(_checked_nodes(self.progress)).to(contain("PriceList", "price"))

    with it("should check the rules again on a node one edge away from them"):
        expect(_checked_nodes(self.progress)).to(contain("Cart"))

    with it("should not check the rules again on a node the change does not reach"):
        expect([name for name in _checked_nodes(self.progress) if name in {"Ledger", "record"}]).to(be_empty)

    with it("should keep the violation found before on a node it does not check again"):
        expect([rule for node_id, rule, message in _violations(self.held) if node_id.endswith(":record:Ledger")]).to(contain("limit-operation-parameters"))

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))

    with context("with a module card, which a check over the whole practice compares with the module's code"):
        with context("that the change leaves as the code holds it"):
            with before.all:
                self.held, self.progress = _refreshed(_SHOP_MODULE, _PRICE_LIST_IN_CENTS)
                self.fresh = practice_from_files({**_SHOP_MODULE, "shop/price_list.py": _PRICE_LIST_IN_CENTS})

            with it("should not run that check again"):
                expect(_checks_run(self.progress)).not_to(contain(_CARD_CHECK))

            with it("should keep what that check found before"):
                expect([rule for node_id, rule, message in _violations(self.held) if "Basket" in message]).to(equal([_CARD_CHECK]))

            with it("should hold the violations a fresh build of the changed files finds"):
                expect(_violations(self.held)).to(equal(_violations(self.fresh)))

        with context("that the change brings in line with the code"):
            with before.all:
                self.held, self.progress = _refreshed(_SHOP_MODULE, _PRICE_LIST_WITH_BASKET)
                self.fresh = practice_from_files({**_SHOP_MODULE, "shop/price_list.py": _PRICE_LIST_WITH_BASKET})

            with it("should run that check again"):
                expect(_checks_run(self.progress)).to(contain(_CARD_CHECK))

            with it("should hold the violations a fresh build of the changed files finds"):
                expect(_violations(self.held)).to(equal(_violations(self.fresh)))


def _refreshed_from_saved(files: dict[str, str], price_list: str) -> RuleFixture:
    """The files read whole, every node holding no violation then made to hold no rules, as a graph held from its saved
    file holds them, then refreshed after the price list is written as price_list, noting each node the refresh made
    rules for (made): a check lets the rules of a node it found nothing on go again."""
    held = practice_from_files(files)
    for node in held.practice.reading.in_graph.nodes():
        if not node.rules.violations:
            node.forget_rules()
    in_graph = held.practice.reading.in_graph
    held.made = set()
    made_before = in_graph.rules_made
    in_graph.rules_made = lambda node: (held.made.add(id(node)), made_before(node))
    written = held.root / "shop/price_list.py"
    written.write_text(price_list, encoding="utf-8")
    held.practice.reading.graph.refresh([str(written)])
    return held


# GitHub #187: an after-edit check of one file made the rules of every node of a large graph, held from its saved file
# with rules on the violating nodes alone, only to forget what they found, and took seconds before any rule ran.
with description("a graph held from its saved file, refreshed with one changed file") as self:
    with before.all:
        self.held = _refreshed_from_saved(_SHOP, _PRICE_LIST_IN_CENTS)

    with it("should make no rules on a node the change does not reach, whose type carries no rule it runs again"):
        unmade = [(node.type, node.name) for node in self.held.practice.reading.in_graph.nodes() if node._rules is None and id(node) not in self.held.made]
        expect(unmade).to(equal([("Operation", "__init__"), ("Parameter", "sku")]))


def _reach_over_shop() -> tuple[RuleFixture, "RuleReach"]:
    """The shop read whole, with a reach of a refresh started over it, which keeps each practice's log of edges."""
    from harness.graph.rule_reach import RuleReach

    held = practice_from_files(_SHOP)
    return held, RuleReach(held.practice.reading.graph)


def _edge_to(held: RuleFixture, name: str):
    """The first edge of the shop reaching the node called name."""
    index = held.practice.reading.in_graph.edge_index
    return next(edge for edge in index.of() if edge.child.name == name)


with description("the reach of a refresh, which compares edges by the log each practice's edges keep") as self:
    with context("with an edge dropped and recorded again as it was, as a link worked out again finds it"):
        with before.all:
            self.held, self.reach = _reach_over_shop()
            index = self.held.practice.reading.in_graph.edge_index
            edge = _edge_to(self.held, "total")
            index.drop_edges([edge])
            index.record(edge.type, edge.parent, edge.child, edge.facts)

        with it("should not change the practice"):
            expect(self.reach.changes(self.held.practice)).to(equal(False))

    with context("with an edge dropped"):
        with before.all:
            self.held, self.reach = _reach_over_shop()
            self.edge = _edge_to(self.held, "total")
            self.held.practice.reading.in_graph.edge_index.drop_edges([self.edge])

        with it("should change the practice"):
            expect(self.reach.changes(self.held.practice)).to(equal(True))

        with it("should reach both ends of the edge"):
            expect(self.reach.reached).to(contain(id(self.edge.parent), id(self.edge.child)))

    with context("with no edge changed"):
        with before.all:
            from harness.graph.edge import Edge

            self.held, self.reach = _reach_over_shop()
            compared = Edge.compared_as
            self.keyed = []

            def counted(edge):
                self.keyed.append(edge)
                return compared(edge)

            Edge.compared_as = counted
            try:
                self.reach.changes(self.held.practice)
            finally:
                Edge.compared_as = compared

        with it("should key no edge to compare it"):
            expect(self.keyed).to(be_empty)


# Card 2f5349326f11: a price list whose two operations share one body, a finding of a check over the whole practice on
# a node of the file refreshed; the refresh reads that node again the same as it was.
_BODY = "        total = 0\n        for line in lines:\n            total += line.price * line.quantity - line.discount\n        return total + self.tax(total)\n"
_DUPLICATED_PRICE_LIST = (
    "class PriceList:\n"
    f"    def total(self, lines: list) -> int:\n{_BODY}\n"
    f"    def sum_of(self, lines: list) -> int:\n{_BODY}\n"
    "    def tax(self, total: int) -> int:\n        return total // 10\n"
)
_DUPLICATED_SHOP = {**_SHOP, "shop/price_list.py": _DUPLICATED_PRICE_LIST}
_DUPLICATION_CHECK = "eliminate-duplication"

with description("a graph refreshed with one file whose nodes are read again as they were"):
    with before.all:
        self.held, self.progress = _refreshed(_DUPLICATED_SHOP, _DUPLICATED_PRICE_LIST + "\n# priced in cents\n")
        self.fresh = practice_from_files({**_DUPLICATED_SHOP, "shop/price_list.py": _DUPLICATED_PRICE_LIST + "\n# priced in cents\n"})

    with it("should not run again a check over the whole practice that reads none of what changed"):
        expect(_checks_run(self.progress)).not_to(contain(_DUPLICATION_CHECK))

    with it("should keep on the node read again what that check found on the node it replaces"):
        expect([rule for node_id, rule, message in _violations(self.held) if node_id.endswith(":PriceList") or ":PriceList." in node_id or node_id.endswith("PriceList")]).to(contain(_DUPLICATION_CHECK))

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))


# Card 2f5349326f11: a comment written above the price list moves every line of it, and nothing a check over the whole
# practice that declares its facts reads; running such checks again for a line move took most of a second a refresh.
_MOVED_PRICE_LIST = "# priced in cents\n" + _DUPLICATED_PRICE_LIST

with description("a graph refreshed with one file whose nodes moved lines and kept their facts"):
    with before.all:
        self.held, self.progress = _refreshed(_DUPLICATED_SHOP, _MOVED_PRICE_LIST)
        self.fresh = practice_from_files({**_DUPLICATED_SHOP, "shop/price_list.py": _MOVED_PRICE_LIST})

    with it("should run again no check over the whole practice, since none reads lines"):
        expect(_checks_run(self.progress)).to(be_empty)

    with it("should hold the violations a fresh build of the changed files finds, at the lines they moved to"):
        expect(_violations_at(self.held)).to(equal(_violations_at(self.fresh)))


def _violations_at(fixture: RuleFixture) -> list[tuple[str, str, str, int]]:
    """Every violation on the fixture's nodes, as the node, the rule, the message and its line, sorted."""
    nodes = fixture.practice.reading.in_graph.nodes()
    return sorted((node.node_id, violation.rule, violation.message, violation.line or 0) for node in nodes for violation in node.rules.violations)


def _change_so_far(changed) -> "ChangeSoFar":
    """What a refresh started over the shop changed so far, once changed has changed the shop's practice."""
    held, reach = _reach_over_shop()
    changed(held)
    return reach.so_far(held.practice)


def _facts_of_edge_changed(held: RuleFixture) -> None:
    edge = _edge_to(held, "total")
    held.practice.reading.in_graph.edge_index.record(edge.type, edge.parent, edge.child, {"line": [42]})


def _edge_dropped(held: RuleFixture) -> None:
    held.practice.reading.in_graph.edge_index.drop_edges([_edge_to(held, "total")])


def _reach_kept_by_build(held: RuleFixture) -> "RuleReach":
    """A reach of a refresh started over held's graph and kept by its build, as a refresh keeps it while its readings
    read, so each fact set on a node is noted in it."""
    from harness.graph.rule_reach import RuleReach

    graph = held.practice.reading.graph
    reach = graph.build._reach = RuleReach(graph)
    return reach


def _node_called(held: RuleFixture, name: str):
    return next(node for node in held.practice.reading.in_graph.nodes() if node.name == name)


# Card 2f5349326f11: a comment written mid-file moves the lines an invokes edge keeps, and a comment at the end of a file
# sets its folder's imports again as lists where a read made them tuples; neither joins any nodes in another way, so a
# reading that reads which nodes an edge joins, and no edge facts, need not work its facts out again.
with description("what a refresh changed so far in a practice (ChangeSoFar)") as self:
    with context("with an edge whose facts alone changed"):
        with before.all:
            self.change = _change_so_far(_facts_of_edge_changed)
            self.kind = _edge_to(practice_from_files(_SHOP), "total").kind

        with it("should count the edge's kind among the kinds whose edges changed"):
            expect(self.change.edge_kinds).to(contain(self.kind))

        with it("should not count it among the kinds whose edges join other nodes"):
            expect(self.change.joined_kinds).to(be_empty)

    with context("with an edge dropped"):
        with before.all:
            self.change = _change_so_far(_edge_dropped)
            self.kind = _edge_to(practice_from_files(_SHOP), "total").kind

        with it("should count the edge's kind among the kinds whose edges join other nodes"):
            expect(self.change.joined_kinds).to(equal({self.kind}))

    with context("with a fact set again to a value that means the same, a list in place of a tuple"):
        with before.all:
            def set_again(held: RuleFixture) -> None:
                _node_called(held, "Ledger").set_fact("weights", [1, 2])

            def made(held: RuleFixture) -> None:
                _node_called(held, "Ledger").set_fact("weights", (1, 2))

            held = practice_from_files(_SHOP)
            made(held)
            reach = _reach_kept_by_build(held)
            set_again(held)
            self.change = reach.so_far(held.practice)

        with it("should not count the fact as changed"):
            expect(self.change.facts).to(be_empty)

    with context("with a fact set to another value"):
        with before.all:
            held = practice_from_files(_SHOP)
            _node_called(held, "Ledger").set_fact("weights", (1, 2))
            reach = _reach_kept_by_build(held)
            _node_called(held, "Ledger").set_fact("weights", [1, 3])
            self.change = reach.so_far(held.practice)

        with it("should count the fact as changed"):
            expect(self.change.facts).to(equal({"weights"}))

    # Card 81a03d844366: a root script's imports are kept on the practice's root (imported_classes_outside), which no
    # list of nodes holds, and the code-use checks over the whole practice read them there.
    with context("with a fact set to another value on the practice's root"):
        with before.all:
            held = practice_from_files(_SHOP)
            root = held.practice.reading.in_graph.root
            root.set_fact("imported_classes_outside", {"run.py": {"module": "", "classes": ["Cart"]}})
            reach = _reach_kept_by_build(held)
            root.set_fact("imported_classes_outside", {"run.py": {"module": "", "classes": ["Ledger"]}})
            self.change = reach.so_far(held.practice)

        with it("should count the fact as changed"):
            expect(self.change.facts).to(equal({"imported_classes_outside"}))

    # Card c03d9fe96bb4: UX keeps each link a read finds reaching nothing on its root, one entry more each time
    # (unreached_story_links), and an epic renamed under 1,000 interaction pairs set it 1,000 times, each compared as text
    # whole: 0.77 s of the rename (sample lock-c03d sample-epic-rename, RuleReach._means_another < setting_fact <
    # _ServedStoryLinks._unreached).
    with context("with a fact on the practice's root set again and again, one entry longer each time"):
        with before.all:
            held = practice_from_files(_SHOP)
            root = held.practice.reading.in_graph.root
            root.set_fact("unreached_story_links", [])
            reach = _reach_kept_by_build(held)
            entries = [{"file": "ux/guidance-page.md", "line": line, "link": f"[step](sell-books/fill-cart/add-book/step-{line})"} for line in range(1, 1001)]
            started = time.perf_counter()
            for count in range(1, len(entries) + 1):
                root.set_fact("unreached_story_links", entries[:count])
            self.took = time.perf_counter() - started
            self.change = reach.so_far(held.practice)

        with it("should count the fact as changed"):
            expect(self.change.facts).to(equal({"unreached_story_links"}))

        with it("should compare it once it is counted changed no more, each setting taking as long however long the fact is"):
            expect(self.took).to(be_below(0.05))


def _read_again(held: RuleFixture, node):
    """A node of node's identity and place, as a refresh reads a node again from its file, held in node's place."""
    from harness.graph.graph import Node
    from harness.graph.location import Location
    from harness.graph.saved_graph import NodeIdentity

    part = held.practice.reading.in_graph
    part.drop([node])
    again = Node(held.practice, NodeIdentity(type=node.type, node_id=node.node_id, name=node.name), node.source)
    return part.add(again, node.node_id, Location(node.source.file, node.source.start_line, node.source.end_line))


def _nodes_walked_by(ask) -> int:
    """How many times ask walks a practice's every node (``PracticeNodes.nodes``) while it runs."""
    from harness.graph.graph import PracticeNodes

    walked = PracticeNodes.nodes
    counted = [0]

    def counting(part, type=None):
        counted[0] += type is None
        return walked(part, type)

    PracticeNodes.nodes = counting
    try:
        ask()
    finally:
        PracticeNodes.nodes = walked
    return counted[0]


# Card 2f5349326f11: what a refresh changed so far was worked out by walking every node of the practice, before and now,
# about two dozen times a refresh, 0.13 s of a one-file check on this repository; the nodes that came and went are read
# from the log each practice's nodes keep, as its edges keep theirs.
with description("what a refresh changed so far in a practice, from the log of the nodes that came and went") as self:
    with context("with a node dropped and read again under its identity"):
        with before.all:
            held, reach = _reach_over_shop()
            self.before = _node_called(held, "Ledger")
            self.again = _read_again(held, self.before)
            self.walked = _nodes_walked_by(lambda: setattr(self, "change", reach.so_far(held.practice)))

        with it("should pair the node read again with the one it replaces"):
            expect([(before.name, id(now)) for before, now in self.change.pairs]).to(equal([("Ledger", id(self.again))]))

        with it("should count no type as come or gone"):
            expect(self.change.types).to(be_empty)

        with it("should walk none of the practice's nodes"):
            expect(self.walked).to(equal(0))

    with context("with a node dropped"):
        with before.all:
            held, reach = _reach_over_shop()
            self.ledger = _node_called(held, "Ledger")
            held.practice.reading.in_graph.drop([self.ledger])
            self.change = reach.so_far(held.practice)

        with it("should count its type as come or gone"):
            expect(self.change.types).to(equal({self.ledger.type}))

        with it("should name the file it was read from"):
            expect(self.change.dropped_files).to(equal({self.ledger.source.file}))

    with context("with every node forgotten, then one read again"):
        with before.all:
            held, reach = _reach_over_shop()
            ledger = _node_called(held, "Ledger")
            part = held.practice.reading.in_graph
            root = part.root
            part.forget_all()
            part.hold_root(root)
            self.again = _read_again(held, ledger)
            self.change = reach.so_far(held.practice)

        with it("should pair the node read again with the one it replaces, as a walk of every node finds it"):
            expect([(before.name, id(now)) for before, now in self.change.pairs]).to(equal([("Ledger", id(self.again))]))

        with it("should count the types of the nodes gone as come or gone"):
            expect(self.change.types).to(contain("OoadClass"))


# Card 2f5349326f11: a statement added to a body, below a comment added above its class, moves the lines of every node
# of the file and changes the body's facts, but joins no nodes in another way: the checks of how code is used, which
# read which classes and members there are, how they join and the decorators above them, find what they found.
_LEDGER = "shop/ledger.py"
_LEDGER_EDITED = "# The shop's books.\nclass Ledger:\n    def record(self, day, amount, payer, payee, note):\n        kept = day\n        return kept\n"
_UNUSED_CLASS_CHECK = "delete-unused-classes"


def _line_of(held: RuleFixture, rule: str, name: str) -> tuple:
    """The lines of the violation of rule on the node called name, with the node's own."""
    node = _node_called(held, name)
    return [(violation.line, violation.end_line) for violation in node.rules.violations if violation.rule == rule], (node.source.start_line, node.source.end_line)


with description("a graph refreshed with a statement added to a body of a class nothing uses, and its lines moved"):
    with before.all:
        self.held, self.progress = _refreshed(_SHOP, _LEDGER_EDITED, _LEDGER)
        self.fresh = practice_from_files({**_SHOP, _LEDGER: _LEDGER_EDITED})

    with it("should not run again the checks of how code is used"):
        expect(_checks_run(self.progress)).not_to(contain(_UNUSED_CLASS_CHECK))

    with it("should keep what they found on the class read again, at the class's new lines"):
        found, lines = _line_of(self.held, _UNUSED_CLASS_CHECK, "Ledger")
        expect(found).to(equal([lines]))

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))


_LEDGER_DECORATED = "@total_ordering\nclass Ledger:\n    def record(self, day, amount, payer, payee, note):\n        return day\n"

with description("a graph refreshed with a decorator written above a class nothing uses"):
    with before.all:
        self.held, self.progress = _refreshed(_SHOP, _LEDGER_DECORATED, _LEDGER)
        self.fresh = practice_from_files({**_SHOP, _LEDGER: _LEDGER_DECORATED})

    with it("should run the checks of how code is used again, since a way the project reaches code may read the decorator"):
        expect(_checks_run(self.progress)).to(contain(_UNUSED_CLASS_CHECK))

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))


# Card 81a03d844366: a script in no folder imports the classes it runs, and its imports are kept on the practice's root
# (imported_classes_outside), which the checks of how code is used read.
_RUN_SCRIPT = "run.py"
_RUN_WITH_LEDGER = "from shop.ledger import Ledger\n\nLedger().record(1, 2, 3, 4, 5)\n"

with description("a graph refreshed with a script in no folder that now imports a class nothing used"):
    with before.all:
        files = {**_SHOP, _RUN_SCRIPT: "from shop.cart import Cart\n\nprint(Cart)\n"}
        self.held, self.progress = _refreshed(files, _RUN_WITH_LEDGER, _RUN_SCRIPT)
        self.fresh = practice_from_files({**files, _RUN_SCRIPT: _RUN_WITH_LEDGER})

    with it("should run the checks of how code is used again"):
        expect(_checks_run(self.progress)).to(contain(_UNUSED_CLASS_CHECK))

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))


def _refreshed_unchecked_then_checked(files: dict[str, str], price_list: str, saved_between: bool = False) -> tuple[RuleFixture, list[str]]:
    """The files read whole, then refreshed with no rules after the price list is written as price_list, as a cdd server
    restarted or a view reads the files it finds changed; with saved_between, the graph then held again from what it saves,
    as the next restart holds it; then the same file refreshed with the rules, as a validate
    refreshes it, with that refresh's progress."""
    held = practice_from_files(files)
    graph = held.practice.reading.graph
    written = held.root / "shop/price_list.py"
    written.write_text(price_list, encoding="utf-8")
    graph.reads.refresh([str(written)], checks=False)
    if saved_between:
        graph.practices.hold(SavedGraph.from_text(SavedGraph.from_graph(graph).text))
    progress: list[str] = []
    with CALLS_BEING_ANSWERED.answering(ToolCall(reporter=progress.append)):
        graph.refresh([str(written)])
    return held, progress


# Card d21dd2050118: a cdd server restarted with a file changed while it was down read that file again with no rules, and
# the nodes read again lost what the checks over the whole practice found on them; the validate after it read the file
# again as it was, so its change reached no such check, and put-logic-on-the-owning-resource was never found again.
with description("a graph refreshed with no rules, then with the rules, on one file whose nodes are read again as they were"):
    with before.all:
        self.edited = _DUPLICATED_PRICE_LIST + "\n# priced in cents\n"
        self.held, self.progress = _refreshed_unchecked_then_checked(_DUPLICATED_SHOP, self.edited)
        self.fresh = practice_from_files({**_DUPLICATED_SHOP, "shop/price_list.py": self.edited})

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))

    with context("held again from what the graph saved between the two"):
        with before.all:
            self.held, self.progress = _refreshed_unchecked_then_checked(_DUPLICATED_SHOP, self.edited, saved_between=True)

        with it("should hold the violations a fresh build of the changed files finds"):
            expect(_violations(self.held)).to(equal(_violations(self.fresh)))


with description("a graph refreshed with no rules on a change a check over the whole practice reads, then with the rules"):
    with before.all:
        self.held, self.progress = _refreshed_unchecked_then_checked(_SHOP_MODULE, _PRICE_LIST_WITH_BASKET)
        self.fresh = practice_from_files({**_SHOP_MODULE, "shop/price_list.py": _PRICE_LIST_WITH_BASKET})

    with it("should run that check with the rules, though the second refresh read the file as the first left it"):
        expect(_checks_run(self.progress)).to(contain(_CARD_CHECK))

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))

    with context("held again from what the graph saved between the two"):
        with before.all:
            self.held, self.progress = _refreshed_unchecked_then_checked(_SHOP_MODULE, _PRICE_LIST_WITH_BASKET, saved_between=True)

        with it("should hold the violations a fresh build of the changed files finds"):
            expect(_violations(self.held)).to(equal(_violations(self.fresh)))


# A price list whose operation takes another name moves Cart's call off it: the node rules of Cart, one edge away, read it.
_PRICE_LIST_RENAMED = "class PriceList:\n    def cost(self, sku: str) -> int:\n        return len(sku)\n"

with description("a graph refreshed with no rules on a change that reaches a node one edge away, then with the rules"):
    with before.all:
        self.held, self.progress = _refreshed_unchecked_then_checked(_SHOP, _PRICE_LIST_RENAMED)
        self.fresh = practice_from_files({**_SHOP, "shop/price_list.py": _PRICE_LIST_RENAMED})

    with it("should check the rules again on that node"):
        expect(_checked_nodes(self.progress)).to(contain("Cart"))

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))


# Card bdf717056bba: conforms-to-schema judges each node by its own facts and the nodes one edge away, so a refresh
# checks it only on the nodes the change reached; run over the whole practice on every edit that changed an edge, it
# took 0.42 s of each after-edit check of one file on this repository.
_SCHEMA_CHECK = "conforms-to-schema"

with description("a graph refreshed with one file whose operation took another name, which changes the edges of the practice"):
    with before.all:
        self.held, self.progress = _refreshed(_SHOP, _PRICE_LIST_RENAMED)
        self.fresh = practice_from_files({**_SHOP, "shop/price_list.py": _PRICE_LIST_RENAMED})

    with it("should not run the schema check over the whole practice"):
        expect(_checks_run(self.progress)).not_to(contain(_SCHEMA_CHECK))

    with it("should not check again a node the change does not reach"):
        expect([name for name in _checked_nodes(self.progress) if name in {"Ledger", "record"}]).to(be_empty)

    with it("should hold the violations a fresh build of the changed files finds"):
        expect(_violations(self.held)).to(equal(_violations(self.fresh)))


_TWO_STORIES = """\
# Story Map — Checkout

(E) Check Out
    (E) Pay
        (S) Shopper --> Pay For Order
        (S) Shopper --> Keep Receipt
"""

_PAY_TEST = """\
# Sub-epic: Pay

## Story: Pay For Order

#### Scenario: Pay by card

*Given* the cart holds a book
*When* the Shopper pays by card
*Then* the order is paid
"""


def _stories_refreshed_at_a_later_stage() -> RuleFixture:
    """Two stories read at the story map, one with a scenario in its story test, checked; then the practice worked at
    scenarios, and the story test of the other story refreshed with a comment, which reaches no node of the story with no
    scenarios."""
    from cdd_guidance.practices.stories.stories import Stories

    held = RuleFixture(Stories, {"story-map.md": _TWO_STORIES, "check-out/pay/pay_story.test.md": _PAY_TEST})
    fidelities = held.practice.fidelities
    fidelities.current = fidelities.entries["story_map"]
    held.practice.reading.in_graph.rule_run.check()
    fidelities.current = fidelities.entries["scenarios"]
    written = held.root / "check-out/pay/pay_story.test.md"
    written.write_text(_PAY_TEST + "\n<!-- paid in cents -->\n", encoding="utf-8")
    held.practice.reading.graph.refresh([str(written)])
    return held


with description("a graph refreshed with one file after its practice moved to a later fidelity"):
    with before.all:
        self.held = _stories_refreshed_at_a_later_stage()

    with it("should hold each node the change did not reach to what the later fidelity requires"):
        keep = next(node for node in self.held.practice.reading.in_graph.nodes() if node.name == "Keep Receipt")
        expect([violation.message for violation in keep.rules.violations if violation.rule == _SCHEMA_CHECK]).to(equal([
            "Story 'Keep Receipt' has no scenarios relationship to Scenario, which the stories practice schema requires."
        ]))
