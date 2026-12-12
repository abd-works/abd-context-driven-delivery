"""Each practice a refresh reads again only because a practice it reads after was read again reads there no more than it
declares (``PracticeReading.reads_of_earlier``), so a refresh that changed none of that may leave it as it is."""
import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, describe, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.earlier_reads import EarlierReads
from harness.graph.earlier_reads_recorder import EarlierReadsRecorder
from harness.graph.graph import Graph
from harness.graph.graph_build import PracticesReadAgain

# A working copy every practice reads: code, a story test with its examples, and a server spec.
_SAMPLE = Path(__file__).resolve().parent / "_examples" / "input"
_EVERY_PRACTICE = ("stories", "ddd", "ux", "clean_engineering", "bdd")
_CUSTOMER = "src/customer/customer.ts"
_TERMINATED = "  terminated(): boolean {\n    return this.billing?.state === 'terminated';\n  }\n"
# Ordinary edits of a code file each practice reads through Clean Engineering: each reads Clean Engineering again, and
# every practice after it only because it was.
_EDITS = {
    "a statement added to a body": (_TERMINATED, "  terminated(): boolean {\n    const state = this.billing?.state;\n    return state === 'terminated';\n  }\n"),
    "a comment above a declaration": ("export const CustomerOperation", "// The operations a customer's screens call.\nexport const CustomerOperation"),
    "a return type changed": ("  terminated(): boolean {", "  terminated(): boolean | undefined {"),
}


class _ReadsRecorded:
    """While open, reads again every practice a refresh would weigh leaving as it is, and records what each reads of
    the practices it reads after that were read again, as what each leaves out of its declaration, by the practice's
    key and the earlier practice's key."""

    def __init__(self, graph: Graph) -> None:
        self.left_out: dict[str, dict[str, set[str]]] = {}
        self._graph = graph
        self._weighed: dict[str, list] = {}

    def __enter__(self) -> "_ReadsRecorded":
        recorded = self
        self._left_as_it_was = PracticesReadAgain._left_as_it_was

        def weighed(_read_again, practice, _reach, read, _overlay_facts) -> bool:
            loaded = (practice.reading.graph.practices.loaded(kind) for kind in practice.reading.reads_after)
            recorded._weighed[practice.key] = [found for found in loaded if found in read]
            return False

        PracticesReadAgain._left_as_it_was = weighed
        for practice in self._graph.practices.opened.values():
            practice.reading.read = self._recording(practice, practice.reading.read)
        return self

    def __exit__(self, *_exception: object) -> None:
        PracticesReadAgain._left_as_it_was = self._left_as_it_was
        for practice in self._graph.practices.opened.values():
            del practice.reading.read

    def _recording(self, practice, read):
        def recorded() -> None:
            earlier = self._weighed.pop(practice.key, None)
            if not earlier:
                read()
                return
            with EarlierReadsRecorder(earlier) as recorder:
                read()
            declared = practice.reading.reads_of_earlier
            for found in earlier:
                left_out = recorder.reads[found.key].beyond(declared.get(type(found), EarlierReads.every()))
                self.left_out.setdefault(practice.key, {}).setdefault(found.key, set()).update(left_out)

        return recorded


def _left_out(recorded: _ReadsRecorded, practice: str, earlier: str) -> list[str]:
    return sorted(recorded.left_out.get(practice, {}).get(earlier, set()))


with describe("a practice a refresh reads again only because a practice it reads after was read again"):
    with before.all:
        self.root = Path(tempfile.mkdtemp()) / "input"
        shutil.copytree(_SAMPLE, self.root)
        graph = Graph()
        graph.load_working_copy(str(self.root), {key: "." for key in _EVERY_PRACTICE}, force=True)
        customer = self.root / _CUSTOMER
        original = customer.read_text(encoding="utf-8")
        with _ReadsRecorded(graph) as self.recorded:
            for held, edited in _EDITS.values():
                assert held in original, held
                customer.write_text(original.replace(held, edited, 1), encoding="utf-8")
                graph.reads.refresh([str(customer)], apart=False)
                customer.write_text(original, encoding="utf-8")
                graph.reads.refresh([str(customer)], apart=False)

    with after.all:
        shutil.rmtree(self.root.parent, ignore_errors=True)

    with it("reads of Clean Engineering no more than Stories declares there"):
        expect(_left_out(self.recorded, "stories", "clean_engineering")).to(equal([]))

    with it("reads of DDD no more than Stories declares there"):
        expect(_left_out(self.recorded, "stories", "ddd")).to(equal([]))

    with it("reads of Clean Engineering no more than DDD declares there"):
        expect(_left_out(self.recorded, "ddd", "clean_engineering")).to(equal([]))

    with it("reads of Clean Engineering no more than BDD declares there"):
        expect(_left_out(self.recorded, "bdd", "clean_engineering")).to(equal([]))

    with it("reads of Stories, Clean Engineering and DDD no more than UX declares there"):
        expect({key: _left_out(self.recorded, "ux", key) for key in ("stories", "clean_engineering", "ddd")}).to(equal({"stories": [], "clean_engineering": [], "ddd": []}))
