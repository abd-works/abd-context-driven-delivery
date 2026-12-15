"""The model documents a refresh keeps as they were read (``ModelDocuments.described_now``, card 2f5349326f11): one
no refresh wrote is read again only when it describes a class the refresh found in code or dropped."""

import shutil
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.measures.read_facts import DESCRIBED_FACT
from cdd_guidance.practices.clean_engineering.reading.graph_reading import ModelDocuments
from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MODEL = """# Shop model

## shop

### Cart <<Entity>>

------
----
+ total(): number

### Basket <<Entity>>

------
----
+ count(): number
"""
_CART = "export class Cart {\n  total() { return 1; }\n}\n"
_TILL = "export class Till {\n  ring() { return 2; }\n}\n"


with description("a model document describing a class in code and one no code declares, its folder's code read again"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="documents-"))
        (self.root / "src" / ".context").mkdir(parents=True)
        (self.root / "src" / ".context" / "shop-model.md").write_text(_MODEL, encoding="utf-8")
        (self.root / "src" / "cart.ts").write_text(_CART, encoding="utf-8")
        self.till = self.root / "src" / "till.ts"
        self.till.write_text(_TILL, encoding="utf-8")
        self.graph = Graph()
        self.graph.kept_in = self.root / "kept"
        self.graph.load_files(str(self.root), ["clean_engineering"], ["src"])

        def classes() -> list[tuple]:
            nodes = self.graph.practices.opened["clean_engineering"].reading.in_graph.nodes("OoadClass")
            return sorted((node.name, node.source.file, bool(node.get_fact(DESCRIBED_FACT, False))) for node in nodes)

        def read_again(text: str) -> int:
            self.till.write_text(text, encoding="utf-8")
            with patch.object(ModelDocuments, "model_described_by", autospec=True, side_effect=ModelDocuments.model_described_by) as read:
                self.graph.refresh([str(self.till)])
            return read.call_count

        self.classes, self.read_again = classes, read_again
        self.loaded = classes()

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with a comment added to a class it does not describe"):
        with it("should not be read again"):
            expect(self.read_again("// the till\n" + _TILL)).to(equal(0))

        with it("should leave each class it describes as it was"):
            self.read_again("// the till\n" + _TILL)
            expect(self.classes()).to(equal(self.loaded))

    with context("with the class no code declared now written there"):
        with before.each:
            self.times = self.read_again(_TILL + "export class Basket {\n  count() { return 3; }\n}\n")

        with it("should be read again"):
            expect(self.times).to(equal(1))

        with it("should describe the class where a fresh graph does"):
            fresh = Graph()
            fresh.kept_in = self.root / "fresh"
            fresh.load_files(str(self.root), ["clean_engineering"], ["src"])
            kept, self.graph = self.classes(), fresh
            expect(kept).to(equal(self.classes()))

    with context("with that class written, then taken out again"):
        with it("should describe the class as it did before any code declared it"):
            self.read_again(_TILL + "export class Basket {\n  count() { return 3; }\n}\n")
            self.read_again(_TILL)
            expect(self.classes()).to(equal(self.loaded))
