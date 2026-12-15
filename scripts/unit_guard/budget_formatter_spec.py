"""The unit tier's output format settles the spec process's heap as each top-level subject starts, outside every example's
time (card dd03e081ec4c): what the subjects before it left is collected, and what is still held is moved out of the
collector's reach (``gc.freeze``). A full collection an example's objects set off then walks only what was made since,
not every object of every spec file the process loaded, which took up to 881 ms and was charged to whichever example
was running."""

import gc
import importlib.util
import weakref
from pathlib import Path

from expects import be_above, be_none, expect
from mamba import after, before, context, description, it
from mamba.example_group import ExampleGroup
from mamba.settings import Settings

_SPEC = importlib.util.spec_from_file_location("budget_formatter_under_spec", Path(__file__).with_name("budget_formatter.py"))
budget_formatter = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(budget_formatter)


class _Held:
    def __init__(self) -> None:
        self.itself = self


def _subject_started(nested: bool) -> None:
    """Tell the unit tier's format that a subject started: a top-level one, or one nested in another."""
    subject = ExampleGroup("a subject")
    if nested:
        subject = ExampleGroup("a state of the subject", parent=subject)
    budget_formatter.BudgetProgress(Settings()).example_group_started(subject)


with description("a unit spec process whose output the unit tier's format writes"):
    # The collector runs only when a settle runs it: an automatic collection between letting a cycle go and the settle
    # could free it too, and an example would pass without the settle collecting anything.
    with before.each:
        self.was_collecting = gc.isenabled()
        gc.disable()

    with after.each:
        gc.unfreeze()
        if self.was_collecting:
            gc.enable()

    with context("that a top-level subject starts"):
        with before.each:
            gc.freeze()
            cycle = _Held()
            self.cycle = weakref.ref(cycle)
            self.frozen_before = gc.get_freeze_count()
            self.held = _Held()
            del cycle
            _subject_started(nested=False)

        with it("should collect what the subjects before it left"):
            expect(self.cycle()).to(be_none)

        with it("should move what is still held out of the collector's reach"):
            expect(gc.get_freeze_count()).to(be_above(self.frozen_before))

    # Freezing is never undone in the process: unfreezing before each collection made every settle walk the whole heap
    # again, 151 settles over the clean engineering specs in one process taking 21.6 s instead of 0.46 s.
    with context("that froze a cycle at one top-level subject's start, let go of before the next starts"):
        with before.each:
            cycle = _Held()
            self.cycle = weakref.ref(cycle)
            _subject_started(nested=False)
            del cycle
            _subject_started(nested=False)

        with it("should keep it until the process ends, since a frozen object is never collected again"):
            expect(self.cycle()).not_to(be_none)

    with context("that a subject nested in another starts"):
        with before.each:
            gc.freeze()
            self.frozen_before = gc.get_freeze_count()
            self.held = _Held()
            _subject_started(nested=True)

        # A frozen object let go of is freed at once, so the count may fall a little, but nothing new is frozen.
        with it("should leave the heap as it is, since its examples' subject was settled when it started"):
            expect(gc.get_freeze_count()).not_to(be_above(self.frozen_before))
