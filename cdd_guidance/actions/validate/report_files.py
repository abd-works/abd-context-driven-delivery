"""The report files one validate call saves in its session."""

from __future__ import annotations

import os
import shutil
import stat
import tempfile
import threading
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable

from harness.installation.context_config import CONTEXT_FOLDER
from space.repo.cdd_written import CHECKED_GRAPHS_FOLDER
from space.session.validation.validation_report import ValidationReport

if TYPE_CHECKING:
    from cdd_guidance.actions.validate.checked_fidelity import CheckedFidelity
    from space.session.session import Session


class _CheckedGraphsInUse:
    """The checked-graph folders the validate calls running in this process build or read, so a newer report saved
    beside them leaves them in place. A validate cut off by its server ending claims nothing in the next server, so its
    folder is dropped there with the other earlier ones."""

    def __init__(self) -> None:
        self._guard = threading.Lock()
        self._folders: set[Path] = set()

    def claim(self, folder: Path) -> None:
        with self._guard:
            self._folders.add(folder.resolve())

    def release(self, folder: Path) -> None:
        with self._guard:
            self._folders.discard(folder.resolve())

    def holds(self, folder: Path) -> bool:
        with self._guard:
            return folder.resolve() in self._folders


CHECKED_GRAPHS_IN_USE = _CheckedGraphsInUse()


class ReportFiles:
    """The report files a validate call claims in its session, one *ValidationReport* for each fidelity it checks.

    They are claimed when the call is made, before the graph is built, so the graph the call checks can be built for
    its judge, and the report's violations, with the nodes they were found on, saved beside it for as long as the
    report is kept. The call claims its graph's folder from when it names where the graph is written until it is
    released, so a validate of the same fidelity that saves a newer report meanwhile leaves the folder in place."""

    def __init__(self, session: Session, checked: list[CheckedFidelity]) -> None:
        self._session = session
        self._reports: list[ValidationReport] = [fidelity.report for fidelity in checked]

    def graph_file(self) -> Path:
        """Where the whole graph the call builds is written, for its judge to read: a file of its first report's own in
        the session's checked graphs, else a file of its own in the session, for a validate that saves no report."""
        folder = Path(self._session.work_folder)
        if self._reports:
            graph = self._reports[0].checked_graph
            graph.parent.mkdir(parents=True, exist_ok=True)
            CHECKED_GRAPHS_IN_USE.claim(graph.parent)
            return graph
        folder.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=folder, prefix="edited-graph-", suffix=".json", delete=False) as file:
            return Path(file.name)

    def save(self, text: str) -> None:
        """Write text into each claimed report, so the board can link to it, and remove the whole graphs built for the
        earlier reports of its fidelity."""
        for report in self._reports:
            report.write(text)
            self._drop_older_checked_graphs(report)

    def drop_older(self) -> None:
        """Remove the earlier reports of each claimed report's fidelity but the one before it, once the session's
        violation history has recorded this call's runs and so folded in that one's judgment."""
        for report in self._reports:
            report.fidelity.session_output.validation_reports.drop_older(report)

    def release(self) -> None:
        """End this call's claim on its checked graph, once the call has saved its report or failed: the next newer
        report of its fidelity may drop it, as it drops every earlier one."""
        for report in self._reports:
            CHECKED_GRAPHS_IN_USE.release(report.checked_graph.parent)

    def where(self) -> str:
        """The saved reports, or the session's work folder when the call claimed none."""
        return ", ".join(str(report.file) for report in self._reports) if self._reports else str(Path(self._session.work_folder))

    @property
    def _checked_graphs(self) -> Path:
        return Path(self._session.work_folder) / CONTEXT_FOLDER / CHECKED_GRAPHS_FOLDER

    def _drop_older_checked_graphs(self, report: ValidationReport) -> None:
        """Remove the whole graphs built for the earlier reports of report's fidelity: their judges have judged them,
        and each runs to a hundred megabytes for a whole repository. A graph a validate still running in this process
        builds or reads stays, since that validate reads it back once its graph is built."""
        folders = self._checked_graphs.glob(f"{report.fidelity.slug}-*") if self._checked_graphs.is_dir() else []
        for folder in folders:
            # Each folder is named as the report it was built for, whose own file may be gone.
            earlier = folder.is_dir() and report.is_newer_than(ValidationReport(folder.with_suffix(".md"), report.fidelity))
            if earlier and not CHECKED_GRAPHS_IN_USE.holds(folder):
                shutil.rmtree(folder, onexc=self._writable_then_retried)

    def _writable_then_retried(self, remove: Callable[[str], Any], path: str, error: BaseException) -> None:
        """Delete path again once it may be written: Windows refuses to delete a file or folder marked read-only, and an
        earlier checked graph can carry that mark, which would fail the whole validate. A file or folder already gone,
        as when another validate removes the same checked graph, is nothing left to delete; any other failure is raised."""
        if isinstance(error, FileNotFoundError):
            return
        if not isinstance(error, PermissionError):
            raise error
        try:
            os.chmod(path, stat.S_IWRITE | stat.S_IREAD)
            remove(path)
        except FileNotFoundError:
            return
