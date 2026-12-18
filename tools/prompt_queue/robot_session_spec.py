from pathlib import Path

from mamba import after, before, context, describe, it
from expects import be_none, equal, expect, raise_error

from harness.installation.data_class import data_of
from space.kanban.ticket_checkout import UnknownLeavingStepError
from tools.prompt_queue.prompt_queue import Queue, RobotSession, RobotSessionNotFound
from space.session.spec_support.spec_folders import SPEC_FOLDERS


# The session the person gave Bolt from its session list: a ticket opened on its own branch in its own worktree.
PAUSE_BUTTON = RobotSession(session="pause-button", session_file=".sessions/pause-button/session.json", branch="pause-button", worktree="C:/dev/repo-pause-button")


class NoSessionCall:
    """A call whose project holds no session of the session.json it is asked for."""

    def session_named(self, session_file: str) -> None:
        return None


with describe("a robot's session"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made())
        self.queue = Queue("chat-1", self.folder / "prompt-queue.json")
        self.queue.new_bot("Bolt", "Robot controls", [{"text": "Add the pause button", "title": "Add the pause button", "steps": ["Write the code", "[human review] Look at the pause button"]}])

    with after.each:
        self.made.remove()

    with it("is off for a chat that never chose session per robot"):
        expect(self.queue.is_session_per_robot).to(equal(False))

    with it("holds no session for a robot nobody gave one"):
        expect(self.queue.bot("Bolt").session).to(be_none)

    with context("that the person switches session per robot on"):
        with it("offers every step of closing a ticket, only delete the worktree chosen at first"):
            expect(self.queue.close_choices_of_robots()).to(equal({"choices": ["handoff", "commit", "push", "merge", "delete_branch", "delete_worktree"], "chosen": ["delete_worktree"]}))

        with it("keeps the close choices chosen for every robot, in the order closing offers them"):
            self.queue.switch_session_per_robot_on(["merge", "handoff", "push", "commit"])
            expect(self.queue.robot_close_choices).to(equal(["handoff", "commit", "push", "merge"]))

        with it("is on once switched on"):
            self.queue.switch_session_per_robot_on(["delete_worktree"])
            expect(self.queue.is_session_per_robot).to(equal(True))

        with it("refuses a step closing a ticket does not take, keeping nothing"):
            expect(lambda: self.queue.switch_session_per_robot_on(["handoff", "squash"])).to(raise_error(UnknownLeavingStepError))
            expect(self.queue.is_session_per_robot).to(equal(False))

        with it("keeps the close choices when switched off again, so switching on finds them"):
            self.queue.switch_session_per_robot_on(["handoff", "merge"])
            self.queue.switch_session_per_robot_off()
            expect((self.queue.is_session_per_robot, self.queue.robot_close_choices)).to(equal((False, ["handoff", "merge"])))

    with context("with session per robot on"):
        with before.each:
            self.queue.switch_session_per_robot_on(["handoff", "commit", "push", "merge"])

        with it("starts no robot that has no session, listing it as without one"):
            handed = self.queue.hand_out({})
            expect((handed["cards"], handed["without_session"])).to(equal(([], ["Bolt"])))

        with context("that the robot is given a session"):
            with before.each:
                self.answer = self.queue.open_robot_session("bolt", PAUSE_BUTTON)

            with it("answers only that it worked"):
                expect(self.answer).to(equal({"ok": True}))

            with it("keeps the session by the robot's name as the queue first spelled it"):
                expect(self.queue.robot_sessions).to(equal({"Bolt": PAUSE_BUTTON}))

            with it("brings each robot's session in the queue's answer, so the band names it on the robot's line"):
                expect(data_of(self.queue)["robot_sessions"]).to(equal({"Bolt": dict(PAUSE_BUTTON)}))

            with it("hands the robot its card with its session, branch and worktree, the folder its sub-agent starts in"):
                card = self.queue.hand_out({})["cards"][0]
                expect((card["bot"], card["session"], card["branch"], card["worktree"])).to(equal(("Bolt", "pause-button", "pause-button", "C:/dev/repo-pause-button")))

            with it("keeps the session open while the robot's last card waits on the person's review"):
                card = self.queue.bot("Bolt").items[0]
                self.queue.change(card.id, lambda item: item._change_steps(lambda steps: steps.done(1)))
                expect((self.queue.bot("Bolt").is_session_done, self.queue.closing_sessions)).to(equal((False, [])))

            with it("names the session for closing, with the close choices, once the person accepted the last review"):
                card = self.queue.bot("Bolt").items[0]
                self.queue.change(card.id, lambda item: item._change_steps(lambda steps: steps.done(1)))
                self.queue.bot("Bolt").accept_reviews()
                expect(self.queue.closing_sessions).to(equal([{"robot": "Bolt", "session": "pause-button", "leaving": ["handoff", "commit", "push", "merge"]}]))

            with it("has no session once it left it"):
                self.queue.bot("Bolt").leave_session()
                expect(self.queue.robot_sessions).to(equal({}))

            with it("keeps the session under the robot's new name when it is renamed"):
                self.queue.bot("Bolt").rename("Bolty")
                expect(self.queue.robot_sessions).to(equal({"Bolty": PAUSE_BUTTON}))

            with it("takes the session off when the robot is removed"):
                self.queue.bot("Bolt").remove()
                expect(self.queue.robot_sessions).to(equal({}))

    with it("hands a robot its card with no session while session per robot is off"):
        self.queue.open_robot_session("Bolt", PAUSE_BUTTON)
        card = self.queue.hand_out({})["cards"][0]
        expect(sorted(card)).to(equal(["bot", "id", "other_cards", "strategy", "strategy_file", "strategy_not_found", "text"]))

    with it("refuses a session the call cannot find, giving the robot none"):
        expect(lambda: self.queue.bot("Bolt").open_session(".sessions/gone/session.json", call=NoSessionCall())).to(raise_error(RobotSessionNotFound))
        expect(self.queue.robot_sessions).to(equal({}))
