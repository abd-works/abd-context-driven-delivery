"""The cdd server process at its start, stopped before it claims a port, so this spec starts no server."""
import gc
from unittest.mock import patch

from expects import equal, expect, raise_error
from mamba import after, before, description, it

import harness.mcp.__main__ as server_main


class StartStopped(Exception):
    """Raised where the server would read its arguments, so its start goes no further."""


with description("the cdd server process as it starts") as self:
    with before.each:
        self.before = gc.get_threshold()
        with patch.object(server_main, "_arguments", side_effect=StartStopped):
            expect(server_main.main).to(raise_error(StartStopped))
        self.started = gc.get_threshold()

    with after.each:
        gc.set_threshold(*self.before)

    with it("should collect its young objects once 10,000 more are made than freed, so an edit's objects set off no full collection"):
        expect(self.started[0]).to(equal(10_000))

    with it("should leave how often the older generations are collected as it was"):
        expect(self.started[1:]).to(equal(self.before[1:]))
