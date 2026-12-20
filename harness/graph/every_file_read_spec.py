"""The read of every file a check at hardening, or Rules turned on, begins on a graph opened by names (*EveryFileRead*),
held after its first file while another call comes: it runs on the process's one background worker and takes the
graph's reads for one file at a time, holding none between two files, so a call made while it runs waits on no file of
it. The whole read took this repository about four minutes (card 2f1875cbc1c0). every_file_read_heavy_spec makes the
same calls during a read of a copy of this repository."""

import threading
from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.graph.graph import Graph
from harness.graph.graph_reads import GraphReads
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.process.background_worker import BACKGROUND_WORKER, WORKER_THREAD
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_READ_THREAD = WORKER_THREAD
_FILES = {"shop/cart.py": "class Cart:\n    def add(self, title: str) -> str:\n        return title\n"}
_FILES.update({f"shop/shelf{at}.py": f"class Shelf{at}:\n    def put(self, book: str) -> str:\n        return book\n" for at in range(8)})
# The longest a thread of an example waits for another to get where the example needs it; never reached when it works.
_WAITED_AT_MOST_SECONDS = 2.0


class HeldRead:
    """A shop of code files, its graph opened by names, and the read of every file begun on it, held after its first
    file until ``go``: what each other call meets while the read runs."""

    def __init__(self, after_first_step: Callable[["HeldRead", list[Path]], None] = lambda _read, _files: None) -> None:
        self._folder = SPEC_FOLDERS.temporary(prefix="every-file-read-")
        self.root = Path(self._folder.name).resolve()
        for file, text in _FILES.items():
            self.written(file, text)
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key == "clean_engineering"])
        self.graph.kept_in = self.root / ".sessions/main"
        self.graph.kept_in.mkdir(parents=True)
        self.graph.reads.open_names(self.root)
        self._after_first_step = after_first_step
        # How many steps the read had read, at each moment an example notes.
        self.steps = 0
        self.noted: dict[str, int] = {}
        self._first_step_read, self._go = threading.Event(), threading.Event()
        opened = GraphReads.open_files
        self._patches = [patch.object(GraphReads, "open_files", lambda reads, files, **kwargs: self._step_read(opened, reads, files, **kwargs))]
        for each in self._patches:
            each.start()
        self.read = self.graph.reads.every_file_read
        self.read.start()
        self._first_step_read.wait(_WAITED_AT_MOST_SECONDS)

    def written(self, file: str, text: str) -> None:
        (self.root / file).parent.mkdir(parents=True, exist_ok=True)
        (self.root / file).write_text(text, encoding="utf-8")

    def _step_read(self, opened: Callable[..., None], reads: GraphReads, files: list[Path], **kwargs: bool) -> None:
        opened(reads, files, **kwargs)
        if threading.current_thread().name != _READ_THREAD:
            return
        self.steps += 1
        if self.steps == 1:
            self.reads_held_between_files = self.graph.reads.changing.is_held_here
            self._after_first_step(self, files)
            self._first_step_read.set()
            self._go.wait(_WAITED_AT_MOST_SECONDS)

    def note(self, what: str) -> None:
        """Note how many steps the read had read when what happened."""
        self.noted[what] = self.steps

    def beside(self, call: Callable[[], object]) -> threading.Thread:
        """Make call on a thread of its own while the read holds its first file, and note whether it ended before the
        read went on."""
        thread = threading.Thread(target=call, name="call beside the read")
        thread.start()
        thread.join(_WAITED_AT_MOST_SECONDS)
        self.ended_while_held = not thread.is_alive()
        return thread

    def go(self) -> None:
        """Let the read go on from its first step."""
        self._go.set()

    def ended(self, *beside: threading.Thread) -> None:
        """Let the read go on, and wait until it and every call beside it ended."""
        self.go()
        for thread in beside:
            thread.join(_WAITED_AT_MOST_SECONDS)
        self.read.wait(_WAITED_AT_MOST_SECONDS)

    def removed(self) -> None:
        self.go()
        self.read.wait(_WAITED_AT_MOST_SECONDS)
        for each in self._patches:
            each.stop()
        self.graph.reads.let_go()
        self._folder.cleanup()


def edited(held: HeldRead) -> None:
    """Make an edit's change of the graph as every node edit makes it (``persisted``, ``NodeBatch``), in the block that
    keeps every other call from reading the graph meanwhile, noting how far the read was then."""
    reads = held.graph.reads
    with reads.unchanging(["clean_engineering"]):
        held.note("edit")


def checked_after_edit(held: HeldRead) -> None:
    """Check the cart's file after an edit, as session.check_changed_artifact does: a refresh that joins the others
    waiting, noting how far the read was when it took the graph's reads."""
    carried_out = GraphReads._carry_out_joined
    with patch.object(GraphReads, "_carry_out_joined", lambda reads, joined: (held.note("check"), carried_out(reads, joined))):
        held.graph.reads.refreshed(["shop/cart.py"], held.root / "edited.json", joins=True)


def started_again(held: HeldRead, _files: list[Path]) -> None:
    """Start the read again after its first file, noting the reads then waiting for the worker."""
    held.read.start()
    held.waiting = BACKGROUND_WORKER.waiting


def changed_by_hand(held: HeldRead, files: list[Path]) -> None:
    """Change by hand the file the read's first step read."""
    held.changed = Path(files[0]).resolve().relative_to(held.root).as_posix()
    held.written(held.changed, _FILES[held.changed] + "\n\nCHANGED_BY_HAND = 1\n")


with description("the read of every file in the background"):
    with context("with an edit made while it runs"):
        with before.all:
            self.held = HeldRead()
            self.held.ended(self.held.beside(lambda: edited(self.held)))

        with after.all:
            self.held.removed()

        with it("should run on the process's one background worker"):
            expect(self.held.steps).to(equal(len(_FILES)))

        with it("should hold none of the graph's reads between two files"):
            expect(self.held.reads_held_between_files).to(equal(False))

        with it("should let the edit answer while it holds its first file, waiting on none of it"):
            expect((self.held.ended_while_held, self.held.noted.get("edit"))).to(equal((True, 1)))

    with context("with the check after an edit made while it runs"):
        with before.all:
            self.held = HeldRead()
            self.held.ended(self.held.beside(lambda: checked_after_edit(self.held)))

        with after.all:
            self.held.removed()

        with it("should let the check answer while it holds its first file, waiting on none of it"):
            expect((self.held.ended_while_held, self.held.noted.get("check"))).to(equal((True, 1)))

    with context("that is started again while it runs"):
        with before.all:
            self.held = HeldRead(started_again)
            self.held.ended()

        with after.all:
            self.held.removed()

        with it("should give the worker no second read"):
            expect(self.held.waiting).to(equal(0))

        with it("should read each file once"):
            expect(self.held.steps).to(equal(len(_FILES)))

    with context("with a file it read changed while it runs"):
        with before.all:
            self.held = HeldRead(changed_by_hand)
            self.held.ended()
            whole_check, practice = self.held.graph.reads.whole_check, self.held.graph.practices.held["clean_engineering"]
            self.changed_since = whole_check.files_changed_since(practice)

        with after.all:
            self.held.removed()

        with it("should find the file changed since once it ends"):
            expect(self.changed_since).to(contain(self.held.changed))

    with context("that is let go of while it runs"):
        with before.all:
            self.held = HeldRead()
            self.held.ended(self.held.beside(self.held.graph.reads.let_go))

        with after.all:
            self.held.removed()

        with it("should stop before its next file"):
            expect((self.held.steps, self.held.read.is_running)).to(equal((1, False)))

        with it("should say nothing failed"):
            expect(self.held.read.said).to(equal(""))

    # A new file of three lines took 14 s to read on the cdd server's graph, building every practice that links to it in
    # the one hold of the graph's reads, and a call waited 135 s behind one file many others import (card bdf717056bba).
    with context("reading each file"):
        with before.all:
            self.links_after: list[bool] = []
            refreshed_once = GraphReads._refreshed_once

            def noted(reads, paths, task, *args, **kwargs):
                if threading.current_thread().name == _READ_THREAD:
                    self.links_after.append(task.links_after)
                return refreshed_once(reads, paths, task, *args, **kwargs)

            with patch.object(GraphReads, "_refreshed_once", noted):
                self.held = HeldRead()
                self.held.ended()

        with after.all:
            self.held.removed()

        with it("should read it as an edit's read does, the links of the practices reading after it made once the read lets the reads go"):
            expect(set(self.links_after)).to(equal({True}))
