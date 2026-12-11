"""A JSON document written to a file a part at a time (*JsonParts*), as a worker writes the graph it built, its changes
and the order the server sends it: the file holds what json.dumps wrote, and no write holds the whole text (card
06ab4d2fc3ae: the kept worker ran out of memory making a 204 MB graph's text as one string)."""

import json
import shutil
import tempfile
from pathlib import Path

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

from harness.graph.json_parts import JsonParts
from harness.graph.saved_graph import GraphChanges, SavedGraph

_SEPARATORS = (",", ":")


def _graph_document(nodes: int) -> dict:
    """A document shaped as a graph file: its practices, each holding its nodes, edges and violations."""
    return {
        "version": 3,
        "overlays": ["lern"],
        "practices": {
            "stories": {
                "source_root": "C:/repo",
                "root_facts": {"name": "Stories", 7: "a key that is no string"},
                "nodes": [{"id": f"stories:Story:map.md:Story {index}", "name": f"Story {index} — café «quoted» \"line\"\n", "facts": {"order": index, "kept": None, "on": True}} for index in range(nodes)],
                "edges": [["decomposedInto", f"stories:Story:map.md:Story {index}", "stories:Scenario:x"] for index in range(nodes)],
                "violations": [],
            },
        },
    }


class _Writes:
    """A text stream that keeps how long each write was."""

    def __init__(self) -> None:
        self.lengths: list[int] = []
        self.text: list[str] = []

    def write(self, text: str) -> int:
        self.lengths.append(len(text))
        self.text.append(text)
        return len(text)


with description("a JSON document written a part at a time"):
    with before.each:
        self.folder = Path(tempfile.mkdtemp(prefix="cdd-json-parts-spec-"))

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("shaped as a graph file, written four levels down"):
        with before.each:
            self.document = _graph_document(200)
            self.file = JsonParts(self.document, 4).written_at(self.folder / "answers" / "graph.json")

        with it("should hold exactly the text json.dumps writes"):
            expect(self.file.read_bytes()).to(equal(json.dumps(self.document, separators=_SEPARATORS).encode("utf-8")))

    with context("written to a stream"):
        with before.each:
            self.document = _graph_document(200)
            self.writes = _Writes()
            JsonParts(self.document, 4).written_to(self.writes)
            self.whole = len(json.dumps(self.document, separators=_SEPARATORS))

        with it("should never write more than one node's text at once"):
            longest_node = max(len(json.dumps(node, separators=_SEPARATORS)) for node in self.document["practices"]["stories"]["nodes"])
            expect(max(self.writes.lengths)).to(equal(longest_node))

        with it("should write far less than the whole text at once"):
            expect(max(self.writes.lengths) * 50).to(be_below(self.whole))

    with context("a saved graph and the changes a refresh made, as a worker writes them"):
        with before.each:
            self.saved = SavedGraph(["lern"], {})
            self.changes = GraphChanges({})

        with it("should write the saved graph's text"):
            expect(self.saved.written_at(self.folder / "graph.json").read_text(encoding="utf-8")).to(equal(self.saved.text))

        with it("should write the changes' text"):
            expect(self.changes.written_at(self.folder / "changes.json").read_text(encoding="utf-8")).to(equal(self.changes.text))
