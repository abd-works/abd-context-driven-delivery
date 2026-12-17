import json
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

from expects import equal, expect, raise_error
from mamba import before, describe, it

from unittest.mock import patch

from harness.evals.traces import run_log
from harness.evals.traces.queue_event import QueueEvent
from harness.evals.traces.run_log import RunLog, RunLogUnreadable
from harness.evals.traces.run_record import RunRecord
from harness.process.lock_file import LockFile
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

    with describe("while another caller holds it for a change"):
        with it("waits for it to let go before recording, so neither change is lost"):
            held = LockFile(self.archive / "runs.jsonl.lock", 5.0)
            held.claim()
            recording = threading.Thread(target=self.log.recorded, args=(run("c-a-0", "2026-12-17T10:00:00Z"),))
            recording.start()
            time.sleep(0.03)
            waited = self.log.runs
            held.release()
            recording.join()
            expect((waited, [kept.run_id for kept in self.log.runs])).to(equal(([], ["c-a-0"])))

    with describe("while a reader has its runs file open"):
        with it("lets a recording swap the file in, the reader reading the runs as they were when it began"):
            self.log.recorded(run("c-a-0", "2026-12-17T10:00:00Z"))
            read_as = RunRecord.from_json
            recorded_meanwhile = []

            def reading(line):
                if not recorded_meanwhile:
                    recorded_meanwhile.append(line)
                    RunLog(self.archive).merged([run("c-a-0", "2026-12-17T10:00:00Z", "stopped_not_done")])
                return read_as(line)

            with patch.object(run_log.RunRecord, "from_json", side_effect=reading):
                read = self.log.runs
            expect(([kept.why_stopped for kept in read], [kept.why_stopped for kept in self.log.runs])).to(equal((["done"], ["stopped_not_done"])))

    with describe("whose last line was cut short as it was written"):
        with before.each:
            self.archive.mkdir(parents=True)
            whole = run("c-a-0", "2026-12-17T10:00:00Z").as_json()
            (self.archive / "runs.jsonl").write_text(json.dumps(whole) + "\n" + '{"run_id": "c-a-', encoding="utf-8")

        with it("reads the whole lines before it"):
            expect([kept.run_id for kept in self.log.runs]).to(equal(["c-a-0"]))
        with it("records the next run after the whole lines, dropping the cut one"):
            self.log.recorded(run("c-a-1", "2026-12-17T11:00:00Z"))
            expect([kept.run_id for kept in self.log.runs]).to(equal(["c-a-0", "c-a-1"]))

    with describe("that kept an event"):
        with it("reads it back"):
            event = QueueEvent("2f5349326f11", "done", "2026-12-17T10:00:00Z", "Bolt")
            self.log.happened(event)
            expect(self.log.events).to(equal([event]))

    with describe("whose runs file cannot be read"):
        with before.each:
            self.archive.mkdir(parents=True)
            (self.archive / "runs.jsonl").write_text("{not json\n", encoding="utf-8")

        with it("refuses to be read, naming the file and line"):
            expect(lambda: self.log.runs).to(raise_error(RunLogUnreadable))
        with it("refuses a merge, rather than writing over it"):
            expect(lambda: self.log.merged([run("c-a-0", "2026-12-17T10:00:00Z")])).to(raise_error(RunLogUnreadable))
        with it("keeps a new run after it, leaving the line for a person to repair"):
            self.log.recorded(run("c-a-0", "2026-12-17T10:00:00Z"))
            expect((self.archive / "runs.jsonl").read_text(encoding="utf-8").splitlines()[0]).to(equal("{not json"))

    with describe("kept outside any checkout"):
        with it("joins runs to no commits"):
            outside = RunLog(Path(SPEC_FOLDERS.made()) / "queue-archive")
            expect(outside.commits_since("2026-12-17").guidance_at(datetime.now(timezone.utc))).to(equal(""))
