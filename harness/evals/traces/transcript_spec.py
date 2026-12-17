from pathlib import Path

from expects import equal, expect
from mamba import before, describe, it

from harness.evals.traces.commits import CARD, is_guidance
from harness.evals.traces.spec_support.transcript_examples import TranscriptExamples
from harness.evals.traces.transcript import RunStarts, is_review, session_of
from space.session.spec_support.spec_folders import SPEC_FOLDERS

CHAT = "0a80d446-fe48-41ab-a04f-1c2fc4eb4354"
AGENT = "a1b2c3d4e5f6a7b8"
CARD_ID = "2f5349326f11"


def robot_transcript(self):
    self.folder = Path(SPEC_FOLDERS.made())
    self.examples = TranscriptExamples(self.folder, CHAT)
    self.reads = self.folder / ".sessions" / "graph-fixes" / "queue-archive" / "transcript-reads.json"
    self.robot = self.examples.robot(AGENT).said(f"Card [{CARD_ID}]: Add the pause button", origin="")
    return self.robot


def last_run(self):
    """The robot's last run, read as a cdd server reads it at a turn's end, from where the session's kept reads say the
    last read stopped; each call is a fresh RunStarts, as after a restart."""
    return RunStarts(self.reads).last_run(self.examples.transcripts.of_robot(CHAT, AGENT))


def blanked_so_far(path: Path) -> None:
    """Write spaces over every line of the transcript so far, keeping its length, so a reader that starts over from the
    beginning finds none of the runs those lines held."""
    lines = path.read_bytes().split(b"\n")
    path.write_bytes(b"\n".join(b" " * len(line) for line in lines))


with describe("a run read from a transcript"):
    with describe("the session it worked in"):
        with it("is main for the main checkout"):
            expect(session_of(r"C:\dev\abd-context-driven-delivery")).to(equal("main"))
        with it("is the ticket a worktree is named for"):
            expect(session_of(r"C:\dev\abd-cdd-graph-ui")).to(equal("graph-ui"))
        with it("is the checkout's for a folder below it, such as a robot's own worktree"):
            expect(session_of(r"C:\dev\abd-cdd-graph-fixes\.claude\worktrees\agent-1\app")).to(equal("graph-fixes"))
        with it("is unknown outside any checkout"):
            expect(session_of(r"C:\Users\someone")).to(equal("unknown"))

    with describe("a robot's transcript"):
        with before.each:
            robot_transcript(self)

        with describe("that one message started"):
            with it("holds one run"):
                self.robot.called("Read", {"file_path": "pause.py"})
                expect([run.run_id for run in list(self.examples.transcripts.of_robot(CHAT, AGENT).runs())]).to(equal([f"{CHAT[:8]}-{AGENT[:8]}-0"]))

        with describe("that the lead sent a second message"):
            with it("starts a second run there, the one its last run answers"):
                self.robot.answered("Done.").said("The coordinator sent a message: go on", origin="")
                self.robot.called("Read", {"file_path": "pause.py"})
                expect(last_run(self).run_id).to(equal(f"{CHAT[:8]}-{AGENT[:8]}-1"))

        with describe("read for its last run, then written to again"):
            with it("reads on from where it stopped, numbering the new run after the others"):
                self.robot.answered("Done.")
                last_run(self)
                self.robot.said("The coordinator sent a message: go on", origin="").answered("Gone on.")
                expect((last_run(self).run_id, last_run(self).digest.final_report)).to(equal((f"{CHAT[:8]}-{AGENT[:8]}-1", "Gone on.")))

        with describe("read for its last run, then read again after a cdd server restart"):
            with before.each:
                self.robot.answered("Done.")
                last_run(self)
                blanked_so_far(self.examples.transcripts.of_robot(CHAT, AGENT).path)
                self.robot.said("The coordinator sent a message: go on", origin="").answered("Gone on.")

            with it("reads on from where the session's kept reads say it stopped, numbering the new run after the others"):
                expect(last_run(self).run_id).to(equal(f"{CHAT[:8]}-{AGENT[:8]}-1"))
            with it("keeps how far it read in the session's folder, never beside Claude Code's transcript"):
                last_run(self)
                kept_beside_transcript = [path.name for path in self.examples.transcripts.of_robot(CHAT, AGENT).path.parent.iterdir()]
                expect((self.reads.is_file(), kept_beside_transcript)).to(equal((True, [f"agent-{AGENT}.jsonl"])))

        with describe("whose seconds are counted"):
            with it("counts the gaps between its entries as working"):
                self.robot.called("Read", {"file_path": "pause.py"})
                expect(last_run(self).seconds).to(equal((2, 0)))

        with describe("whose run stopped"):
            with it("stopped as the queue kept it, where it kept it"):
                self.robot.answered("Done.")
                expect(last_run(self).why_stopped("robot", "done", "queue")).to(equal(("done", "queue")))
            with it("stopped done when the run called item.done"):
                self.robot.called("mcp__cdd__item_done", {"item": CARD_ID}).answered("Done.")
                expect(last_run(self).why_stopped("robot", "", "")).to(equal(("done", "transcript")))
            with it("ran out when the transcript ends mid-work"):
                self.robot.called("Read", {"file_path": "pause.py"})
                expect(last_run(self).why_stopped("robot", "", "")).to(equal(("ran_out", "transcript")))
            with it("is unknown with no hard signal, never guessed"):
                self.robot.answered("I stopped.")
                expect(last_run(self).why_stopped("robot", "", "")).to(equal(("unknown", "")))
            with it("was interrupted when the person interrupted it"):
                self.robot.called("Read", {"file_path": "pause.py"}).interrupted()
                expect(last_run(self).why_stopped("robot", "", "")).to(equal(("interrupted", "transcript")))

        with describe("whose queue calls name cards"):
            with it("knows each card they named"):
                self.robot.called("mcp__cdd__item-step_done", {"item": CARD_ID, "step": 1})
                expect(last_run(self).cards_called).to(equal({CARD_ID}))

    with describe("a lead's transcript"):
        with before.each:
            self.examples = TranscriptExamples(Path(SPEC_FOLDERS.made()), CHAT)

        with describe("whose turn named no card"):
            with it("stopped as its turn ended"):
                self.examples.lead().said("What is the pause button?").answered("A button.")
                lead_transcript = self.examples.transcripts.of_lead(CHAT)
                reads = Path(SPEC_FOLDERS.made()) / "transcript-reads.json"
                expect(RunStarts(reads).last_run(lead_transcript).why_stopped("lead", "", "")).to(equal(("turn_ended", "transcript")))

        with describe("that Claude Code noted something between the person's messages"):
            with it("keeps the note in the person's run"):
                lead = self.examples.lead().said("Fix the pause button")
                lead.said("<system-reminder>a file changed</system-reminder>", origin=None).answered("Fixed.")
                expect(len(list(self.examples.transcripts.of_lead(CHAT).runs()))).to(equal(1))

    with describe("a chat Claude Code keeps no transcript of"):
        with it("has no transcript"):
            examples = TranscriptExamples(Path(SPEC_FOLDERS.made()), CHAT)
            expect(examples.transcripts.of_lead(CHAT)).to(equal(None))

    with describe("the guidance a commit changed"):
        with it("counts a practice's markdown"):
            expect(is_guidance("cdd_guidance/practices/ux/ux.md")).to(equal(True))
        with it("counts a robot brief"):
            expect(is_guidance(".cdd/robot-brief.md")).to(equal(True))
        with it("leaves out the code under cdd_guidance"):
            expect(is_guidance("cdd_guidance/practices/ux/ux.py")).to(equal(False))

    with describe("the cards it names"):
        with it("finds a card id standing alone"):
            expect(CARD.findall("card [2f5349326f11]")).to(equal(["2f5349326f11"]))
        with it("leaves out the last part of a chat id"):
            expect(CARD.findall("chat 0a80d446-fe48-41ab-a04f-1c2fc4eb4354")).to(equal([]))

    with describe("a review of a card's commits"):
        with it("is a review, not the card worked again"):
            expect(is_review("Graph", "Review the commits of card [741197a3e3a9] on branch graph-fixes")).to(equal(True))
        with it("is any run of a robot named as a judge"):
            expect(is_review("Judge 1", "Card [f88d4208485f]: read the commit")).to(equal(True))
        with it("leaves a robot working its card as a robot run"):
            expect(is_review("Graph", "Card [2f5349326f11]: Read the robot brief")).to(equal(False))
