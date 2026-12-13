"""The text of the checked files a validate reads, written from what each node was written as last (*CheckedTexts*, card
2f5349326f11), compared with the text of the graph saved with only those files."""

import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.checked_texts import CheckedTexts
from harness.graph.graph import Graph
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
