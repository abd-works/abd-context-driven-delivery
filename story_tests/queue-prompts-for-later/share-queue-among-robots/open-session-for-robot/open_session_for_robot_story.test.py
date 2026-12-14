from __future__ import annotations

from pathlib import Path

from expects import be_none, equal, expect

from tools.prompt_queue.prompt_queue import QUEUE_FILE, Queue, RobotSession
from story_test import and_, given, scenario, story, then, when
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Epic: Queue Prompts For Later
# Sub-epic: Share Queue Among Robots
# Map: ../../../../.context/story-map.md#s-person----open-session-for-robot
# Scenarios: open_session_for_robot_story.test.md
# Requested 2026-12-11 (card a739ba6b8d96). The domain tier: what the queue keeps and answers for a robot's session.
# What the person presses, the + on a robot's line opening the chat bar's own session list and the chat bar's close
# choices, is tested through the mods: tools/prompt_queue/hooks/register.test.tsx (the band) and
# harness/chat-ui/pane/hooks/chat-bar/robot-session.test.ts (the chat bar).

# Seed: the chat, its robot, the robot's card and its review.
CHAT = "chat-1"
BOLT = "Bolt"
ADD_THE_PAUSE_BUTTON = "Add the pause button"
WRITE_THE_CODE = "Write the code"
LOOK_AT_THE_PAUSE_BUTTON = "[human review] Look at the pause button"
# Interaction: the session the person gives Bolt, as ticket.activate opened it, on its own branch in its own worktree.
PAUSE_BUTTON = RobotSession(session="pause-button", session_file=".sessions/pause-button/session.json", branch="pause-button", worktree="C:/dev/repo-pause-button")
# Interaction: the close choices the person chooses as session per robot is switched on.
HANDOFF_COMMIT_PUSH_MERGE = ["handoff", "commit", "push", "merge"]


def queue_with_bolt() -> Queue:
    """CHAT's queue holding BOLT's card ADD_THE_PAUSE_BUTTON: write the code, then the person's review."""
    queue = Queue(CHAT, Path(SPEC_FOLDERS.made()) / QUEUE_FILE)
    queue.new_bot(BOLT, "Robot controls", [{"text": ADD_THE_PAUSE_BUTTON, "title": ADD_THE_PAUSE_BUTTON, "steps": [WRITE_THE_CODE, LOOK_AT_THE_PAUSE_BUTTON]}])
    return queue


def card_waits_on_review(queue: Queue) -> None:
    """BOLT has done WRITE_THE_CODE, the last of its work, and its card waits on LOOK_AT_THE_PAUSE_BUTTON."""
    card = queue.bot(BOLT).items[0]
    queue.change(card.id, lambda item: item._change_steps(lambda steps: steps.done(1)))


# Story: Open Session For Robot
# Actor: Person
with story("Open Session For Robot"):
    with scenario("A robot with no session does not start"):
        with given("session per robot is on, and Bolt has the card ++Add the pause button++ but no session"):
            self.queue = queue_with_bolt()
            self.queue.switch_session_per_robot_on(["delete_worktree"])
        with when("the Person starts Bolt, whether Bolt is new or paused"):
            # band play -> queue.hand_out -> Queue.hand_out(handed) -> Bot.session
            self.handed = self.queue.hand_out({})
        with then("Bolt does not start, and its line asks the Person to give it a session with its +"):
            expect((self.handed["cards"], self.handed["without_session"])).to(equal(([], [BOLT])))

    with scenario("The Person gives a robot a new session"):
        with given("Bolt's session list is open, with the folder ++tools/prompt_queue++ chosen beside the new session's name"):
            self.queue = queue_with_bolt()
        with when("the Person confirms"):
            # chat bar: ticket.create -> ticket.activate -> bot.open_session(session_path) -> Queue.open_robot_session
            self.queue.open_robot_session(BOLT, PAUSE_BUTTON)
        with then("++pause-button++ is open on its own branch in its own worktree, as ticket.activate opens it, and is Bolt's session"):
            expect(self.queue.bot(BOLT).session).to(equal(PAUSE_BUTTON))
        with and_("Bolt's line names ++pause-button++ and its branch"):
            expect(self.queue.robot_sessions[BOLT]["branch"]).to(equal("pause-button"))

    with scenario("A robot works in its session's worktree, under its roots"):
        with given("Bolt's session is ++pause-button++, whose Stories root the Person chose in the roots dialog as ++story_tests/queue-prompts-for-later++"):
            self.queue = queue_with_bolt()
            self.queue.switch_session_per_robot_on(["delete_worktree"])
            self.queue.open_robot_session(BOLT, PAUSE_BUTTON)
        with when("the Person starts Bolt"):
            self.card = self.queue.hand_out({})["cards"][0]
        with then("Bolt works ++Add the pause button++ in ++pause-button++'s worktree, on its branch"):
            expect((self.card["text"], self.card["worktree"], self.card["branch"])).to(equal((ADD_THE_PAUSE_BUTTON, PAUSE_BUTTON["worktree"], PAUSE_BUTTON["branch"])))
        with and_("Bolt writes its Stories under ++story_tests/queue-prompts-for-later++, and every other practice under its default root"):
            # The roots are the session's own, kept in its session.json; the robot names that session to every session tool.
            expect(self.card["session_file"]).to(equal(PAUSE_BUTTON["session_file"]))

    with scenario("The Person chooses how robots close their sessions when switching session per robot on"):
        with given("sub-agent mode is on, and session per robot is off"):
            self.queue = queue_with_bolt()
        with when("the Person switches session per robot on"):
            # chat bar's close choices <- queue.close_choices_of_robots
            self.offered = self.queue.close_choices_of_robots()
        with then("a dialog opens offering what closing a robot's session does, as the close dialog offers it: a handoff, commit, push, merge, delete the branch and delete the worktree, with only delete the worktree chosen"):
            expect(self.offered).to(equal({"choices": ["handoff", "commit", "push", "merge", "delete_branch", "delete_worktree"], "chosen": ["delete_worktree"]}))
        with when("the Person also chooses a handoff, commit, push and merge, unchooses delete the worktree, and confirms"):
            self.queue.switch_session_per_robot_on(HANDOFF_COMMIT_PUSH_MERGE)
        with then("session per robot is on, and every robot keeps those close choices"):
            expect((self.queue.is_session_per_robot, self.queue.robot_close_choices)).to(equal((True, HANDOFF_COMMIT_PUSH_MERGE)))

    with scenario("A robot closes its session after its work is reviewed"):
        with given("session per robot is on with the close choices a handoff, commit, push and merge"):
            self.queue = queue_with_bolt()
            self.queue.switch_session_per_robot_on(HANDOFF_COMMIT_PUSH_MERGE)
        with and_("Bolt's session is ++pause-button++, open in its own worktree"):
            self.queue.open_robot_session(BOLT, PAUSE_BUTTON)
        with and_("Bolt has done its last card in ++pause-button++, which waits on ++[human review] Look at the pause button++"):
            card_waits_on_review(self.queue)
        with when("the Person accepts that review"):
            self.queue.bot(BOLT).accept_reviews()
        with then("Bolt closes ++pause-button++ as ticket.close does with those choices, asking nothing: a handoff written, its work committed, pushed and merged into main"):
            # band -> ticket.close(ticket, leaving) for each Queue.closing_sessions -> bot.leave_session
            expect(self.queue.closing_sessions).to(equal([{"robot": BOLT, "session": "pause-button", "leaving": HANDOFF_COMMIT_PUSH_MERGE}]))
        with and_("Bolt has no session"):
            self.queue.bot(BOLT).leave_session()
            expect(self.queue.bot(BOLT).session).to(be_none)

    with scenario("A robot keeps its session while its work waits for review"):
        with given("session per robot is on, and Bolt has done its last card in ++pause-button++, which waits on ++[human review] Look at the pause button++"):
            self.queue = queue_with_bolt()
            self.queue.switch_session_per_robot_on(HANDOFF_COMMIT_PUSH_MERGE)
            self.queue.open_robot_session(BOLT, PAUSE_BUTTON)
            card_waits_on_review(self.queue)
        with when("the Person has not yet accepted that review"):
            self.closing = self.queue.closing_sessions
        with then("++pause-button++ stays open as Bolt's session, its branch and worktree as they were"):
            expect((self.closing, self.queue.bot(BOLT).session)).to(equal(([], PAUSE_BUTTON)))
