from datetime import datetime, timezone
from pathlib import Path

from expects import equal, expect, raise_error
from mamba import before, describe, it

from harness.evals.traces.queue_event import QueueEvent
from harness.evals.traces.run_log import RunLog, RunLogUnreadable
from harness.evals.traces.run_record import RunRecord
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def run(run_id: str, started: str, why_stopped: str = "done") -> RunRecord:
    return RunRecord(run_id, "robot", "graph-fixes", "chat", "agent", "Bolt", ["2f5349326f11"], started, started, 1, 0, 10, 100, why_stopped, "queue")


with describe("a session's run log"):
    with before.each:
        self.archive = Path(SPEC_FOLDERS.made()) / ".sessions" / "graph-fixes" / "queue-archive"
        self.log = RunLog(self.archive)

    with describe("with nothing recorded"):
        with it("holds no run and no event"):
            expect((self.log.runs, self.log.events)).to(equal(([], [])))
        with it("is the log of the session its folder names"):
            expect(self.log.session).to(equal("graph-fixes"))

    with describe("that recorded a run"):
        with before.each:
            self.log.recorded(run("c-a-0", "2026-12-17T10:00:00Z"))

        with it("reads it back as it was recorded"):
            expect(self.log.runs).to(equal([run("c-a-0", "2026-12-17T10:00:00Z")]))
        with it("keeps the same run recorded again in its place, not twice"):
            self.log.recorded(run("c-a-0", "2026-12-17T10:00:00Z", "stopped_not_done"))
            expect([kept.why_stopped for kept in self.log.runs]).to(equal(["stopped_not_done"]))
        with it("keeps another run after it"):
            self.log.recorded(run("c-a-1", "2026-12-17T11:00:00Z"))
            expect([kept.run_id for kept in self.log.runs]).to(equal(["c-a-0", "c-a-1"]))
        with it("merges converted runs in order of when they started"):
            self.log.merged([run("c-b-0", "2026-12-17T09:00:00Z"), run("c-a-0", "2026-12-17T10:00:00Z", "ran_out")])
            expect([(kept.run_id, kept.why_stopped) for kept in self.log.runs]).to(equal([("c-b-0", "done"), ("c-a-0", "ran_out")]))
        with it("finds the runs of a card"):
            expect([kept.run_id for kept in self.log.runs_of("2f5349326f11")]).to(equal(["c-a-0"]))

    with describe("that kept an event"):
        with it("reads it back"):
            event = QueueEvent("2f5349326f11", "done", "2026-12-17T10:00:00Z", "Bolt")
            self.log.happened(event)
            expect(self.log.events).to(equal([event]))

    with describe("whose runs file cannot be read"):
        with it("refuses, naming the file and line, rather than writing over it"):
            self.archive.mkdir(parents=True)
            (self.archive / "runs.jsonl").write_text("{not json\n", encoding="utf-8")
            expect(lambda: self.log.recorded(run("c-a-0", "2026-12-17T10:00:00Z"))).to(raise_error(RunLogUnreadable))

    with describe("kept outside any checkout"):
        with it("joins runs to no commits"):
            outside = RunLog(Path(SPEC_FOLDERS.made()) / "queue-archive")
            expect(outside.commits_since("2026-12-17").guidance_at(datetime.now(timezone.utc))).to(equal(""))
