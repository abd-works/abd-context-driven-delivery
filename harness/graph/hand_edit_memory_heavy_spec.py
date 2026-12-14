"""The memory a hand edit's refresh keeps and the most it takes while it runs, beside the time it takes, on a real-size
project: a copy of this repository's files at HEAD, its graph read whole for the spec in a worker, with every rule run
(about 99,000 nodes over five practices), each edit read again in this process as the Story editor reads a hand edit
(``GraphReads.read_changed_by_hand``), the first as a check reads it, with the rules the change reaches (card
2f5349326f11). The graph is read for the spec, never taken from the main session's saved graph: that one may have not yet run the
rules of thousands of nodes its refreshes with no rules reached (*RulesNotRun*), which the first edit then run, so its
budget measured whatever the live server last left (card b0242b16771f). Running such a debt has a budget of its own: the
rules of every node not yet run, run as a catch-up after a restart runs them (``GraphReads.run_rules_batch_not_yet_run``).

On 2026-12-13 a scenario of a story test reworded by hand took the working set of a copy of this repository's graph from
898 MB to 1,584 MB, 1,794 MB once put back, as its refresh read every story file again; read alone, from 1,039 MB to
1,204 MB, putting it back kept 3 MB more. A description added to a story on the story map took it from 904 MB to about
1,000 MB. Measured here that day: the first edit after the graph is opened, read with its rules, keeps 99-100 MB and
rises 115 MB at most while it runs, since the code-use checks and the TDD overlay work out once what each way of reaching
code reaches, and keep it; read as the Story editor reads it, about 21 MB. Each edit after it keeps 0 to 6 MB and rises
5 to 11 MB at most, and sixteen story map edits kept 13 MB between them, so nothing piles up; a story map edit takes 1.6
to 2.2 s, a story test's 0.6 to 1.1 s. The budgets below are those with a margin for a loaded machine: a refresh that
keeps a graph, its nodes or the files it parsed again fails here, and says how much it kept.

What each edit and the rules run keep is counted in the blocks the interpreter's allocator holds for live objects
(``ProcessMemory.objects_kept``), not in private bytes. Since 013199011 a saved graph is restored straight into nodes, and
that restore leaves none of the freed space the old one left behind for the edits after it to fill, so private bytes
counted every object an edit made, about 200 MB more for the first edit, where the objects kept were the same block for
block (card b60121333034). Measured at c69b305f9, before that commit: the first edit kept 1,415,092 blocks, the rounds
after the first 405,231 between them, and running every rule not yet run 887,122. One ceiling on the private bytes the
whole run keeps stays, so a refresh that keeps memory outside the allocator's blocks still fails here."""

import os
import shutil
import time
from pathlib import Path

from expects import be_above, be_below, be_true, equal, expect
from mamba import after, before, description, it

from harness.graph.file_lines import extended_length_form
from harness.graph.graph import Graph
from harness.graph.memory_spec_support import ProcessMemory, copy_of_repository
from harness.graph.rules_not_run import RulesNotRun
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY_MAP = ".context/story-map.md"
_DESCRIBED_STORY = "### (S) Person --> Organise Context Into Guideline"
_STORY_TEST = "story_tests/author-story-maps/view-story-map/view_story_map_story.test.md"
_REWORDED_SCENARIO = "#### Scenario: Picking a story map opens it"
# Fewer nodes than this repository's graph holds by far: a graph holding fewer was not read whole.
_NODES_OF_THE_REPOSITORY = 50_000
# The first edit after the graph is opened, read with its rules: 1,415,092 blocks kept at c69b305f9; the working set rose
# 115 MB at most while it ran then, 211 MB since 013199011 leaves no freed space for it to fill.
_FIRST_KEPT_BUDGET_BLOCKS = 1_800_000
_FIRST_RISE_BUDGET_MB = 260
# Each edit after it: 0 to 6 MB kept, 5 to 11 MB at most while it ran.
_EDIT_KEPT_BUDGET_MB = 20
_EDIT_RISE_BUDGET_MB = 60
# Edits that leave the files as they were, after the first round of them: 405,231 blocks over three rounds at c69b305f9,
# most of them nodes let go of that readers of touched nodes kept, about 45,000 once they kept none (card b60121333034).
_ROUNDS = 4
_ROUNDS_KEPT_BUDGET_BLOCKS = 200_000
# The rules of every node not yet run, run in this process: before a check let the rules of a node it found nothing on go,
# running the rules of 26,000 nodes a catch-up not yet run kept about 95 MB of rule objects for good (card b0242b16771f). Set
# before a run measured them on the graph read for the spec: the kept budget leaves room for the violations found, the
# rise for the rules made and let go node by node.
# Kept 887,122 blocks at c69b305f9, 816,000 once a node keeps only the rules that found something (card b60121333034).
_DEBT_KEPT_BUDGET_BLOCKS = 1_100_000
_DEBT_RISE_BUDGET_MB = 250
# The private bytes the whole run keeps, from the graph opened to every rule run: 123 MB at c69b305f9, 303 MB since
# 013199011.
_RUN_KEPT_CEILING_MB = 450
# A story map edit read as the Story editor reads it: 1.6 to 2.2 s; a story test's 0.6 to 1.1 s.
_STORY_MAP_EDIT_BUDGET_SECONDS = 3.5
_STORY_TEST_EDIT_BUDGET_SECONDS = 2.0


class _HandEdit:
    """One edit of a file by hand, read again: the seconds it took, the MB and the allocator's blocks the process kept
    after it, and the most the working set rose while it was read."""

    def __init__(self, seconds: float, kept_mb: float, kept_blocks: int, rise_mb: float, read: bool) -> None:
        self.seconds = seconds
        self.kept_mb = kept_mb
        self.kept_blocks = kept_blocks
        self.rise_mb = rise_mb
        self.read = read


class _HandEditsOfTheRepository:
    """A copy of this repository's files at HEAD, its graph read whole for it, with the story map and a story test
    edited by hand and put back, each read again as it is edited, then the rules of every node not yet run and run."""

    def __init__(self) -> None:
        self._folder = Path(SPEC_FOLDERS.made(prefix="hand-edit-memory-"))
        self.copy = self._folder / "repository"
        self.memory = ProcessMemory()
        self.graph = Graph()
        try:
            copy_of_repository(self.copy)
            self._opened()
            self._edited()
            self.debt = self._run_for_every_node()
        except BaseException:
            # before.all failed, so after.all has no run to leave: leave it here, or its folder stays.
            self.leave()
            raise

    def _opened(self) -> None:
        """The graph of the copy, kept in a folder of the spec's own and read whole in a worker, every rule run on it, so
        it leaves no rule not yet run."""
        kept = self._folder / "kept"
        kept.mkdir()
        self.graph.kept_in = kept
        self.graph.reads.open_saved(self.copy)
        self.graph.reads.current(True)
        self.held = self.held_nodes
        self.not_run_at_first = self._not_run()
        self.opened_mb = self.memory.kept()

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
                self.after_first_round_blocks = self.memory.objects_kept()
            self.story_map_edits += [self._read_as_the_editor_reads(_STORY_MAP, described), self._read_as_the_editor_reads(_STORY_MAP, story_map)]
            self.story_test_edits += [self._read_as_the_editor_reads(_STORY_TEST, reworded), self._read_as_the_editor_reads(_STORY_TEST, story_test)]
        self.edits = [self.story_test_put_back, *self.story_map_edits, *self.story_test_edits]
        self.rounds_kept_blocks = self.memory.objects_kept() - self.after_first_round_blocks

    def _read_with_its_rules(self, path: str, text: str) -> _HandEdit:
        """The edit read as a check reads it, in this process: the file read again and the rules it reaches run."""
        return self._read(path, text, self._checked)

    def _read_as_the_editor_reads(self, path: str, text: str) -> _HandEdit:
        """The edit read as the Story editor reads a hand edit, with no rules: only when the file changed since read."""
        return self._read(path, text, lambda file: self.graph.reads.read_changed_by_hand([file]))

    def _run_for_every_node(self) -> _HandEdit:
        """The rules of every node of every practice not yet run, as a catch-up that read the whole working copy with none
        leaves them, then run in this process."""
        for practice in self.graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            RulesNotRun(in_graph.root).add(set(), {node.node_id for node in in_graph.nodes()})
        kept_before = self.memory.kept()
        blocks_before = self.memory.objects_kept()
        working_before = self.memory.working_set()
        with self.memory:
            started = time.perf_counter()
            while self.graph.reads.run_rules_batch_not_yet_run(apart=False):
                pass
            seconds = time.perf_counter() - started
        self.not_run_once_run = self._not_run()
        debt = _HandEdit(seconds, self.memory.kept() - kept_before, self.memory.objects_kept() - blocks_before, self.memory.highest - working_before, True)
        self.run_kept_mb = self.memory.kept() - self.opened_mb
        return debt

    def _not_run(self) -> list[str]:
        """The practices whose rules have not yet run anything."""
        return sorted(key for key, practice in self.graph.practices.opened.items() if RulesNotRun(practice.reading.in_graph.root).any_not_run)

    def _checked(self, file: Path) -> bool:
        self.graph.reads.refreshed([str(file)], self._folder / "checked.json")
        return True

    def _read(self, path: str, text: str, read) -> _HandEdit:
        file = self.copy / path
        file.write_bytes(text.encode("utf-8"))
        kept_before = self.memory.kept()
        blocks_before = self.memory.objects_kept()
        working_before = self.memory.working_set()
        with self.memory:
            started = time.perf_counter()
            was_read = read(file)
            seconds = time.perf_counter() - started
        return _HandEdit(seconds, self.memory.kept() - kept_before, self.memory.objects_kept() - blocks_before, self.memory.highest - working_before, bool(was_read))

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

    with it("should leave no rule not yet run before the first edit"):
        expect(self.run.not_run_at_first).to(equal([]))

    with it("should read every edit again"):
        expect(all(edit.read for edit in [self.run.first, *self.run.edits])).to(be_true)

    with description("the first edit after the graph is opened, read with the rules it reaches"):
        with it("should keep at most what the rules work out once, under 1,800,000 blocks"):
            expect(self.run.first.kept_blocks).to(be_below(_FIRST_KEPT_BUDGET_BLOCKS))

        with it("should rise under 260 MB while it is read"):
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
        with it("should keep under 200,000 blocks between them, so nothing piles up"):
            expect(self.run.rounds_kept_blocks).to(be_below(_ROUNDS_KEPT_BUDGET_BLOCKS))

    with description("the rules of every node not yet run, run as a catch-up after a restart runs them"):
        with it("should have no rule not yet run once run"):
            expect(self.run.not_run_once_run).to(equal([]))

        with it("should keep under 1,100,000 blocks, the violations found and the rules that found them, no other rule object"):
            expect(self.run.debt.kept_blocks).to(be_below(_DEBT_KEPT_BUDGET_BLOCKS))

        with it("should rise under 250 MB while it is run"):
            expect(self.run.debt.rise_mb).to(be_below(_DEBT_RISE_BUDGET_MB))

    with description("the whole run, from the graph opened to every rule run"):
        with it("should keep under 450 MB of private bytes"):
            expect(self.run.run_kept_mb).to(be_below(_RUN_KEPT_CEILING_MB))
