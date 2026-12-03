"""ChangedArtifact - a file or folder checked against the graph rules of each fidelity the session shows that declares it."""

from expects import be_true, equal, expect

from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.graph_build import BuildTask
from space.kanban.changed_artifact_examples import ONE_SUB_EPIC_MAP, README, STORY_MAP, checkout_flow_of, edit, reports_written, seed_checkout_flow

# Seed: the folder the story map sits in, as the Files app's file menu names it.
CONTEXT_FOLDER = ".context"
# Seed: a folder holding only files no fidelity declares.
DOCS_FOLDER = "docs"


class BuildsAsked:
    """The graph builds a session's graph is asked for, each run in this process whatever it asks, so the spec reads
    where each would run without starting a worker process."""

    def __init__(self, session) -> None:
        self.apart: list[bool] = []
        self.steps: list[str] = []
        build = session.graph.build
        in_process = build.run

        def run(task: BuildTask, state=None) -> None:
            self.apart.append(task.apart)
            self.steps.append(task.step.value)
            in_process(BuildTask(task.step, task.saves, task.checked, apart=False), state)

        build.run = run


class WholeHeld:
    """Each time a session's graph is asked to hold the whole working copy (``GraphReads.hold_whole``), counted, and
    then held as asked."""

    def __init__(self, session) -> None:
        self.times = 0
        reads = session.graph.reads
        holds = reads.hold_whole

        def hold_whole(apart: bool = False) -> None:
            self.times += 1
            holds(apart)

        reads.hold_whole = hold_whole


class RefreshesJoining:
    """Whether each refresh a session's graph carries out for a validate (``GraphReads.refreshed``) joins the refreshes
    of other checks waiting for the graph, recorded, and then carried out as asked."""

    def __init__(self, session) -> None:
        self.joins: list[bool] = []
        reads = session.graph.reads
        refreshes = reads.refreshed

        def refreshed(paths, checked, apart=False, joins=False) -> None:
            self.joins.append(joins)
            refreshes(paths, checked, apart, joins)

        reads.refreshed = refreshed


def story_map_of(session):
    """The story map fidelity the session shows."""
    return next(fidelity for fidelity in session.guidance.covered if fidelity.slug == "stories-story-map")


# The person's answer (2026-11-26): the Files app's file menu validates a file or a folder, through the same check the
# chat bar runs after an edit.
with description("ChangedArtifact") as self:
    with context("that names a folder holding a file a shown fidelity declares"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            self.checked = checkout_flow_of(self.project).check_changed_artifact(CONTEXT_FOLDER)

        with after.all:
            self.project.close()

        with it("should run that fidelity's graph rules on the folder"):
            expect(self.checked.checked).to(equal(["stories-story-map"]))

        with it("should save a report"):
            expect(len(reports_written(self.project))).to(equal(1))

    with context("that names a folder no shown fidelity declares a file in"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, f"{DOCS_FOLDER}/{README}", "# Shop" + chr(10))
            self.checked = checkout_flow_of(self.project).check_changed_artifact(DOCS_FOLDER)

        with after.all:
            self.project.close()

        with it("should check it with none"):
            expect(self.checked.checked).to(equal([]))

    # Defect #113: the check the chat bar runs after each edit built the whole working copy on the cdd server's own
    # thread, holding the interpreter for minutes, so every other chat's call timed out.
    with context("that a chat's call asks for"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            session = checkout_flow_of(self.project)
            self.builds = BuildsAsked(session)
            chat_call = ToolCall({"path": CONTEXT_FOLDER}, self.project.root, ToolRequest(answers_a_chat=True))
            self.checked = session.check_changed_artifact(CONTEXT_FOLDER, call=chat_call)

        with after.all:
            self.project.close()

        with it("should run that fidelity's graph rules on the folder"):
            expect(self.checked.checked).to(equal(["stories-story-map"]))

        with it("should build the graph in a worker process, never on the server's thread"):
            expect(bool(self.builds.apart) and all(self.builds.apart)).to(be_true)

        with context("that is followed by the next edit's check"):
            with before.all:
                self.steps_before = len(self.builds.steps)
                edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP + chr(10))
                checkout_flow_of(self.project).check_changed_artifact(STORY_MAP, call=ToolCall({"path": STORY_MAP}, self.project.root, ToolRequest(answers_a_chat=True)))

            with it("should take the whole working copy the first check read, refreshing only the edited file"):
                expect(self.builds.steps[self.steps_before:]).to(equal(["refresh"]))

    # Defect #117: the check after each edit held the session's graph over the whole working copy before refreshing the
    # edited file, so on a session rooted at a large checkout every later edit's check queued for minutes behind that load.
    with context("that checks one edited file"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            self.session = checkout_flow_of(self.project)
            self.whole = WholeHeld(self.session)
            self.refreshes = RefreshesJoining(self.session)
            self.checked = self.session.check_changed_artifact(STORY_MAP)

        with after.all:
            self.project.close()

        with it("should run that fidelity's graph rules on the file"):
            expect(self.checked.checked).to(equal(["stories-story-map"]))

        with it("should never read the whole working copy, refreshing only the edited file"):
            expect(self.whole.times).to(equal(0))

        # Defect #129: a burst of edits queued one refresh for each behind the graph's lock.
        with it("should join the refreshes of other after-edit checks waiting for the graph"):
            expect(self.refreshes.joins).to(equal([True]))

        with context("that is followed by an explicit validate of the same file"):
            with before.all:
                story_map_of(self.session).actions.validate(paths=[STORY_MAP])

            with it("should hold the whole working copy, as a validate compares the file with every other"):
                expect(self.whole.times).to(equal(1))

            with it("should refresh the file alone, joining no after-edit check's refresh"):
                expect(self.refreshes.joins[-1]).to(equal(False))

        with context("that is followed by an explicit validate that judges all"):
            with before.all:
                self.times_before = self.whole.times
                story_map_of(self.session).actions.validate(paths=[STORY_MAP], judge_all=True)

            with it("should hold the whole working copy"):
                expect(self.whole.times - self.times_before).to(equal(1))
