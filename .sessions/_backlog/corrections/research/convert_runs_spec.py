import sys
from pathlib import Path

from expects import equal, expect
from mamba import describe, it

sys.path.insert(0, str(Path(__file__).parent))
from convert_runs import is_guidance, seconds_split, session_of, why_stopped  # noqa: E402


def entry(stamp: str) -> dict:
    return {"timestamp": stamp}


with describe("a run converted from a transcript"):
    with describe("the session it worked in"):
        with it("is main for the main checkout"):
            expect(session_of(r"C:\dev\abd-context-driven-delivery")).to(equal("main"))
        with it("is the ticket a worktree is named for"):
            expect(session_of(r"C:\dev\abd-cdd-graph-ui")).to(equal("graph-ui"))
        with it("is the checkout's for a folder below it, such as a robot's own worktree"):
            expect(session_of(r"C:\dev\abd-cdd-graph-fixes\.claude\worktrees\agent-1\app")).to(equal("graph-fixes"))
        with it("is unknown outside any checkout"):
            expect(session_of(r"C:\Users\someone")).to(equal("unknown"))

    with describe("its seconds"):
        with it("count a gap of five minutes or less as working"):
            expect(seconds_split([entry("2026-12-01T10:00:00Z"), entry("2026-12-01T10:04:00Z")])).to(equal((240, 0)))
        with it("count a longer gap as waiting"):
            expect(seconds_split([entry("2026-12-01T10:00:00Z"), entry("2026-12-01T10:10:00Z")])).to(equal((0, 600)))

    with describe("why it stopped"):
        with it("is the queue's own record where it kept one"):
            expect(why_stopped("robot", "done", [], True, False)).to(equal(("done", "robot-runs")))
        with it("is interrupted when the person interrupted it"):
            expect(why_stopped("lead", "", [], True, True)).to(equal(("interrupted", "transcript")))
        with it("is done when the run called item.done"):
            expect(why_stopped("robot", "", [("mcp__cdd__item_done", [], "")], True, False)).to(equal(("done", "transcript")))
        with it("is ran out when the transcript ends mid-work"):
            expect(why_stopped("robot", "", [], False, False)).to(equal(("ran_out", "transcript")))
        with it("is unknown for a robot run with no hard signal, never guessed"):
            expect(why_stopped("robot", "", [], True, False)).to(equal(("unknown", "")))
        with it("is turn ended for a lead turn with nothing stronger"):
            expect(why_stopped("lead", "", [], True, False)).to(equal(("turn_ended", "transcript")))

    with describe("the guidance a commit changed"):
        with it("counts a practice's markdown"):
            expect(is_guidance("cdd_guidance/practices/ux/ux.md")).to(equal(True))
        with it("counts a robot brief"):
            expect(is_guidance(".cdd/robot-brief.md")).to(equal(True))
        with it("leaves out the code under cdd_guidance"):
            expect(is_guidance("cdd_guidance/practices/ux/ux.py")).to(equal(False))

    with describe("the cards it names"):
        with it("finds a card id standing alone"):
            from convert_runs import CARD
            expect(CARD.findall("card [2f5349326f11]")).to(equal(["2f5349326f11"]))
        with it("leaves out the last part of a chat id"):
            from convert_runs import CARD
            expect(CARD.findall("chat 0a80d446-fe48-41ab-a04f-1c2fc4eb4354")).to(equal([]))

    with describe("a review of a card's commits"):
        with it("is a review, not the card worked again"):
            from convert_runs import is_review
            expect(is_review("Graph", "Review the commits of card [741197a3e3a9] on branch graph-fixes")).to(equal(True))
        with it("is any run of a robot named as a judge"):
            from convert_runs import is_review
            expect(is_review("Judge 1", "Card [f88d4208485f]: read the commit")).to(equal(True))
        with it("leaves a robot working its card as a robot run"):
            from convert_runs import is_review
            expect(is_review("Graph", "Card [2f5349326f11]: Read the robot brief")).to(equal(False))
