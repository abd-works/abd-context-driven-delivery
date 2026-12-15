"""How the system ranks a process beside the other programs, read from Windows."""
import os
import sys

from expects import be_none, equal, expect
from mamba import context, description, it

from harness.process.process_priority import ProcessPriority

# No process has this id: Windows gives multiples of four.
NO_PROCESS = 2**31 - 3

with description("the priority of a process") as self:
    with context("of a program a person starts"):
        with it("should wait behind no other program"):
            expect(ProcessPriority.normal().below_normal).to(equal([]))

    with context("of one a scheduled task starts with no priority asked for"):
        with it("should wait behind other programs for the processor, the disk and memory"):
            expect(ProcessPriority(0x4000, 1, 2).below_normal).to(equal(["the processor", "the disk", "memory"]))

    # The lead set the processor alone to normal by hand on 2026-12-15; the disk and memory were still low.
    with context("set to normal for the processor alone"):
        with it("should still wait for the disk and memory"):
            expect(ProcessPriority(0x20, 1, 2).below_normal).to(equal(["the disk", "memory"]))

    with context("of a process that runs"):
        with it("should be told by Windows"):
            expect(ProcessPriority.of(os.getpid()) is not None).to(equal(sys.platform == "win32"))

    with context("of a process that has ended"):
        with it("should be none"):
            expect(ProcessPriority.of(NO_PROCESS)).to(be_none)
