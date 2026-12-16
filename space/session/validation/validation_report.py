"""A fidelity's validation reports in a session: each one markdown file, named with the fidelity's slug and the moment
it was made, with the graph its validation checked saved beside it."""

from __future__ import annotations

import logging
import os
import re
import stat
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from harness.graph.location import Location
from harness.graph.saved_graph import GRAPH_FILE_NAME
from harness.installation.context_config import CONTEXT_FOLDER
from harness.graph.violation import FoundBy, FoundOn, Violation
from harness.process.file_settling import is_settled
from harness.process.file_swap import FileSwap
from harness.process.log_timestamp import REPORT_DATE_FORMAT, LogTimestamp
from space.repo.cdd_written import CHECKED_GRAPHS_FOLDER
from space.session.validation.validation_judgment import JUDGMENT_SECTION, ReportJudgment

if TYPE_CHECKING:
    from harness.guidance.guidance import FidelityGuidance
    from space.session.practices.practice_session_output import FidelitySessionOutput

logger = logging.getLogger(__name__)

# Where, in the session's work folder, the whole graph a validate builds is written for its judge to read: a graph of
# its own for each report, ignored by git as every saved graph is (``graph.json``), and only the latest of each fidelity
# kept.
# How many characters the moment a report's name ends with takes: ``20261116T075749``.
REPORT_STAMP_LENGTH = 15
# One graph hit as a saved report lists it under its rule's ``### `rule``` heading.
RULE_HEADING = re.compile(r"^### `(?P<rule>[^`]+)`\s*$")
HIT_LINE = re.compile(
    r"^- \[[X!i]\] \*\*\w+\*\* \*\*\[graph rule\]\*\* - "
    r"(?:\[(?P<file>[^\]]+)\]\((?P<target>[^)]*)\)|`(?P<plain>[^`]*)`): (?P<rest>.*)$"
)
# What a report holds from the moment Validate claims it until Validate writes its result over it. A validate cut off
# before it finishes, such as by its cdd server restarting, leaves the report saying so, never empty and read as clean.
UNFINISHED_HEADING = "# Validation not finished"
UNFINISHED_TEXT = (
    f"{UNFINISHED_HEADING}\n\nValidate started this report and has not saved its result: it is still running, or it was "
    "cut off before it finished, such as by its cdd server restarting. Validate again to get its result.\n"
)
_UNFINISHED_START = UNFINISHED_HEADING.encode("utf-8")
LINKED_LINE = re.compile(r"#L(?P<line>\d+)$")
SUBJECT = re.compile(r"^(?P<subject>\w+ `[^`]+`): (?P<message>.*)$")


class ValidationReport:
    """One validation report of a fidelity in a session: a markdown file named with the fidelity's slug and the moment it
    was made (``stories-story-map-20261116T075749.md``; a second report in the same second takes the next number,
    ``…T075749_2.md``), and the violations of the graph its validation checked, saved beside it under the same name.
    The name is written and read here alone."""

    def __init__(self, file: Path, fidelity: FidelityGuidance) -> None:
        self._file = file
        self._fidelity = fidelity

    @property
    def file(self) -> Path:
        return self._file

    @property
    def name(self) -> str:
        return self._file.name

    @property
    def fidelity(self) -> FidelityGuidance:
        return self._fidelity

    @property
    def made_at(self) -> LogTimestamp:
        """When the validation that saved the report started, from the moment its name ends with."""
        moment = datetime.strptime(self._stamp[:REPORT_STAMP_LENGTH], REPORT_DATE_FORMAT).replace(tzinfo=timezone.utc)
        return LogTimestamp(moment)

    def is_newer_than(self, other: ValidationReport) -> bool:
        """Whether this report was made after other, of any fidelity: by the moment, then the number, its name ends with."""
        return self._stamp > other._stamp

    @property
    def _stamp(self) -> str:
        """The moment the name ends with, and the number after it for a second report in one second, which sort by time."""
        return self._file.stem[len(self._fidelity.slug) + 1:]

    @property
    def saved_graph(self) -> Path:
        """Where the violations of the graph the validation checked are saved, beside the report."""
        return self._file.with_suffix(".json")

    @property
    def checked_graph(self) -> Path:
        """Where the whole graph the validation built is written for its judge to read: a file of the report's own in
        the checked graphs of the session's work folder, which holds the report's folder. Only the latest report of a
        fidelity keeps it."""
        return self._file.parent.parent / CONTEXT_FOLDER / CHECKED_GRAPHS_FOLDER / self._file.stem / GRAPH_FILE_NAME

    @property
    def text(self) -> str:
        return self._file.read_text(encoding="utf-8", errors="replace") if self._file.is_file() else ""

    def write(self, text: str) -> None:
        """Write text as the report whole: into a file beside it, then put in its place, so a validate cut off while
        writing leaves the report saying it has not finished rather than half a result."""
        FileSwap(self._file).write_text(text)

    def remove(self) -> None:
        """Delete the report and the violations saved beside it, each on its own. A file that cannot be deleted, as on
        Windows while another process reads it, is logged by name and left for the next validate to remove: the
        validate removing it has already saved its result, which a failure here would fail."""
        for file in (self._file, self.saved_graph):
            try:
                self._delete(file)
            except OSError as refused:
                logger.warning("validation report %s left in place, to be removed by the next validate: %s", file, refused)

    def _delete(self, file: Path) -> None:
        """Delete file; Windows refuses to delete a file marked read-only, so such a file is made writable and deleted
        again. A file another validate removed in between is gone, which is what was asked."""
        try:
            file.unlink(missing_ok=True)
        except PermissionError:
            try:
                os.chmod(file, stat.S_IWRITE | stat.S_IREAD)
            except FileNotFoundError:
                return
            file.unlink(missing_ok=True)

    @property
    def is_finished(self) -> bool:
        """Whether Validate wrote its result into the report. A report Validate claimed and never wrote its result into,
        because the validate is still running or was cut off, is not finished: it says so, or is empty, as Validate
        once claimed its reports. Only the start of the file is read, since a report can be large."""
        return REPORT_READINGS.answer(self._file, "is_finished", self._read_is_finished)

    def _read_is_finished(self) -> bool:
        with self._file.open("rb") as report:
            start = report.read(len(_UNFINISHED_START))
        return bool(start) and start != _UNFINISHED_START

    @property
    def has_result(self) -> bool:
        """Validate saves a report before the agent judges it, so one with no judgment and no saved graph has no result
        yet; nor has one Validate never finished."""
        return self.is_finished and (self.saved_graph.is_file() or self.is_judged)

    @property
    def is_judged(self) -> bool:
        """Whether the validating agent appended its judgment to the report; read once for each version of the file."""
        return self.is_finished and REPORT_READINGS.answer(self._file, "is_judged", self._read_is_judged)

    def _read_is_judged(self) -> bool:
        return JUDGMENT_SECTION.search(self.text) is not None

    @property
    def judgment(self) -> ReportJudgment:
        """The judgment the validating agent appended to the report; empty while it has none."""
        return ReportJudgment(self.text)

    @property
    def listed_hits(self) -> list[Violation]:
        """The graph hits the report's markdown lists, each under its rule's heading: ``- [X] **ERROR** **[graph rule]**
        - [file](target#Lnn): Kind `Name`: message``. Read only to rebuild a history from saved reports alone; a
        validation records the hits of the graph it checked."""
        hits: list[Violation] = []
        rule = ""
        for line in self.text.splitlines():
            heading = RULE_HEADING.match(line)
            rule = heading["rule"] if heading else rule
            listed = HIT_LINE.match(line)
            if listed:
                hits.append(self._listed_hit(rule, listed))
        return hits

    def _listed_hit(self, rule: str, listed: re.Match[str]) -> Violation:
        file = listed["file"] if listed["file"] is not None else listed["plain"]
        line = LINKED_LINE.search(listed["target"] or "")
        said = SUBJECT.match(listed["rest"])
        subject, message = (said["subject"], said["message"]) if said else ("", listed["rest"])
        return Violation(FoundBy(rule, "", FoundOn("", subject)), message, Location(file, int(line["line"]) if line else None))


class ReportsFolderListings:
    """The report names in each session's reports folder, listed once and kept until a report is added or removed.
    Every fidelity of every ticket on the board asks for its reports on each reading, and a session validated for
    weeks holds hundreds, so listing the folder for each of them held the server's one interpreter (#136). Adding or
    removing a file changes the folder's modified time, so a kept listing is used only while that time is unchanged and
    old enough that a report written in the same moment cannot share it."""

    def __init__(self) -> None:
        self._kept: dict[Path, tuple[int, list[str]]] = {}

    def names(self, folder: Path) -> list[str]:
        """The names of the markdown reports in folder, sorted; none when folder is not there or is not a folder."""
        try:
            status = folder.stat()
        except FileNotFoundError:
            return []
        if not stat.S_ISDIR(status.st_mode):
            return []
        kept = self._kept.get(folder)
        if kept and kept[0] == status.st_mtime_ns and is_settled(status.st_mtime_ns):
            return kept[1]
        with os.scandir(folder) as entries:
            names = sorted(entry.name for entry in entries if entry.name.endswith(".md"))
        self._kept[folder] = (status.st_mtime_ns, names)
        REPORT_READINGS.forget_gone(folder, names)
        return names


REPORTS_FOLDER_LISTINGS = ReportsFolderListings()


class ReportReadings:
    """What each report's file says that every fidelity of every ticket asks on each board reading: whether Validate
    finished it, and whether the agent's judgment is in it. A session validated for weeks holds hundreds of reports, and
    opening them on every reading held the server's one interpreter past a minute (#189), so each answer is kept for its
    file until the file's last-written time or size changes, and read again while the file is too recent for its time
    to show a second write."""

    def __init__(self) -> None:
        # For each report file, each question's answer with the time and size the file had when it was read.
        self._kept: dict[Path, dict[str, tuple[tuple[int, int], bool]]] = {}
        # Held for each change to what is kept and for each look through it, never while a file is read or a path
        # resolved: the board's readings run on the server's threads at once, and a look through the kept reports
        # while another reading kept one more failed with "dictionary changed size during iteration" (board.overview).
        self._changing = threading.Lock()

    def answer(self, file: Path, question: str, read: Callable[[], bool]) -> bool:
        """What read answers about file, asked as question, from what was kept while file is unchanged; false when file
        is not there, as a report Validate never claimed is neither finished nor judged, and what was kept for it is
        forgotten, so a report written later under its name is read."""
        try:
            status = file.stat()
        except FileNotFoundError:
            with self._changing:
                self._kept.pop(file, None)
            return False
        version = (status.st_mtime_ns, status.st_size)
        with self._changing:
            kept = self._kept.get(file, {}).get(question)
        if kept is not None and kept[0] == version and is_settled(status.st_mtime_ns):
            return kept[1]
        answer = read()
        with self._changing:
            self._kept.setdefault(file, {})[question] = (version, answer)
        return answer

    def forget_gone(self, folder: Path, names: list[str]) -> None:
        """Forget what was kept for each report in folder that is not among names, the reports the folder now lists, so
        a report removed holds nothing here, and one written later under its name is read. Folders are compared as
        resolved, since a report may have been asked by another path to the same folder."""
        listed = set(names)
        resolved = folder.resolve()
        with self._changing:
            kept = list(self._kept)
        gone = [file for file in kept if file.name not in listed and file.parent.resolve() == resolved]
        with self._changing:
            for file in gone:
                self._kept.pop(file, None)


REPORT_READINGS = ReportReadings()


class ValidationReports:
    """One fidelity's validation reports in a session."""

    def __init__(self, output: FidelitySessionOutput) -> None:
        self._output = output

    def listed(self) -> list[ValidationReport]:
        """This fidelity's validation reports in the session, oldest first: report names end with their moment, which
        sorts by time. The folder is listed once for every fidelity that reads it until a report is added."""
        folder = self._output.reports_folder
        fidelity = self._output.fidelity
        own = re.compile(rf"^{re.escape(fidelity.slug)}-\d{{8}}T")
        return [ValidationReport(folder / name, fidelity) for name in REPORTS_FOLDER_LISTINGS.names(folder) if own.match(name)]

    def drop_older(self, saved: ValidationReport) -> None:
        """Remove every report of this fidelity made before the one before saved, each with the violations saved beside
        it. Every validate saves a report, and a session validated for weeks held over a thousand, two gigabytes.
        Called once the session's violation history has recorded saved's run, which folds in the judgment of the run
        before it, so the history keeps what each report found and judged; only saved and the one before it are read
        again, as the board answers the latest report, or the one before while the latest has no result yet. A report
        newer than saved, and a report no validate has finished, which one still running holds, is left in place and not
        counted as the one before saved, so the finished report kept for comparison is never one removed."""
        earlier = [report for report in self.listed() if saved.is_newer_than(report) and report.is_finished]
        for report in earlier[:-1]:
            report.remove()

    def new(self) -> ValidationReport:
        """A report of this fidelity made now, its file created under a name no other call holds and saying its validate
        has not finished until Validate writes its result: a call in the same second as another takes the next number
        (``…T034343_2.md``), so the moment stays where it is read and the names still sort by time."""
        folder = self._output.reports_folder
        folder.mkdir(parents=True, exist_ok=True)
        dated = folder / f"{self._output.fidelity.slug}-{datetime.now(timezone.utc).strftime(REPORT_DATE_FORMAT)}.md"
        path, number = dated, 1
        while not self._created(path):
            number += 1
            path = dated.with_name(f"{dated.stem}_{number}{dated.suffix}")
        return ValidationReport(path, self._output.fidelity)

    def _created(self, path: Path) -> bool:
        """Create path saying its validate has not finished; false when another call already holds that name."""
        try:
            with path.open("x", encoding="utf-8") as claimed:
                claimed.write(UNFINISHED_TEXT)
        except FileExistsError:
            return False
        return True
