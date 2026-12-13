"""A refresh's reach (*RuleReach*) takes a record of a node it keeps only when a reading sets one of its facts, so a node
whose facts change any other way, written straight into its data or changed in place, would keep the violations found
on it before. Each refresh here also records every node's facts before and after, as the reach once did, and holds the
reach to having noted every kept node whose facts changed (card 2f5349326f11)."""
import json
import shutil
from pathlib import Path

from expects import be_above, equal, expect
from mamba import after, before, describe, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.graph import Graph
from harness.graph.rule_reach import RuleReach
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

# A working copy every practice reads: code, a story test with its examples, and a server spec.
_SAMPLE = Path(__file__).resolve().parent / "_examples" / "input"
_EVERY_PRACTICE = ("stories", "ddd", "ux", "clean_engineering", "bdd")
_CUSTOMER = "src/customer/customer.ts"
_TERMINATED = "  terminated(): boolean {\n    return this.billing?.state === 'terminated';\n  }\n"
# Ordinary edits of a code file every practice reads through Clean Engineering, and a new method that calls another.
_EDITS = {
    "a statement added to a body": (_TERMINATED, "  terminated(): boolean {\n    const state = this.billing?.state;\n    return state === 'terminated';\n  }\n"),
    "a comment above a declaration": ("export const CustomerOperation", "// The operations a customer's screens call.\nexport const CustomerOperation"),
    "a return type changed": ("  terminated(): boolean {", "  terminated(): boolean | undefined {"),
    "a method added that calls another": (_TERMINATED, _TERMINATED + "\n  active(): boolean {\n    return !this.terminated();\n  }\n"),
}


class _EveryRecordKept:
    """While open, each refresh's reach also records the facts of every node it keeps, before the refresh and once it
    works out what moved, and keeps each kept node whose facts changed without the reach noting it, by the practice's
    key, the node and the fact."""

    def __init__(self) -> None:
        self.unnoted: list[tuple[str, str, str]] = []
        self.compared = 0

    def __enter__(self) -> "_EveryRecordKept":
        kept = self
        self._init, self._moved = RuleReach.__init__, RuleReach.__dict__["_moved"]
        moved = self._moved

        def init(reach: RuleReach, graph: Graph) -> None:
            kept._init(reach, graph)
            reach._every_record = {id(node): (node, reach._record(node)) for nodes in reach._held_before.values() for node in nodes}

        def worked_out(reach: RuleReach) -> dict:
            found = moved.func(reach)
            for node_id, (node, record) in reach._every_record.items():
                kept.compared += 1
                now = reach._record(node)
                if now != record and node_id not in found:
                    held, read = json.loads(record)[3], json.loads(now)[3]
                    kept.unnoted.extend((node.practice.key, node.node_id, fact) for fact in held.keys() | read.keys() if held.get(fact) != read.get(fact))
            return found

        RuleReach.__init__ = init
        replacement = type(moved)(worked_out)
        replacement.__set_name__(RuleReach, "_moved")
        RuleReach._moved = replacement
        return self

    def __exit__(self, *_exception: object) -> None:
        RuleReach.__init__ = self._init
        RuleReach._moved = self._moved


with describe("a refresh of a code file every practice reads, whose reach records only the nodes whose facts are set"):
    with before.all:
        self.root = Path(SPEC_FOLDERS.made()) / "input"
        copy_tree(_SAMPLE, self.root)
        graph = Graph()
        graph.load_working_copy(str(self.root), {key: "." for key in _EVERY_PRACTICE}, force=True)
        customer = self.root / _CUSTOMER
        original = customer.read_text(encoding="utf-8")
        with _EveryRecordKept() as self.kept:
            for held, edited in _EDITS.values():
                assert held in original, held
                customer.write_text(original.replace(held, edited, 1), encoding="utf-8")
                graph.reads.refresh([str(customer)], apart=False)
                customer.write_text(original, encoding="utf-8")
                graph.reads.refresh([str(customer)], apart=False)

    with after.all:
        shutil.rmtree(self.root.parent, ignore_errors=True)

    with it("should compare the nodes it keeps in every refresh"):
        expect(self.kept.compared).to(be_above(len(_EDITS) * 100))

    with it("should count as moved every node it keeps whose facts changed"):
        expect(self.kept.unnoted).to(equal([]))
