import json
from pathlib import Path

from expects import equal, expect
from mamba import before, describe, it

from harness.evals.traces.commits import Commits
from harness.evals.traces.converter import Converter, QueueOutcomes
from harness.evals.traces.run_log import RunLog
from harness.evals.traces.spec_support.transcript_examples import TranscriptExamples
from space.session.spec_support.spec_folders import SPEC_FOLDERS

CHAT = "0a80d446-fe48-41ab-a04f-1c2fc4eb4354"
AGENT = "a1b2c3d4e5f6a7b8"
CARD_ID = "2f5349326f11"


def converted(self) -> dict[str, int]:
    """Convert every transcript of the example chat and place the runs in the example sessions."""
    converter = Converter(Commits([]), QueueOutcomes(self.chats), {})
    for transcript in self.examples.transcripts.every("*"):
        converter.read(transcript)
    return converter.placed(self.sessions)


with describe("a converter of the runs transcripts still hold"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.examples = TranscriptExamples(self.folder, CHAT)
        self.sessions = self.folder / ".sessions"
        (self.sessions / "graph-fixes").mkdir(parents=True)
        self.chats = self.folder / "cdd-chats"
        self.chats.mkdir()
        self.robot = self.examples.robot(AGENT).said(f"You are robot **Bolt**. Card [{CARD_ID}]: Add the pause button", origin="")
        self.robot.called("Edit", {"file_path": "pause.py"}).answered("Done.")

    with describe("given a robot's run on a card"):
        with it("places it in the session of the folder it worked in"):
            expect(converted(self)).to(equal({"graph-fixes": 1}))
        with it("names the robot and the card"):
            converted(self)
            expect([(run.robot, run.cards) for run in RunLog(self.sessions / "graph-fixes" / "queue-archive").runs]).to(equal([("Bolt", [CARD_ID])]))

    with describe("that the queue kept the outcome of"):
        with it("stops the run as the queue kept it"):
            folder = self.chats / CHAT
            folder.mkdir()
            ended = self.examples.stamp()
            (folder / "robot-runs.jsonl").write_text(json.dumps({"robot": "Bolt", "card": CARD_ID, "outcome": "done", "at": ended}) + "\n", encoding="utf-8")
            converted(self)
            expect([(run.why_stopped, run.why_stopped_source) for run in RunLog(self.sessions / "graph-fixes" / "queue-archive").runs]).to(equal([("done", "robot-runs")]))

    with describe("converted twice"):
        with it("keeps each run once"):
            converted(self)
            converted(self)
            expect(len(RunLog(self.sessions / "graph-fixes" / "queue-archive").runs)).to(equal(1))

    with describe("whose lead turn named no card"):
        with it("places nothing for it"):
            self.examples.lead().said("What is the pause button?").answered("A button.")
            expect(converted(self)).to(equal({"graph-fixes": 1}))
