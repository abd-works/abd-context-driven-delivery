"""How long each CDD tool was measured to take: the speed facts a checkout keeps on a tool's path, and the calls the cdd
server logged past their limit, by the tool's name."""

import json
from pathlib import Path

from expects import be_none, equal, expect
from mamba import after, before, description, it

from cdd_guidance.patterns.cdd_tool.measured_calls import Measured, MeasuredCalls
from harness.metrics.spec_support.fake_commit_history import FakeCommitHistory
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _fact(node: str, figure: float, commit: str) -> str:
    return json.dumps({"node": node, "type": "speed", "figure": figure, "unit": "s", "commit": commit, "target_limit": 5.0,
                       "raised_by": None, "product": "cdd-knowledge-graph", "dataset": "one-shelf"})


_LOG = (
    "INFO:harness.mcp:started\n"
    "WARNING:harness.metrics.watch:over a limit, with no message sent: shelf.take of 1 file (shelf.py): 12.5 s, past its limit of 5 s on dataset one-shelf; cause: it waited\n"
    "WARNING:harness.metrics.watch:over a limit, with no message sent: shelf.take of store/shop/shelf: 31.0 s, past its limit of 5 s on dataset one-shelf; broken 2 times, at worst 31.0 s\n"
)


def _written_on(log: Path, line: str) -> None:
    """Add line to the end of log, as the running server adds to its own."""
    with log.open("a", encoding="utf-8") as text:
        text.write(line)


with description("the measured calls of a checkout") as self:
    with before.all:
        self.made = SPEC_FOLDERS.temporary()
        root = Path(self.made.name)
        facts = root / ".context" / "measured-facts"
        facts.mkdir(parents=True)
        (facts / "c1.jsonl").write_text(_fact("store/shop/shelf/show/one-shelf", 4.0, "c1") + "\n", encoding="utf-8")
        (facts / "c2.jsonl").write_text(_fact("store/shop/shelf/show/one-shelf", 14.0, "c2") + "\n", encoding="utf-8")
        (root / "server.log").write_text(_LOG, encoding="utf-8")
        self.calls = MeasuredCalls(root, (root / "server.log", root / "server.log.1"), FakeCommitHistory("c1", "c2"))

    with after.all:
        self.made.cleanup()

    with it("should answer the latest fact on a node under the tool's path"):
        expect(self.calls.slowest("store/shop/shelf/show", "shelf.show")).to(equal(Measured(14.0, "the measured fact on commit c2")))

    with it("should answer the slowest call the server logged of the tool, by its name"):
        expect(self.calls.slowest("store/shop/shelf/take", "shelf.take")).to(equal(Measured(31.0, "the cdd server's log (server.log)")))

    with it("should answer nothing of a tool no fact and no log line measured"):
        expect(self.calls.slowest("store/shop/shelf/tidy", "shelf.tidy")).to(be_none)

    with it("should not take a tool whose path only starts like another's"):
        expect(self.calls.slowest("store/shop/shelf/sho", "shelf.sho")).to(be_none)


with description("the measured calls of a checkout whose server writes on in its log") as self:
    with before.all:
        self.made = SPEC_FOLDERS.temporary()
        self.log = Path(self.made.name) / "server.log"
        self.log.write_text(_LOG, encoding="utf-8")
        self.calls = MeasuredCalls(self.made.name, (self.log,), FakeCommitHistory("c1"))
        self.calls.slowest("store/shop/shelf/take", "shelf.take")
        _written_on(self.log, "WARNING:harness.metrics.watch:over a limit, with no message sent: shelf.tidy of 1 file: 11.0 s, past its limit of 5 s on dataset one-shelf\n")

    with after.all:
        self.made.cleanup()

    with it("should find a call the server logged after it was last asked"):
        expect(self.calls.slowest("store/shop/shelf/tidy", "shelf.tidy")).to(equal(Measured(11.0, "the cdd server's log (server.log)")))

    with it("should keep what it read before"):
        expect(self.calls.slowest("store/shop/shelf/take", "shelf.take").seconds).to(equal(31.0))

    with it("should read the log from its start once it is rotated and begins anew"):
        self.log.write_text("WARNING:harness.metrics.watch:over a limit, with no message sent: shelf.take of 1 file: 10.5 s, past its limit of 5 s\n", encoding="utf-8")
        expect(self.calls.slowest("store/shop/shelf/take", "shelf.take").seconds).to(equal(10.5))
