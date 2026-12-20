"""ChangedArtifact - a file just edited in a session, checked against the graph rules of each fidelity the session shows
that declares it, with no explicit validate, so the chat bar's violation count follows every edit."""

from __future__ import annotations

import threading
from pathlib import Path
from typing import TYPE_CHECKING

from harness.installation.data_class import data_field
from space.repo.cdd_written import EDITED_GRAPH_FILE
from space.session.files.session_files import EmptyPathNamedError

# What a check answers: the session's after-edit worker runs it, once the checks before it are done (*AfterEditChecks*).
CHECKED_BY_WORKER = "the session's after-edit worker checks the file once the checks before it are done"
# What a check answers for a path not there, deleted or renamed.
CHECKED_BY_WORKER_GONE = "the path is not there, so the session's after-edit worker drops what the graph read from it once the checks before it are done"

if TYPE_CHECKING:
    from harness.agent_tools.tool_call import ToolCall
    from harness.guidance.guidance import FidelityGuidance
    from space.session.session import Session


class ChangedArtifact:
    """A file a person or an agent just changed in a session. Checking it runs Validate on it for each fidelity the
    session's guidance selection shows (``GuidanceSelection.covered``) whose practice the session works on and which
    declares the file, so the graph rules run on it as they would on an explicit validate: a report is saved beside the
    graph it checked and the session's log gets the validate line the board and the chat bar count violations from. A
    file no shown fidelity declares, or one outside the session's roots, is checked by none of them: nothing is there to
    check, so nothing is written. Nor is one none of the session's areas holds, once it has areas, unless the person named
    it, as the Files app's file menu does: the check after an edit follows the areas."""

    def __init__(self, session: Session, path: str, call: ToolCall | None = None, named_by_person: bool = False) -> None:
        self._session = session
        self._path = path
        self._named_by_person = named_by_person
        # The call that asked for the check, which says where the graph build each validate starts runs: in a worker
        # process for a call that answers a chat, so the cdd server keeps answering every other chat; none in process.
        self._call = call
        # The fidelities whose graph rules ran on the file, set by check.
        self._checked: list[FidelityGuidance] = []
        # Why the check was put off until the session's graph is changed, set by check; empty for a check that ran.
        self._put_off = ""

    @property
    @data_field
    def path(self) -> str:
        """The changed file or folder, as the edit or the Files app's file menu named it: from the project's root, or absolute."""
        return self._path

    @property
    @data_field
    def checked(self) -> list[str]:
        """The slug of each fidelity whose graph rules ran on the file, such as stories-story-map; none when no fidelity
        the session shows declares it."""
        return [fidelity.slug for fidelity in self._checked]

    @property
    @data_field
    def put_off(self) -> str:
        """Why the file is checked later, once the call changing the session's graph now is done; empty for a check
        that ran at once."""
        return self._put_off

    def check(self) -> ChangedArtifact:
        """Hand the check to the session's after-edit worker (*AfterEditChecks*) and answer at once: the refresh of the
        file, the graph rules of each fidelity that declares it and their report run on that one thread, never on the
        call's, so the chat bar's check after each edit holds no server thread and no call waits for it. What needs no
        graph is answered here: an empty path is refused, and a path outside the session's roots is checked by none."""
        path = self._in_roots()
        if path is None:
            return self
        self._session.after_edit_checks.add(self._path, self._call, self._named_by_person)
        self._put_off = CHECKED_BY_WORKER if path.exists() else CHECKED_BY_WORKER_GONE
        return self

    def check_now(self) -> ChangedArtifact:
        """Run the check, on the session's after-edit worker, waiting for the session's graph when another call is
        changing it. The edit may have made the file, so the session's file searches list the working copy again."""
        self._session.session_files.file_manager.search_again()
        declaring = self._declaring()
        for fidelity in declaring:
            fidelity.actions.validate(paths=[self._path], edited_only=True, call=self._call)
        self._checked = declaring
        return self

    def _declaring(self) -> list[FidelityGuidance]:
        """Each fidelity the session shows, of a practice it works on, that declares the file, or for a folder any file
        in it; none for a path outside the session's roots, one the session's areas do not hold that the person did not
        name, or one that is gone, which Validate would refuse. A path
        gone from under the roots, deleted or renamed, is still read again first, so the session's graph drops what it
        read from it, and every edge to it, as a fresh read would."""
        path = self._in_roots()
        if path is None:
            return []
        self._read_as_edited(path)
        if not path.exists():
            return []
        files = self._to_check(self._files_at(path))
        shown = self._session.guidance.covered
        return [fidelity for fidelity in shown if fidelity.session_output.is_enabled and any(fidelity.session_output.written.checks_after_edit(file) for file in files)]

    def _in_roots(self) -> Path | None:
        """The path checked, resolved, when it lies under the session's roots, there or gone; none outside them. An
        empty path is refused (*EmptyPathNamedError*): it names no file, though it would resolve to the project's root."""
        if not self._path.strip():
            raise EmptyPathNamedError(self._path)
        path = self._session.paths.path_named(self._path)
        return path if self._session.session_files.in_root(path) else None

    def _read_as_edited(self, path: Path) -> None:
        """Refresh the session's graph with the edited path before deciding which fidelities check it, so the fidelity
        the graph places it at is the one the edit made, not the one it was read at before: a spec whose examples
        gained bodies moves from behavior to development. The refresh joins those of the other after-edit checks
        waiting for the graph, as each check's validate does, so a burst of edits still costs one build each round."""
        named = self._session.session_files.written_from_root(path)
        self._session.graph.reads.refreshed([named], Path(self._session.work_folder) / EDITED_GRAPH_FILE, joins=True)

    def _to_check(self, files: list[Path]) -> list[Path]:
        """Those of files the session's areas hold, asked once the graph has read the edit, so a file that now holds a
        node of an area is in it; every one when the person named them."""
        if self._named_by_person:
            return files
        areas, from_top = self._session.filter.area_files, self._session.repo.path_from_top
        return [file for file in files if areas.holds(from_top(file))]

    def _files_at(self, path: Path) -> list[Path]:
        """The file path names, or every file in the folder it names."""
        return [path] if path.is_file() else [file for file in path.rglob("*") if file.is_file()]


class AfterEditChecks:
    """The after-edit checks of one session, which the session holds (``session.after_edit_checks``), run one after the
    other on one thread of its own, the session's after-edit worker, which runs while checks wait and ends when none
    does. Every path that arrives while a check runs waits for the next round, which checks each once however often it
    was edited meanwhile, so a chat's run of edits costs one check of each file once the run stops. A check that fails
    is logged in the session's log, with its trace in session.err, since no call is left to answer it."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._guard = threading.Lock()
        # Each path waiting, with the call that asked for its check last and whether the person named it in any.
        self._waiting: dict[str, tuple[ToolCall | None, bool]] = {}
        self._running = False
        # The check last run for each path (``last_of``).
        self._last: dict[str, ChangedArtifact] = {}

    @property
    def is_busy(self) -> bool:
        """Whether checks are waiting or running."""
        with self._guard:
            return self._running

    def add(self, path: str, call: ToolCall | None, named_by_person: bool = False) -> None:
        """Check path on the worker, starting it when it is not running."""
        with self._guard:
            _, was_named = self._waiting.get(path, (None, False))
            self._waiting[path] = (call, named_by_person or was_named)
            if self._running:
                return
            self._running = True
        threading.Thread(target=self._run, name="after-edit-checks", daemon=True).start()

    def last_of(self, path: str) -> ChangedArtifact | None:
        """The check the worker last ran for path, as it was named; none before one ran."""
        with self._guard:
            return self._last.get(path)

    def _run(self) -> None:
        """Check every path waiting, one after the other, until none waits."""
        while True:
            with self._guard:
                waiting, self._waiting = self._waiting, {}
                if not waiting:
                    self._running = False
                    return
            for path, (call, named) in waiting.items():
                self._check(path, call, named)

    def _check(self, path: str, call: ToolCall | None, named_by_person: bool) -> None:
        try:
            checked = ChangedArtifact(self._session, path, call, named_by_person).check_now()
        except Exception as failure:  # Logged with its trace: no call is left to raise it to.
            chat = call.request.chat if call is not None else None
            self._session.log.by(chat).failure(failure, tool="session.check_changed_artifact")
            return
        with self._guard:
            self._last[path] = checked
