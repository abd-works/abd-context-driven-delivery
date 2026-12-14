"""What the parts that compare the operations with each other keep from one refresh to the next (card 2f5349326f11): the
bodies copied exactly, nearly, or with their names changed, and the values handed from operation to operation. After each
of several changes to the code the kept answers are what a fresh read of the same files finds, and only the operations
the change reaches are read."""

import gc
import weakref

from expects import be_true, contain, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.reading.kept_bodies import Groups, KeptOperations
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files

_FACTS = ("duplicate_of", "near_copy_of", "same_body_elsewhere", "hands_down")


def _run(name: str = "run", total: str = "total", ending: str = "", steps: int = 6) -> str:
    body = "".join(f"        {total} = {total} + {step} * rate - {step}\n" for step in range(steps))
    return f"    def {name}(self, rate: int) -> int:\n        {total} = 0\n{body}{ending}        return {total}\n"


def _hands(owner: str, name: str, onward: str) -> str:
    return f"class {owner}:\n    def {name}(self, rate: int) -> int:\n        paid = 1\n        return {onward}\n"


_FILES = {
    "shop/cart.py": f"class Cart:\n{_run()}",
    "shop/till.py": f"class Till:\n{_run()}\n{_run('walk', ending='        total = total + 1 + rate' + chr(10))}",
    "shop/yard.py": f"class Yard:\n{_run('sum_up', total='amount', steps=9)}",
    "shop/zone.py": f"class Zone:\n{_run('add_up', total='counted', steps=9)}",
    "shop/a_first.py": _hands("First", "begin", "Second().go_on(rate)"),
    "shop/b_second.py": _hands("Second", "go_on", "Third().finish(rate)"),
    "shop/c_third.py": _hands("Third", "finish", "rate"),
}
# A line written above the classes of till.py: its operations are read again with the bodies they had, so the parts that
# read only the bodies are carried, not run (card 8ec20655334b).
_TILL_MOVED_DOWN = "# The till.\n" + _FILES["shop/till.py"]
_READ_AGAIN_AS_THEY_WERE = "a copy and a near copy read again with the bodies they had"
# Each change in turn: what it does, and the files it writes.
_CHANGES = [
    (_READ_AGAIN_AS_THEY_WERE, {"shop/till.py": _TILL_MOVED_DOWN}),
    ("an operation added before every copy of its body", {"shop/aisle.py": f"class Aisle:\n{_run()}"}),
    ("the operation copied changed, so its copies copy the next", {"shop/aisle.py": f"class Aisle:\n{_run(steps=3)}"}),
    ("a near copy made an exact one", {"shop/till.py": f"class Till:\n{_run()}\n{_run('walk')}"}),
    ("an exact copy made a near one", {"shop/till.py": f"class Till:\n{_run(ending='        total = total - 1 - rate' + chr(10))}\n{_run('walk')}"}),
    ("a body that reads like another with its names changed", {"shop/zone.py": f"class Zone:\n{_run('add_up', total='counted', steps=8)}"}),
    ("a value no longer handed on by the last but one", {"shop/b_second.py": _hands("Second", "go_on", "Third().finish(1)")}),
    ("a value handed on again, under another name", {"shop/b_second.py": _hands("Second", "go_on", "Third().finish(rate)"), "shop/c_third.py": _hands("Third", "finish", "rate").replace("rate", "cents")}),
    ("an operation nobody copied any more", {"shop/cart.py": "class Cart:\n    def empty(self) -> None:\n        return None\n"}),
]


def _found(fixture) -> dict[str, dict]:
    """The facts those parts wrote on each operation, by its id; a fact written empty is none."""
    operations = fixture.practice.reading.in_graph.nodes("Operation")
    return {node.node_id: {fact: node.data[fact] for fact in _FACTS if node.data.get(fact)} for node in operations}


with description("the operations compared with each other, kept from one refresh to the next"):
    with before.all:
        self.files = dict(_FILES)
        fixture = practice_from_files(self.files)
        self.first = _found(fixture)
        self.kept, self.fresh = {}, {}
        for change, written in _CHANGES:
            for file, text in written.items():
                (fixture.root / file).write_text(text, encoding="utf-8")
            fixture.practice.reading.graph.refresh([str(fixture.root / file) for file in written])
            self.files.update(written)
            self.kept[change] = _found(fixture)
            self.fresh[change] = _found(practice_from_files(self.files))

    with it("should find copies, near copies, bodies of one shape and a value handed down to begin with"):
        expect({fact for found in self.first.values() for fact in found}).to(contain(*_FACTS))

    with it("should be as a fresh read of the same files finds them after each change"):
        expect([change for change in self.fresh if self.kept[change] != self.fresh[change]]).to(equal([]))

    with it("should find something else after each change but the bodies read again as they were"):
        found = [self.first, *self.fresh.values()]
        expect([now == held for held, now in zip(found, found[1:])]).to(equal([change == _READ_AGAIN_AS_THEY_WERE for change in self.fresh]))


def _operations_of_till_alive_after_moving_them_down() -> list[str]:
    """Read the shop's files, refresh till.py with a line above its classes, and answer the names of till.py's
    operations as first read that are still alive once the refresh is done and the garbage collected."""
    fixture = practice_from_files(_FILES)
    in_graph = fixture.practice.reading.in_graph
    first = [weakref.ref(node) for node in in_graph.nodes("Operation") if node.source.file == "shop/till.py"]
    (fixture.root / "shop/till.py").write_text(_TILL_MOVED_DOWN, encoding="utf-8")
    fixture.practice.reading.graph.refresh([str(fixture.root / "shop/till.py")])
    gc.collect()
    return sorted(node.name for node in (ref() for ref in first) if node is not None)


# Card 8ec20655334b: a part carried, not run, kept the operations a refresh replaced, and its touched nodes, until it next
# ran; a refresh of 360 files kept 11,000 to 13,000 nodes alive in a kept worker.
with description("the operations a refresh read again with the bodies they had"):
    with it("should be let go of by the parts that compare them once the refresh is done"):
        expect(_operations_of_till_alive_after_moving_them_down()).to(equal([]))


class _Operation:
    def __init__(self, name: str) -> None:
        self.name = name


with description("the operations under keys"):
    with before.each:
        self.groups = Groups()
        self.cart, self.till = _Operation("Cart.run"), _Operation("Till.run")
        self.groups.put(self.cart, ["add", "rate"])
        self.groups.put(self.till, ["rate"])

    with it("should be under each key they were put with"):
        expect([node.name for node in self.groups.under("rate").values()]).to(equal(["Cart.run", "Till.run"]))

    with it("should be under none of them once taken out, the others left"):
        self.groups.take_out(self.cart)
        expect([[node.name for node in self.groups.under(key).values()] for key in ("add", "rate")]).to(equal([[], ["Till.run"]]))

    with it("should answer the keys one was under as it is taken out"):
        expect(self.groups.take_out(self.cart)).to(equal(("add", "rate")))


with description("the operations one part read, kept for its next record"):
    with before.each:
        self.fixture = practice_from_files(_FILES)
        self.in_graph = self.fixture.practice.reading.in_graph
        self.kept = KeptOperations("a part")
        self.kept.taken(self.in_graph, whole=False)

    with context("once the record wrote what it found"):
        with before.each:
            self.kept.settled()

        with it("should give the next record none when no operation changed"):
            expect(self.kept.taken(self.in_graph, whole=False).now).to(equal([]))

        with it("should give it the operations of the file read again, and none whose facts stayed as they were"):
            (self.fixture.root / "shop/cart.py").write_text(f"class Cart:\n{_run(steps=7)}", encoding="utf-8")
            self.fixture.practice.reading.graph.refresh([str(self.fixture.root / "shop/cart.py")])
            taken = self.kept.taken(self.in_graph, whole=False)
            files = {node.source.file for node in taken.now}
            expect(["shop/cart.py" in files, "shop/yard.py" in files]).to(equal([True, False]))

        with it("should give it every operation when it asks for them all"):
            expect(self.kept.taken(self.in_graph, whole=True).is_whole).to(be_true)

    with context("with a record that failed before it wrote what it found"):
        with it("should give the next record every operation"):
            expect(self.kept.taken(self.in_graph, whole=False).is_whole).to(be_true)
