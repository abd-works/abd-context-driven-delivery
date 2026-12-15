"""The unit tier's time budget, as Mamba output formats. ``scripts/test.ps1 -Suite unit`` puts this folder on PYTHONPATH
and runs every spec file with ``--format budget_formatter.BudgetDocumentation`` (``BudgetProgress`` for the quiet re-run),
a custom formatter Mamba builds from that dotted name: Mamba's own extension point for hearing each example's end.

A unit example runs in microseconds to a few milliseconds, so hundreds of them run in seconds. Each example that takes
longer than ``CDD_UNIT_EXAMPLE_BUDGET_MS`` (its before.each and after.each included) is written, with its spec file and
its time, to the log ``CDD_UNIT_GUARD_LOG`` names, and the run fails that file. An example that needs real git, a
process, a server, or a big load to say what it says belongs in a ``*_heavy_spec.py``; otherwise make it fast with a
fake (``MockGit``) or a shared fixture.

The format settles the process's heap as each top-level subject starts, outside every example's time
(*SettledBetweenSubjects*), so a full collection is charged to no example."""

from __future__ import annotations

import gc
import os
from typing import TYPE_CHECKING

from mamba.formatters import DocumentationFormatter, ProgressFormatter

if TYPE_CHECKING:
    from mamba.example import Example
    from mamba.example_group import ExampleGroup
    from mamba.settings import Settings

MILLISECONDS_PER_SECOND = 1000


class UnitBudget:
    """The budget one spec process times its examples against, and the log an example over it is written to."""

    def __init__(self, log: str, budget_ms: float) -> None:
        self.log = log
        self.seconds = budget_ms / MILLISECONDS_PER_SECOND

    @classmethod
    def from_environment(cls) -> UnitBudget:
        return cls(os.environ.get("CDD_UNIT_GUARD_LOG", ""), float(os.environ.get("CDD_UNIT_EXAMPLE_BUDGET_MS", "100")))

    def over_budget_line(self, example: Example) -> str:
        """The log line for an example that ran past the budget: its spec file, its time, and its describe path; empty
        for an example within the budget."""
        seconds = example.elapsed_time.total_seconds()
        if seconds <= self.seconds:
            return ""
        return f"{self._spec_file(example)}\t{round(seconds * MILLISECONDS_PER_SECOND)}\t{self._example_path(example)}\n"

    def record(self, example: Example) -> None:
        """Write an example that ran past the budget to the log; nothing when no log is named."""
        line = self.over_budget_line(example)
        if not self.log or not line:
            return
        with open(self.log, "a", encoding="utf-8") as log:
            log.write(line)

    def _spec_file(self, example: Example) -> str:
        """The spec file that declares the example."""
        code = getattr(getattr(example, "test", None), "__code__", None)
        return code.co_filename if code is not None else "<unknown spec>"

    def _example_path(self, example: Example) -> str:
        """The example's describe path, outermost first."""
        names = []
        node = example
        while node is not None:
            name = getattr(node, "name", "")
            if name:
                names.append(str(name))
            node = getattr(node, "parent", None)
        return " / ".join(reversed(names))


class SettledBetweenSubjects:
    """The spec process's heap, settled as each top-level subject starts, before its before.all and its first example's
    time begins: what the subjects before it left is collected, then everything still held is moved out of the
    collector's reach (``gc.freeze``), as the cdd server settles its heap once a graph is built. A process of the re-run
    pass holds the objects of up to 27 spec files, and the full collections an example's objects set off walked all of
    them, up to 881 ms charged to whichever example was running (card dd03e081ec4c). Settled, a collection walks only
    what was made since the subject started, and the collection here walks only what the subjects since the last
    settle made. What a spec unfreezes itself, as the settled heap's specs do, is settled again at the next subject.

    A frozen object is never collected again in the process: a cycle of objects alive at one settle and let go of later,
    such as an entry a cache evicts in a later subject, stays until the process ends, and so does a leak made by a cycle
    that was alive at a settle, unseen. The cdd server settles once, after it builds a graph it keeps; a spec process
    settles at every top-level subject, so what it keeps this way can only grow over its life. It is not undone, because
    unfreezing before each collection makes every settle walk the whole heap again: over the 68 clean engineering spec
    files in one process, 151 settles took 21.6 s instead of 0.46 s and the run 44.8 s instead of 23.7 s. A spec process
    lives for one batch of files, and its peak memory fell with the settle (579 to 522 MB on 166 files)."""

    def started(self, subject: ExampleGroup) -> None:
        """Settle the heap when subject is a top-level one; a subject nested in another was settled with it."""
        if subject.parent is not None:
            return
        gc.collect()
        gc.freeze()


class BudgetTiming:
    """A Mamba output format's part that times each finished example against the unit budget, mixed in ahead of the
    format it reports through."""

    def __init__(self, mamba_settings: Settings) -> None:
        super().__init__(mamba_settings)
        self.budget = UnitBudget.from_environment()
        self.heap = SettledBetweenSubjects()

    def example_group_started(self, example_group: ExampleGroup) -> None:
        self.heap.started(example_group)
        super().example_group_started(example_group)

    def example_passed(self, example: Example) -> None:
        super().example_passed(example)
        self.budget.record(example)

    def example_failed(self, example: Example) -> None:
        super().example_failed(example)
        self.budget.record(example)


class BudgetDocumentation(BudgetTiming, DocumentationFormatter):
    """Mamba's documentation output, with each finished example timed against the unit budget."""


class BudgetProgress(BudgetTiming, ProgressFormatter):
    """Mamba's progress output, with each finished example timed against the unit budget."""
