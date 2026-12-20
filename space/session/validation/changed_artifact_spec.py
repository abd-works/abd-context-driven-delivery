"""ChangedArtifact - a file or folder checked against the graph rules of each fidelity the session shows that declares it."""

import threading
import time
from unittest.mock import patch

from expects import be_above, be_below, be_empty, be_true, equal, expect, raise_error

from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.graph_build import BuildTask
from space.session.area_files import AreaFiles
from space.session.files.session_files import EmptyPathNamedError
from space.session.validation.changed_artifact import CHECKED_BY_WORKER, CHECKED_BY_WORKER_GONE
from space.session.session_filter import SessionFilter
from space.kanban.changed_artifact_examples import ONE_SUB_EPIC_MAP, README, STORY_MAP, checked_by_worker, checkout_flow_of, edit, reports_written, seed_checkout_flow, worker_done

# Seed: the folder the story map sits in, as the Files app's file menu names it.
CONTEXT_FOLDER = ".context"
# Seed: a folder holding only files no fidelity declares.
DOCS_FOLDER = "docs"


class BuildsAsked:
    """The graph builds a session's graph is asked for, each run in this process whatever it asks, so the spec reads
    what each asks without building a graph."""

    def __init__(self, session) -> None:
        self.steps: list[str] = []
        build = session.graph.build
        in_process = build.run

        def run(task: BuildTask, state=None) -> None:
            self.steps.append(task.step.value)
            in_process(task, state)

        build.run = run


class WholeHeld:
    """Each time a session's graph, opened by names, has its check asked (``WholeCheck.checked_at``), counted, and then
    answered as asked."""

    def __init__(self, session) -> None:
        self.times = 0
        self._count(session.graph.reads.whole_check, "checked_at")

    def _count(self, asked, name: str) -> None:
        answers = getattr(asked, name)

        def counted(*given, **named):
            self.times += 1
            return answers(*given, **named)

        setattr(asked, name, counted)


class RefreshesJoining:
    """Whether each refresh a session's graph carries out for a validate (``GraphReads.refreshed``) joins the refreshes
    of other checks waiting for the graph, recorded, and then carried out as asked."""

    def __init__(self, session) -> None:
        self.joins: list[bool] = []
        reads = session.graph.reads
        refreshes = reads.refreshed

        def refreshed(paths, checked, joins=False, practices=None, every_file=False) -> int:
            self.joins.append(joins)
            return refreshes(paths, checked, joins=joins, practices=practices)

        reads.refreshed = refreshed


class GraphChanging:
    """Another call changing the session's graph, as a refresh on another thread does: it holds the graph's changing lock
    from another thread until it is let go."""

    def __init__(self, session) -> None:
        self._held = threading.Event()
        self._let_go = threading.Event()
        self._thread = threading.Thread(target=self._hold, args=(session.graph.reads.changing,), daemon=True)
        self._thread.start()
        self._held.wait()

    def _hold(self, changing) -> None:
        with changing:
            self._held.set()
            self._let_go.wait()

    def let_go(self) -> None:
        self._let_go.set()
        self._thread.join()


class BuildHeldOpen:
    """A session's graph build that runs as long as a read of a large working copy does: each build, carried out
    in this process, starts and then waits until it is let go."""

    def __init__(self, session) -> None:
        self.started = threading.Event()
        self._let_go = threading.Event()
        build = session.graph.build
        in_process = build.run

        def run(task: BuildTask, state=None) -> None:
            self.started.set()
            self._let_go.wait(30.0)
            in_process(task, state)

        build.run = run

    def let_go(self) -> None:
        self._let_go.set()


class ChangingAfterFirstRefresh:
    """Another call that starts changing the session's graph once the check's first refresh is done, as the put-off
    checks' thread did between an after-edit check's two refreshes (defect #135): it takes the graph's changing lock
    from another thread when it can, and keeps it for seconds. The check's refreshes are carried out as asked."""

    def __init__(self, session, seconds: float) -> None:
        self._seconds = seconds
        self._started: threading.Thread | None = None
        # When the other call took the lock; never, until it does.
        self.took_at = float("inf")
        reads = session.graph.reads
        refreshes = reads.refreshed

        def refreshed(paths, checked, joins=False, practices=None, every_file=False) -> int:
            left = refreshes(paths, checked, joins=joins, practices=practices)
            if self._started is None:
                self._start(reads.changing)
            return left

        reads.refreshed = refreshed

    def _start(self, changing) -> None:
        held = threading.Event()
        self._started = threading.Thread(target=self._hold, args=(changing, held), daemon=True)
        self._started.start()
        # Long enough for the other call to take the lock when it is free.
        held.wait(0.2)

    def _hold(self, changing, held) -> None:
        with changing:
            self.took_at = time.monotonic()
            held.set()
            time.sleep(self._seconds)

    def let_go(self) -> None:
        if self._started is not None:
            self._started.join()


class StaleGraph:
    """A session's graph left stale by a refresh whose build failed, as a build that failed did (defect #135)."""

    def __init__(self, session, path: str) -> None:
        build = session.graph.build
        runs = build.run

        def fails(task: BuildTask, state=None) -> None:
            raise RuntimeError("the graph's build failed")

        build.run = fails
        try:
            session.graph.reads.refresh([path])
        except RuntimeError:
            pass
        finally:
            build.run = runs


def reports_once_checked(project, session, seconds: float = 120.0) -> int:
    """The reports written once the session's after-edit worker is done, or when seconds have passed."""
    worker_done(session, seconds)
    return len(reports_written(project))


def nodes_read_from(session, path: str) -> list:
    """The nodes the session's graph holds that were read from path, in every practice it holds."""
    return [node for practice in session.graph.practices.held.values() for node in practice.reading.in_graph.nodes() if node.source.file == path]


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
            self.checked = checked_by_worker(checkout_flow_of(self.project), CONTEXT_FOLDER)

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
            self.checked = checked_by_worker(checkout_flow_of(self.project), DOCS_FOLDER)

        with after.all:
            self.project.close()

        with it("should check it with none"):
            expect(self.checked.checked).to(equal([]))

    # The person (2026-12-14): once a session has areas, the check after an edit follows them; the file menu's Validate
    # runs on what the person names.
    with context("that none of the session's areas holds"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            self.session = checkout_flow_of(self.project)
            with patch.object(SessionFilter, "area_files", AreaFiles(["shop/cart.py"], [])):
                self.after_edit = checked_by_worker(self.session, STORY_MAP)
                self.reports_after_edit = len(reports_written(self.project))
                self.by_person = checked_by_worker(self.session, STORY_MAP, named_by_person=True)

        with after.all:
            self.project.close()

        with it("should check it with none after an edit, writing no report"):
            expect((self.after_edit.checked, self.reports_after_edit)).to(equal(([], 0)))

        with it("should still read the edit into the session's graph"):
            expect(nodes_read_from(self.session, STORY_MAP)).not_to(be_empty)

        with it("should check it when the person names it"):
            expect(self.by_person.checked).to(equal(["stories-story-map"]))

    # Defect #113: the check the chat bar runs after each edit built the whole working copy on the cdd server's own
    # thread, holding the interpreter for minutes, so every other chat's call timed out.
    with context("that a chat's call asks for"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            session = checkout_flow_of(self.project)
            self.builds = BuildsAsked(session)
            chat_call = ToolCall({"path": CONTEXT_FOLDER}, self.project.root, ToolRequest(answers_a_chat=True))
            self.checked = checked_by_worker(session, CONTEXT_FOLDER, call=chat_call)

        with after.all:
            self.project.close()

        with it("should run that fidelity's graph rules on the folder"):
            expect(self.checked.checked).to(equal(["stories-story-map"]))

        with context("that is followed by the next edit's check"):
            with before.all:
                self.steps_before = len(self.builds.steps)
                edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP + chr(10))
                checked_by_worker(checkout_flow_of(self.project), STORY_MAP, call=ToolCall({"path": STORY_MAP}, self.project.root, ToolRequest(answers_a_chat=True)))

            # One refresh reads the edit before its fidelities are decided; the validate checks what it left (Ripple-3).
            # The read runs no rule; its rules run after it, a step at a time (card 9eb5fa46b8a1).
            with it("should take the whole working copy the first check read, refreshing only the edited file"):
                expect(self.builds.steps[self.steps_before:]).to(equal(["refresh", "rules"]))

    # Defect #117: the check after each edit held the session's graph over the whole working copy before refreshing the
    # edited file, so on a session rooted at a large checkout every later edit's check queued for minutes behind that load.
    with context("that checks one edited file"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            self.session = checkout_flow_of(self.project)
            self.whole = WholeHeld(self.session)
            self.refreshes = RefreshesJoining(self.session)
            self.builds = BuildsAsked(self.session)
            self.checked = checked_by_worker(self.session, STORY_MAP)

        with after.all:
            self.project.close()

        with it("should run that fidelity's graph rules on the file"):
            expect(self.checked.checked).to(equal(["stories-story-map"]))

        with it("should never read the whole working copy, refreshing only the edited file"):
            expect(self.whole.times).to(equal(0))

        # Ripple-3 (card 4879c4ec5400): the validate refreshed the file the check had just read again, a second build
        # that costs as much as the first and grows with the graph.
        with it("should read the edited file into the graph once, its validate checking what that read left"):
            expect(self.builds.steps).to(equal(["refresh", "rules"]))

        # Defect #129: a burst of edits queued one refresh for each behind the graph's lock.
        # The refresh that reads the edit before its fidelities are decided joins as well as the validate's.
        with it("should join the refreshes of other after-edit checks waiting for the graph"):
            expect(self.refreshes.joins).to(equal([True, True]))

        with context("that is followed by an explicit validate of the same file"):
            with before.all:
                story_map_of(self.session).actions.validate(paths=[STORY_MAP])

            with it("should ask the whole working copy's graph, as a validate compares the file with every other"):
                expect(self.whole.times).to(equal(1))

            with it("should refresh the file alone, joining no after-edit check's refresh"):
                expect(self.refreshes.joins[-1]).to(equal(False))

        with context("that is followed by an explicit validate that judges all"):
            with before.all:
                self.times_before = self.whole.times
                story_map_of(self.session).actions.validate(paths=[STORY_MAP], judge_all=True)

            with it("should ask the whole working copy's graph"):
                expect(self.whole.times - self.times_before).to(equal(1))

    # Defect #121: with four robots editing at once, every after-edit check waited on the graph's changing lock behind
    # the refresh another check was running, each holding a server thread for over ten minutes. Card bdf717056bba: every
    # check now runs on the session's after-edit worker, so none holds a server thread or the call that asked for it.
    with context("that arrives while another call is changing the session's graph"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            session = checkout_flow_of(self.project)
            changing = GraphChanging(session)
            started = time.monotonic()
            self.checked = session.check_changed_artifact(STORY_MAP)
            self.seconds = time.monotonic() - started
            self.reports_while_changing = len(reports_written(self.project))
            changing.let_go()
            self.reports_after = reports_once_checked(self.project, session)

        with after.all:
            self.project.close()

        with it("should answer at once, never waiting for the graph"):
            expect(self.seconds).to(be_below(0.1))

        with it("should say the session's after-edit worker checks the file"):
            expect(self.checked.put_off).to(equal(CHECKED_BY_WORKER))

        with it("should check it with no fidelity yet"):
            expect(self.checked.checked).to(be_empty)

        with it("should save no report while the graph is changing"):
            expect(self.reports_while_changing).to(equal(0))

        with it("should check the file once the graph is changed, saving its report"):
            expect(self.reports_after).to(equal(1))

    # Issue #138: on the stable lane one after-edit check held the graph while its build ran, and three
    # more checks waited on the graph's lock (`GraphReads.changing`), each holding a server thread; board.overview
    # stalled 60 s beside them.
    with context("that arrives while another after-edit check's build is running"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            session = checkout_flow_of(self.project)
            build = BuildHeldOpen(session)
            session.check_changed_artifact(STORY_MAP)
            build.started.wait(10.0)
            started = time.monotonic()
            self.checked = session.check_changed_artifact(STORY_MAP)
            self.seconds = time.monotonic() - started
            build.let_go()
            self.reports_after = reports_once_checked(self.project, session)

        with after.all:
            self.project.close()

        with it("should answer within its budget, never waiting on the running build"):
            expect(self.seconds).to(be_below(0.1))

        with it("should say the session's after-edit worker checks the file"):
            expect(self.checked.put_off).to(equal(CHECKED_BY_WORKER))

        with it("should check the file once the running build ends, both checks saving their reports"):
            expect(self.reports_after).to(equal(2))

    # The person, 2026-12-20: a chat's run of edits is checked once the run is done, not after every small edit.
    with context("of a file edited three times while the worker runs another check"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            session = checkout_flow_of(self.project)
            build = BuildHeldOpen(session)
            session.check_changed_artifact(CONTEXT_FOLDER)
            build.started.wait(10.0)
            self.builds = BuildsAsked(session)
            for _ in range(3):
                session.check_changed_artifact(STORY_MAP)
            build.let_go()
            worker_done(session)

        with after.all:
            self.project.close()

        with it("should check it once, once the check before it is done"):
            expect(self.builds.steps.count("refresh")).to(equal(1))

    # Defect #135: an after-edit check passed the put-off gate, then waited over ten minutes on the graph's lock, which
    # the put-off checks' thread took between the check's first refresh and its validate's refresh. Card 9eb5fa46b8a1
    # decided the other way for a call that waits for the graph: an edit goes ahead of after-edit checks, which every
    # edit otherwise waited out, about 24 s each on the cdd server; the check then waits out one call, not ten minutes.
    with context("whose session's graph another call starts changing after the check's first refresh"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            session = checkout_flow_of(self.project)
            self.other_call = other_call = ChangingAfterFirstRefresh(session, seconds=0.05)
            self.checked = checked_by_worker(session, STORY_MAP)
            self.ended_at = time.monotonic()
            other_call.let_go()

        with after.all:
            self.project.close()

        with it("should let the other call take the graph before the check ends, as edits go ahead of after-edit checks"):
            expect(self.other_call.took_at).to(be_below(self.ended_at))

        with it("should run that fidelity's graph rules on the file"):
            expect(self.checked.checked).to(equal(["stories-story-map"]))

    # Defect #135: once a refresh failed, every after-edit check read the whole working copy again, for
    # many minutes, and a whole read that failed was started again by the next edit.
    with context("whose session's graph a failed refresh left stale"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            self.session = checkout_flow_of(self.project)
            StaleGraph(self.session, STORY_MAP)
            self.builds = BuildsAsked(self.session)
            self.checked = checked_by_worker(self.session, STORY_MAP)

        with after.all:
            self.project.close()

        with it("should refresh only the edited file, never reading the whole working copy"):
            expect(self.builds.steps).to(equal(["refresh", "rules"]))

        with it("should run that fidelity's graph rules on the file"):
            expect(self.checked.checked).to(equal(["stories-story-map"]))

        with it("should keep the graph stale, so the next whole read reads it again"):
            expect(self.session.graph.reads.stale_because is not None).to(be_true)

    # Ripple-4 (card 0cd461d3ecf9): the check of a file deleted since the graph read it answered at once, never
    # refreshing the graph, so the deleted file's nodes and every edge to them stayed, and the next check of a
    # neighbour reported violations at the deleted file's lines.
    with context("that names a file deleted since the session's graph read it"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            self.session = checkout_flow_of(self.project)
            checked_by_worker(self.session, STORY_MAP)
            self.read_before = len(nodes_read_from(self.session, STORY_MAP))
            (self.project.root / STORY_MAP).unlink()
            self.checked = checked_by_worker(self.session, STORY_MAP)

        with after.all:
            self.project.close()

        with it("should have read the file's nodes before it was deleted"):
            expect(self.read_before).to(be_above(0))

        with it("should check it with none"):
            expect(self.checked.checked).to(equal([]))

        with it("should drop the deleted file's nodes from the session's graph"):
            expect(nodes_read_from(self.session, STORY_MAP)).to(be_empty)

    with context("that follows the Files app's delete of a file the session's graph read"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            self.session = checkout_flow_of(self.project)
            checked_by_worker(self.session, STORY_MAP)
            self.session.delete_file(STORY_MAP)
            worker_done(self.session)

        with after.all:
            self.project.close()

        with it("should drop the deleted file's nodes from the session's graph"):
            expect(nodes_read_from(self.session, STORY_MAP)).to(be_empty)

    # Ripple-5 (card 7b5dc712c94f): while another call changed the session's graph, the check promised to check later a
    # path outside the roots, a path not there and an empty path; none was ever checked, and the empty one failed later
    # into session.err.
    with context("that arrives while another call is changing the session's graph, naming a path no check needs the graph for"):
        with before.all:
            self.project = seed_checkout_flow()
            edit(self.project, STORY_MAP, ONE_SUB_EPIC_MAP)
            self.session = checkout_flow_of(self.project)
            self.changing = GraphChanging(self.session)
            self.outside = self.session.check_changed_artifact("../notes.md")

        with after.all:
            self.changing.let_go()
            self.project.close()

        with it("should answer a path outside the session's roots at once, checked by none and put off for nothing"):
            expect((self.outside.checked, self.outside.put_off)).to(equal(([], "")))

        with it("should refuse an empty path at once"):
            expect(lambda: self.session.check_changed_artifact("")).to(raise_error(EmptyPathNamedError))

        with it("should say a path not there is dropped from the graph by the session's after-edit worker, not checked"):
            gone = self.session.check_changed_artifact("no/such/file.md")
            expect(gone.put_off).to(equal(CHECKED_BY_WORKER_GONE))
