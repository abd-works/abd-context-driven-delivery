"""A graph no session holds keeps its saved copy in the folder's .context, and a graph opened on the folder again holds
what that copy keeps (``Graph.load_json``), the one way a graph is read."""

import json
import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.graph import Graph
from harness.graph.spec_support import saved_by_names
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_CLASS = "export class Cart {\n  total() { return 1; }\n}\n"


def _names(graph: Graph) -> list[str]:
    practice = graph.practices.named("clean_engineering")
    return [node.name for node in practice.reading.in_graph.nodes()]


with description("a graph no session holds"):
    with context("that has read a folder and saved it"):
        with before.all:
            self.root = Path(SPEC_FOLDERS.made())
            (self.root / "src").mkdir()
            (self.root / "src" / "cart.ts").write_text(_CLASS, encoding="utf-8")
            saved_by_names(self.root)
            self.saved = self.root / ".context" / "graph.json"

        with after.all:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should save serialized json in the folder's .context"):
            names = [node["name"] for node in json.loads(self.saved.read_text(encoding="utf-8"))["practices"]["clean_engineering"]["nodes"]]
            expect(names).to(contain("Cart"))

        with context("that is opened on the folder again"):
            with before.all:
                self.reopened = Graph()
                self.reopened.load_json(self.root)

            with it("should hold the class the save keeps"):
                expect(_names(self.reopened)).to(contain("Cart"))

            with it("should hold the save's manifest of what it read"):
                expect(self.reopened.manifest is not None).to(equal(True))
