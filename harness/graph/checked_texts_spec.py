"""The text of the checked files a validate reads, written from what each node was written as last (*CheckedTexts*, card
2f5349326f11), compared with the text of the graph saved with only those files."""

import json
import shutil
from pathlib import Path

from expects import be_true, contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.checked_texts import CheckedTexts
from harness.graph.graph import Graph
from harness.graph.rules_not_run import RULES_NOT_RUN_FACT, RulesNotRun
from harness.graph.saved_graph import SavedGraph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CART = "export class Cart {\n  total() { try { return 1; } catch (e) { } }\n}\n"
_GROWN = _CART.replace("}\n}", "}\n  count() { return 2; }\n}")


with description("the text of one checked file"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="checked-"))
        (self.root / "src").mkdir()
        self.cart, self.till = self.root / "src" / "cart.ts", self.root / "src" / "till.ts"
        self.cart.write_text(_CART, encoding="utf-8")
        self.till.write_text("import { Cart } from './cart';\nexport class Till {\n  ring(cart: Cart) { return cart.total(); }\n}\n", encoding="utf-8")
        self.graph = Graph()
        self.graph.kept_in = self.root / "kept"
        self.graph.load_files(str(self.root), ["clean_engineering", "ddd"], ["src"])
        self.texts = CheckedTexts()

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be the text of the graph saved with only that file"):
        expect(self.texts.text_of(self.graph, ["src/cart.ts"])).to(equal(SavedGraph.from_graph(self.graph, ["src/cart.ts"]).text))

    with context("asked for again once the file grew a member"):
        with before.each:
            self.texts.text_of(self.graph, ["src/cart.ts"])
            self.cart.write_text(_GROWN, encoding="utf-8")
            self.graph.refresh([str(self.cart)])
            self.text = self.texts.text_of(self.graph, ["src/cart.ts"])

        with it("should hold the member"):
            expect(self.text).to(contain('"name":"count"'))

        with it("should still be the text of the graph saved with only that file"):
            expect(self.text).to(equal(SavedGraph.from_graph(self.graph, ["src/cart.ts"]).text))

    with it("should hold another file's nodes when another file is asked for"):
        self.texts.text_of(self.graph, ["src/cart.ts"])
        expect(self.texts.text_of(self.graph, ["src/till.ts"])).to(equal(SavedGraph.from_graph(self.graph, ["src/till.ts"]).text))

    # Card 04578801d0f3: after a restart the rules not yet run name every node on the practice's root, 15 MB of this
    # repository's graph, which each check after an edit wrote and read back though no reader of the file reads them.
    with context("with the rules of every node not yet run, kept on each practice's root"):
        with before.each:
            for practice in self.graph.practices.opened.values():
                in_graph = practice.reading.in_graph
                RulesNotRun(in_graph.root).add(set(), {node.node_id for node in in_graph.nodes()})
            self.saved = json.loads(self.texts.text_of(self.graph, ["src/cart.ts"], edited_only=True))

        with it("should keep no facts of the practices' roots"):
            expect([practice["root_facts"] for practice in self.saved["practices"].values()]).to(equal([{} for _ in self.saved["practices"]]))

        with it("should still hold the nodes read from the file"):
            expect([node["name"] for node in self.saved["practices"]["clean_engineering"]["nodes"]]).to(contain("Cart"))

        with it("should keep the rules not yet run in the graph saved whole, which a graph is opened from again"):
            expect(all(RULES_NOT_RUN_FACT in practice.root_facts for practice in SavedGraph.from_graph(self.graph).practices.values())).to(be_true)
