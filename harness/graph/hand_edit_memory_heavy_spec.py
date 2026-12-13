"""The memory a hand edit's refresh keeps and the most it takes while it runs, beside the time it takes, on a real-size
project: a copy of this repository's files at HEAD, its graph read whole for the spec in a worker, with every rule run
(about 99,000 nodes over five practices), each edit read again in this process as the Story editor reads a hand edit
(``GraphReads.read_changed_by_hand``), the first as a check reads it, with the rules the change reaches (card
2f5349326f11). The graph is read for the spec, never taken from the main session's saved graph: that one may owe the
rules of thousands of nodes its refreshes with no rules reached (*RulesOwed*), which the first edit then paid, so its
budget measured whatever the live server last left (card b0242b16771f). Paying such a debt has a budget of its own: the
rules of every node owed, paid as a catch-up after a restart pays them (``GraphReads.pay_owed_batch``).

On 2026-12-13 a scenario of a story test reworded by hand took the working set of a copy of this repository's graph from
898 MB to 1,584 MB, 1,794 MB once put back, as its refresh read every story file again; read alone, from 1,039 MB to
1,204 MB, putting it back kept 3 MB more. A description added to a story on the story map took it from 904 MB to about
1,000 MB. Measured here that day: the first edit after the graph is opened, read with its rules, keeps 99-100 MB and
rises 115 MB at most while it runs, since the code-use checks and the TDD overlay work out once what each way of reaching
code reaches, and keep it; read as the Story editor reads it, about 21 MB. Each edit after it keeps 0 to 6 MB and rises
5 to 11 MB at most, and sixteen story map edits kept 13 MB between them, so nothing piles up; a story map edit takes 1.6
to 2.2 s, a story test's 0.6 to 1.1 s. The budgets below are those with a margin for a loaded machine: a refresh that
keeps a graph, its nodes or the files it parsed again fails here, and says how much it kept."""

import gc
import io
import os
import shutil
import subprocess
import tarfile
import threading
import time
from pathlib import Path

from expects import be_above, be_below, be_true, equal, expect
from mamba import after, before, description, it

from harness.graph.file_lines import extended_length_form, long_path
from harness.graph.graph import Graph
from harness.graph.rules_owed import RulesOwed
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[2]
# What the copy leaves out: the sessions, about 520 MB, and the design canvas's versions, about 400 MB, which no edit
# here reads; the copy is then 68 MB, written in about 6 s.
_LEFT_OUT = [":(exclude).sessions", ":(exclude)harness/.context/ux/design-canvas"]
_STORY_MAP = ".context/story-map.md"
_DESCRIBED_STORY = "### (S) Person --> Organise Context Into Guideline"
_STORY_TEST = "story_tests/author-story-maps/view-story-map/view_story_map_story.test.md"
_REWORDED_SCENARIO = "#### Scenario: Picking a story map opens it"
# Fewer nodes than this repository's graph holds by far: a graph holding fewer was not read whole.
_NODES_OF_THE_REPOSITORY = 50_000
_MB = 2**20
# The first edit after the graph is opened, read with its rules: 99-100 MB kept, 115 MB at most while it ran.
_FIRST_KEPT_BUDGET_MB = 160
_FIRST_RISE_BUDGET_MB = 200
# Each edit after it: 0 to 6 MB kept, 5 to 11 MB at most while it ran.
_EDIT_KEPT_BUDGET_MB = 20
_EDIT_RISE_BUDGET_MB = 60
# Edits that leave the files as they were, after the first round of them: 13 MB over sixteen story map edits.
_ROUNDS = 4
_ROUNDS_KEPT_BUDGET_MB = 40
# The rules of every node owed, paid in this process: before a check let the rules of a node it found nothing on go,
# paying the rules of 26,000 nodes a catch-up owed kept about 95 MB of rule objects for good (card b0242b16771f). Set
# before a run measured them on the graph read for the spec: the kept budget leaves room for the violations found, the
# rise for the rules made and let go node by node.
_DEBT_KEPT_BUDGET_MB = 60
_DEBT_RISE_BUDGET_MB = 250
# A story map edit read as the Story editor reads it: 1.6 to 2.2 s; a story test's 0.6 to 1.1 s.
_STORY_MAP_EDIT_BUDGET_SECONDS = 3.5
_STORY_TEST_EDIT_BUDGET_SECONDS = 2.0


class _ProcessMemory:
    """This process's memory: what it keeps, its private bytes once every cycle is collected, and the most its
    working set reaches while a refresh runs, sampled on a thread of its own."""

    _SAMPLED_EVERY_SECONDS = 0.005

    def __init__(self) -> None:
        self._sampling = False
        self.highest = 0

    def kept(self) -> float:
        """The MB this process keeps once every cycle is collected."""
        gc.collect()
        return self._private_bytes() / _MB

    def working_set(self) -> float:
        return self._working_set_bytes() / _MB

    def __enter__(self) -> "_ProcessMemory":
        self.highest = self.working_set()
        self._sampling = True
        self._sampler = threading.Thread(target=self._sampled, name="memory-sampler", daemon=True)
        self._sampler.start()
        return self

    def __exit__(self, *_exception) -> None:
        self._sampling = False
        self._sampler.join()

    def _sampled(self) -> None:
        while self._sampling:
            self.highest = max(self.highest, self.working_set())
            time.sleep(self._SAMPLED_EVERY_SECONDS)

    def _private_bytes(self) -> int:
        if os.name == "nt":
            return self._windows_counters().PrivateUsage
        return self._status_kilobytes("RssAnon") * 1024

    def _working_set_bytes(self) -> int:
        if os.name == "nt":
            return self._windows_counters().WorkingSetSize
        return self._status_kilobytes("VmRSS") * 1024

    def _windows_counters(self):
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t), ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t), ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t), ("PrivateUsage", ctypes.c_size_t),
            ]

        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        status = ctypes.WinDLL("psapi")
        status.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD]
        counters = Counters()
        counters.cb = ctypes.sizeof(Counters)
        status.GetProcessMemoryInfo(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
        return counters

    def _status_kilobytes(self, field: str) -> int:
        for line in Path("/proc/self/status").read_text(encoding="utf-8").splitlines():
            if line.startswith(field + ":"):
                return int(line.split()[1])
        raise LookupError(f"/proc/self/status gives no {field}")


class _HandEdit:
    """One edit of a file by hand, read again: the seconds it took, the MB the process kept after it, and the most the
    working set rose while it was read."""

    def __init__(self, seconds: float, kept_mb: float, rise_mb: float, read: bool) -> None:
        self.seconds = seconds
        self.kept_mb = kept_mb
        self.rise_mb = rise_mb
        self.read = read


class _HandEditsOfTheRepository:
    """A copy of this repository's files at HEAD, its graph read whole for it, with the story map and a story test
    edited by hand and put back, each read again as it is edited, then the rules of every node owed and paid."""

    def __init__(self) -> None:
        self._folder = Path(SPEC_FOLDERS.made(prefix="hand-edit-memory-"))
        self.copy = self._folder / "repository"
        self.memory = _ProcessMemory()
        self.graph = Graph()
        try:
            self._copied()
            self._opened()
            self._edited()
            self.debt = self._paid_for_every_node()
        except BaseException:
            # before.all failed, so after.all has no run to leave: leave it here, or its folder stays.
            self.leave()
            raise

    def _copied(self) -> None:
        """The repository's files at HEAD, written where their whole path may be longer than Windows opens plainly."""
        archived = subprocess.run(["git", "archive", "HEAD", "--", ".", *_LEFT_OUT], cwd=_REPOSITORY, capture_output=True, check=True).stdout
        with tarfile.open(fileobj=io.BytesIO(archived)) as archive:
            for member in archive:
                if member.isfile():
                    target = long_path(self.copy / member.name)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(archive.extractfile(member).read())

    def _opened(self) -> None:
        """The graph of the copy, kept in a folder of the spec's own and read whole in a worker, every rule run on it, so
        it owes the rules nothing."""
        kept = self._folder / "kept"
        kept.mkdir()
        self.graph.kept_in = kept
        self.graph.reads.open_saved(self.copy)
        self.graph.reads.current(True)
        self.held = self.held_nodes
        self.owed_at_first = self._owed()

    def _edited(self) -> None:
        story_map = self._text_of(_STORY_MAP)
        story_test = self._text_of(_STORY_TEST)
        described = self._replaced(story_map, _DESCRIBED_STORY, f"{_DESCRIBED_STORY}\n\nSorted first, by hand.")
        reworded = self._replaced(story_test, _REWORDED_SCENARIO, f"{_REWORDED_SCENARIO} at once")
        self.first = self._read_with_its_rules(_STORY_TEST, reworded)
        self.story_test_put_back = self._read_as_the_editor_reads(_STORY_TEST, story_test)
        self.story_map_edits: list[_HandEdit] = []
        self.story_test_edits: list[_HandEdit] = []
        for round in range(_ROUNDS):
            if round == 1:
                self.after_first_round_mb = self.memory.kept()
            self.story_map_edits += [self._read_as_the_editor_reads(_STORY_MAP, described), self._read_as_the_editor_reads(_STORY_MAP, story_map)]
            self.story_test_edits += [self._read_as_the_editor_reads(_STORY_TEST, reworded), self._read_as_the_editor_reads(_STORY_TEST, story_test)]
        self.edits = [self.story_test_put_back, *self.story_map_edits, *self.story_test_edits]
        self.rounds_kept_mb = self.memory.kept() - self.after_first_round_mb

    def _read_with_its_rules(self, path: str, text: str) -> _HandEdit:
        """The edit read as a check reads it, in this process: the file read again and the rules it reaches run."""
        return self._read(path, text, self._checked)

    def _read_as_the_editor_reads(self, path: str, text: str) -> _HandEdit:
        """The edit read as the Story editor reads a hand edit, with no rules: only when the file changed since read."""
        return self._read(path, text, lambda file: self.graph.reads.read_changed_by_hand([file]))

    def _paid_for_every_node(self) -> _HandEdit:
        """The rules of every node of every practice owed, as a catch-up that read the whole working copy with none
        leaves them, then paid in this process."""
        for practice in self.graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            RulesOwed(in_graph.root).add(set(), {node.node_id for node in in_graph.nodes()})
        kept_before = self.memory.kept()
        working_before = self.memory.working_set()
        with self.memory:
            started = time.perf_counter()
            while self.graph.reads.pay_owed_batch(apart=False):
                pass
            seconds = time.perf_counter() - started
        self.owed_once_paid = self._owed()
        return _HandEdit(seconds, self.memory.kept() - kept_before, self.memory.highest - working_before, True)

    def _owed(self) -> list[str]:
        """The practices whose rules owe anything."""
        return sorted(key for key, practice in self.graph.practices.opened.items() if RulesOwed(practice.reading.in_graph.root).is_owed)

    def _checked(self, file: Path) -> bool:
        self.graph.reads.refreshed([str(file)], self._folder / "checked.json")
        return True

    def _read(self, path: str, text: str, read) -> _HandEdit:
        file = self.copy / path
        file.write_bytes(text.encode("utf-8"))
        kept_before = self.memory.kept()
        working_before = self.memory.working_set()
        with self.memory:
            started = time.perf_counter()
            was_read = read(file)
            seconds = time.perf_counter() - started
        return _HandEdit(seconds, self.memory.kept() - kept_before, self.memory.highest - working_before, bool(was_read))

    def _text_of(self, path: str) -> str:
        return (self.copy / path).read_bytes().decode("utf-8")

    def _replaced(self, text: str, line: str, new: str) -> str:
        if line not in text:
            raise LookupError(f"the repository's copy writes no line {line!r}")
        newline = "\r\n" if "\r\n" in text else "\n"
        return text.replace(line, new.replace("\n", newline), 1)

    @property
    def held_nodes(self) -> int:
        return sum(len(practice.reading.in_graph.nodes()) for practice in self.graph.practices.opened.values())

    def leave(self) -> None:
        try:
            self.graph.build.stop_worker()
        finally:
            shutil.rmtree(extended_length_form(str(self._folder.resolve()), 0) if os.name == "nt" else self._folder, ignore_errors=True)


with description("a hand edit read again on this repository's graph") as self:
    with before.all:
        self.run = _HandEditsOfTheRepository()

    with after.all:
        # A before.all that failed set no run; its own failure is the one to show, not a missing attribute here.
        run = getattr(self, "run", None)
        if run is not None:
            run.leave()

    with it("should hold the repository's whole graph before the first edit"):
        expect(self.run.held).to(be_above(_NODES_OF_THE_REPOSITORY))

    with it("should owe the rules nothing before the first edit"):
        expect(self.run.owed_at_first).to(equal([]))

    with it("should read every edit again"):
        expect(all(edit.read for edit in [self.run.first, *self.run.edits])).to(be_true)

    with description("the first edit after the graph is opened, read with the rules it reaches"):
        with it("should keep at most what the rules work out once, under 160 MB"):
            expect(self.run.first.kept_mb).to(be_below(_FIRST_KEPT_BUDGET_MB))

        with it("should rise under 200 MB while it is read"):
            expect(self.run.first.rise_mb).to(be_below(_FIRST_RISE_BUDGET_MB))

    with description("each edit after it, read as the Story editor reads it"):
        with it("should keep under 20 MB"):
            expect(max(edit.kept_mb for edit in self.run.edits)).to(be_below(_EDIT_KEPT_BUDGET_MB))

        with it("should rise under 60 MB while it is read"):
            expect(max(edit.rise_mb for edit in self.run.edits)).to(be_below(_EDIT_RISE_BUDGET_MB))

        with it("should read a description added to a story on the story map within its budget, 3.5 seconds"):
            expect(max(edit.seconds for edit in self.run.story_map_edits)).to(be_below(_STORY_MAP_EDIT_BUDGET_SECONDS))

        with it("should read a scenario of a story test reworded within its budget, 2 seconds"):
            expect(max(edit.seconds for edit in self.run.story_test_edits)).to(be_below(_STORY_TEST_EDIT_BUDGET_SECONDS))

    with description("rounds of edits that leave the files as they were"):
        with it("should keep under 40 MB between them, so nothing piles up"):
            expect(self.run.rounds_kept_mb).to(be_below(_ROUNDS_KEPT_BUDGET_MB))

    with description("the rules of every node owed, paid as a catch-up after a restart pays them"):
        with it("should owe nothing once paid"):
            expect(self.run.owed_once_paid).to(equal([]))

        with it("should keep under 60 MB, the violations found and no rule objects of the nodes they found none on"):
            expect(self.run.debt.kept_mb).to(be_below(_DEBT_KEPT_BUDGET_MB))

        with it("should rise under 250 MB while it is paid"):
            expect(self.run.debt.rise_mb).to(be_below(_DEBT_RISE_BUDGET_MB))
