"""A JSON document written to a file a part at a time (*JsonParts*), as a worker writes the graph it built, its changes
and the order the server sends it: the file holds what json.dumps wrote, and no write holds the whole text (card
06ab4d2fc3ae: the kept worker ran out of memory making a 204 MB graph's text as one string)."""

import json
import shutil
import time
from pathlib import Path

from expects import be_above, be_below, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph import json_parts
from harness.graph.json_parts import JsonParts, JsonPartsRead
from harness.graph.saved_graph import GraphChanges, SavedGraph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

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


# A document large enough that reading it takes milliseconds, and one read through decode errors takes most of a second.
_NODES_TIMED = 3_000
# How many times the read of the compact text a read of the spaced one may take: its text is longer and each item steps
# over white space, while a read that goes through a decode error for each item takes a hundred times as long.
_TIMES_AS_LONG = 4
# How many times each read is timed, its fastest taken, so a pause of the machine does not decide the example.
_TIMINGS = 3


def _seconds_reading(text: str) -> float:
    """The fastest of a few reads of text's whole document, read in one piece as a saved graph is read."""
    timings = []
    for _timing in range(_TIMINGS):
        started = time.perf_counter()
        JsonPartsRead.of_text(text, 4).document()
        timings.append(time.perf_counter() - started)
    return min(timings)


class _CountedDecoder(json.JSONDecoder):
    """A decoder that keeps how much text each decode read."""

    def __init__(self) -> None:
        super().__init__()
        self.lengths: list[int] = []

    def raw_decode(self, s, idx=0):
        value, end = super().raw_decode(s, idx)
        self.lengths.append(end - idx)
        return value, end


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
        self.folder = Path(SPEC_FOLDERS.made(prefix="json-parts-spec-"))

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

        # #217: the cdd server's own save of a 223 MB graph was one json.dumps, which held every call for seconds.
        with it("should go through the given way after each part, so a run in the background can give way"):
            turns = []
            JsonParts(self.document, 4, lambda items: (turns.append(item) or item for item in items)).written_to(_Writes())
            expect(len(turns)).to(be_above(400))

    with context("swapped in over a file another holder reads"):
        with before.each:
            self.document = _graph_document(200)
            self.file = self.folder / "graph.json"
            self.file.write_text('{"version":0}', encoding="utf-8")
            JsonParts(self.document, 4).swapped_in_at(self.file)

        with it("should hold exactly the text json.dumps writes"):
            expect(self.file.read_bytes()).to(equal(json.dumps(self.document, separators=_SEPARATORS).encode("utf-8")))

        with it("should leave no staged file beside it"):
            expect(sorted(path.name for path in self.folder.iterdir())).to(equal(["graph.json"]))

    with context("a saved graph and the changes a refresh made, as a worker writes them"):
        with before.each:
            self.saved = SavedGraph(["lern"], {})
            self.changes = GraphChanges({})

        with it("should write the saved graph's text"):
            expect(self.saved.written_at(self.folder / "graph.json").read_text(encoding="utf-8")).to(equal(self.saved.text))

        with it("should write the changes' text"):
            expect(self.changes.written_at(self.folder / "changes.json").read_text(encoding="utf-8")).to(equal(self.changes.text))


with description("a JSON document read a part at a time"):
    with before.each:
        self.document = _graph_document(200)
        self.text = json.dumps(self.document, separators=_SEPARATORS)
        self.expected = json.loads(self.text)

    with context("read from its text in small pieces"):
        with it("should hold what json.loads reads"):
            expect(JsonPartsRead.of_text(self.text, 4, piece=7).document()).to(equal(self.expected))

        with it("should read a number cut at the end of a piece whole"):
            expect(JsonPartsRead.of_text('{"a":12345,"b":[1.5e3,true,null]}', 1, piece=3).document()).to(equal({"a": 12345, "b": [1.5e3, True, None]}))

        with it("should read the text json.dumps writes with spaces"):
            spaced = json.dumps(self.document, indent=2)
            expect(JsonPartsRead.of_text(spaced, 4, piece=5).document()).to(equal(self.expected))

        with it("should read empty objects and arrays"):
            expect(JsonPartsRead.of_text('{"a":{},"b":[],"c":[{}]}', 3, piece=2).document()).to(equal({"a": {}, "b": [], "c": [{}]}))

    # Card 2f5349326f11: each item of an array went through four calls, a third of opening a saved graph; the items the
    # compact separators write are read in one loop now.
    with context("read from its text in one piece, as a saved graph is read"):
        with it("should hold what json.loads reads"):
            expect(JsonPartsRead.of_text(self.text, 4).document()).to(equal(self.expected))

        with it("should read an array whose items have white space around them"):
            expect(JsonPartsRead.of_text('[1 , {"b":2},"c" ,[3] ]', 1).document()).to(equal([1, {"b": 2}, "c", [3]]))

    # Card b88d468e3b24: each item of an array written with spaces was read through a decode error, whose line and column
    # count all the text before it, so the read took time by the square of its length: 8,000 nodes took 2 to 3 s, where
    # the same document written without spaces took 7 ms.
    with context("written with spaces, read from its text in one piece"):
        with before.all:
            self.large = _graph_document(_NODES_TIMED)
            self.compact_seconds = _seconds_reading(json.dumps(self.large, separators=_SEPARATORS))

        with it("should be read about as fast as one written without, with json.dumps' own separators"):
            expect(_seconds_reading(json.dumps(self.large))).to(be_below(_TIMES_AS_LONG * self.compact_seconds))

        with it("should be read about as fast as one written without, indented"):
            expect(_seconds_reading(json.dumps(self.large, indent=2))).to(be_below(_TIMES_AS_LONG * self.compact_seconds))

    with context("read from its UTF-8 bytes in small pieces"):
        with it("should hold what json.loads reads, a character cut between two pieces read whole"):
            data = "\ufeff".encode("utf-8") + json.dumps(self.document, separators=_SEPARATORS, ensure_ascii=False).encode("utf-8")
            expect(JsonPartsRead.of_bytes(data, 4, piece=5).document()).to(equal(self.expected))

    # Card b9425cd866d9: a saved graph read whole held every record of the file at once, 1 GB at the peak of a server's
    # and a worker's start, before the graph was made from them.
    with context("read from its file in small pieces"):
        with before.each:
            self.folder = Path(SPEC_FOLDERS.made())
            self.file = self.folder / "graph.json"
            self.file.write_bytes("\ufeff".encode("utf-8") + json.dumps(self.document, separators=_SEPARATORS, ensure_ascii=False).encode("utf-8"))

        with after.each:
            shutil.rmtree(self.folder, ignore_errors=True)

        with it("should hold what json.loads reads, a character cut between two pieces read whole"):
            expect(JsonPartsRead.of_file(self.file, 4, piece=5).document()).to(equal(self.expected))

        with it("should let go of the file once read, so it can be written again"):
            JsonPartsRead.of_file(self.file, 4, piece=5).document()
            self.file.unlink()
            expect(self.file.exists()).to(equal(False))

    with context("with its arrays of records handed on as each is read"):
        with before.each:
            self.handed: list = []
            self.holders: list = []

            def nodes_handed(path: tuple, within: list) -> object:
                if path[-1:] != ("nodes",):
                    return None
                self.holders.append(dict(within[-1]))
                return self.handed.append

            self.read = JsonPartsRead.of_text(self.text, 4, piece=7, sinks=nodes_handed).document()

        with it("should hand on each record in the order the array holds them"):
            expect(self.handed).to(equal(self.expected["practices"]["stories"]["nodes"]))

        with it("should keep none of them in the document it answers"):
            expect(self.read["practices"]["stories"]["nodes"]).to(equal([]))

        with it("should keep the rest of the document"):
            expect(self.read["practices"]["stories"]["edges"]).to(equal(self.expected["practices"]["stories"]["edges"]))

        with it("should show what the object holding the array held before it"):
            expect(self.holders).to(equal([{"source_root": "C:/repo", "root_facts": self.expected["practices"]["stories"]["root_facts"]}]))

    with context("its parts decoded"):
        with before.each:
            self.decoder = _CountedDecoder()
            self.kept = json_parts._DECODER
            json_parts._DECODER = self.decoder

        with after.each:
            json_parts._DECODER = self.kept

        with it("should never decode more than one node's text at once"):
            JsonPartsRead.of_text(self.text, 4).document()
            longest_node = max(len(json.dumps(node, separators=_SEPARATORS)) for node in self.document["practices"]["stories"]["nodes"])
            expect(max(self.decoder.lengths)).to(equal(longest_node))

        with it("should go through the given way after each part, so a run in the background can give way"):
            turns = []
            JsonPartsRead.of_text(self.text, 4, lambda items: (turns.append(item) or item for item in items)).document()
            expect(len(turns)).to(be_above(400))

    with context("that cannot be read"):
        with it("should refuse a part that is not JSON"):
            expect(lambda: JsonPartsRead.of_text('{"a":[1,nope]}', 4, piece=3).document()).to(raise_error(ValueError))

        with it("should refuse a document cut short"):
            expect(lambda: JsonPartsRead.of_text(self.text[:-40], 4, piece=64).document()).to(raise_error(ValueError))

        with it("should refuse text after the document"):
            expect(lambda: JsonPartsRead.of_text('{"a":1} {"b":2}', 4).document()).to(raise_error(ValueError))

        with it("should refuse empty text"):
            expect(lambda: JsonPartsRead.of_text("  ", 4).document()).to(raise_error(ValueError))
