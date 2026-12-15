"""The memory a process keeps for itself, read from its system."""
import os

from expects import be_above, be_none, expect
from mamba import context, description, it

from harness.process.process_memory import machine_free_megabytes, own_private_megabytes, private_megabytes

# No process has this id: Windows gives multiples of four, and Linux none above its highest, 4194304.
NO_PROCESS = 2**31 - 3

with description("the memory a process keeps for itself") as self:
    with context("of this process"):
        with it("should grow by what the process takes"):
            before = own_private_megabytes()
            taken = bytearray(os.urandom(1024)) * (40 * 1024)
            expect(own_private_megabytes() - before).to(be_above(30))
            del taken

    with context("of a process that has ended"):
        with it("should be none"):
            expect(private_megabytes(NO_PROCESS)).to(be_none)

    with context("with the memory the machine can still give"):
        with it("should be some while this spec runs"):
            expect(machine_free_megabytes()).to(be_above(0))
