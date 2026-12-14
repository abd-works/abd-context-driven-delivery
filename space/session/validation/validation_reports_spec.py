"""A session's validation reports folder as every fidelity of every ticket reads it on each board reading (#136): a
session that has been validated for weeks holds hundreds of reports, so the folder is listed once while nothing is added
to it, and a fidelity's latest report is found by reading from the newest back, never by opening every report."""

import logging
import os
import threading
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from expects import equal, expect
from mamba import after, before, context, description, it

from space.kanban.report import ReportFile
from space.session.validation import validation_report
from space.session.validation.validation_report import ValidationReports
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Older than the moment a folder's time is trusted from, so a listing kept for it is used again.
SETTLED_SECONDS = 60
SLUGS = ("stories-scenarios", "ddd-model")
REPORTS_PER_FIDELITY = 12


def _fidelity(folder: Path, slug: str) -> SimpleNamespace:
    """A fidelity whose session output keeps its reports in folder, as FidelitySessionOutput does."""
    fidelity = SimpleNamespace(slug=slug)
    fidelity.session_output = SimpleNamespace(validation_reports=ValidationReports(SimpleNamespace(reports_folder=folder, fidelity=fidelity)))
    return fidelity


def _report(folder: Path, slug: str, number: int, text: str = "# Graph rule validation\n") -> Path:
    """A finished report of slug, the numberth of the day; its saved graph beside it gives it its result."""
    file = folder / f"{slug}-20261204T{number:06d}.md"
    file.write_text(text, encoding="utf-8")
    file.with_suffix(".json").write_text("{}", encoding="utf-8")
    return file


def _settled(folder: Path) -> None:
    """Set the folder's time back, as a folder nobody has written to for a while is."""
    settled = folder.stat().st_mtime - SETTLED_SECONDS
    os.utime(folder, (settled, settled))


def _all_settled(folder: Path) -> None:
    """Set the time of the folder and every report and saved graph in it back, as files nobody has written to for a
    while are."""
    for file in folder.iterdir():
        settled = file.stat().st_mtime - SETTLED_SECONDS
        os.utime(file, (settled, settled))
    _settled(folder)


def _claimed_as_long_as(size: int) -> bytes:
    """A report Validate claimed and has not finished, of size bytes."""
    claimed = validation_report.UNFINISHED_HEADING.encode("utf-8")
    return (claimed + b"\n" * size)[:size]


def _opened_by(read) -> set[str]:
    """The names of the files read opened."""
    opened.clear()
    _while_patched(Path, "open", _opening(Path.open), read)
    return set(opened)


def _counted(name: str, real):
    """real, counting each call in counts[name]."""
    def counting(*args, **kwargs):
        counts[name] = counts.get(name, 0) + 1
        return real(*args, **kwargs)
    return counting


def _while_patched(owner, name: str, patched, run) -> None:
    """Run run with owner's name replaced by patched, then put it back."""
    patcher = mock.patch.object(owner, name, patched)
    patcher.start()
    try:
        run()
    finally:
        patcher.stop()


class _LoggedRecords(logging.Handler):
    """The messages the validation reports' module logs while a run runs."""

    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())

    def during(self, run) -> None:
        logger = logging.getLogger(validation_report.__name__)
        logger.addHandler(self)
        try:
            run()
        finally:
            logger.removeHandler(self)


counts: dict[str, int] = {}
opened: set[str] = set()


def _opening(real):
    """Path.open, noting each file opened in opened."""
    def opening(path, *args, **kwargs):
        opened.add(Path(path).name)
        return real(path, *args, **kwargs)
    return opening


with description("a session's validation reports folder holding many reports") as self:
    with before.each:
        counts.clear()
        opened.clear()
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made()) / "validation-reports"
        self.folder.mkdir()
        for slug in SLUGS:
            for number in range(1, REPORTS_PER_FIDELITY + 1):
                _report(self.folder, slug, number)
        _settled(self.folder)

    with after.each:
        self.made.remove()

    with context("that nothing is added to between readings"):
        with it("should list the folder once for every fidelity that reads it"):
            readings = lambda: [_fidelity(self.folder, slug).session_output.validation_reports.listed() for _ in range(3) for slug in SLUGS]
            _while_patched(validation_report.os, "scandir", _counted("scandir", os.scandir), readings)
            expect(counts.get("scandir", 0)).to(equal(1))

        with it("should list each fidelity's own reports alone, oldest first"):
            listed = _fidelity(self.folder, "ddd-model").session_output.validation_reports.listed()
            expect([report.name for report in listed][:2]).to(equal(["ddd-model-20261204T000001.md", "ddd-model-20261204T000002.md"]))

    with context("that a report is added to after it was listed"):
        with it("should list the added report"):
            reports = _fidelity(self.folder, "ddd-model").session_output.validation_reports
            reports.listed()
            added = reports.new()
            expect([report.file for report in reports.listed()][-1]).to(equal(added.file))

    with context("whose fidelity's newest report has its result"):
        with it("should open only the newest report file to find the fidelity's latest"):
            _while_patched(Path, "open", _opening(Path.open), lambda: ReportFile.from_fidelity(_fidelity(self.folder, "stories-scenarios")))
            expect(len(opened)).to(equal(1))

    with context("whose fidelity's newest reports have no result yet"):
        with before.each:
            for number in (REPORTS_PER_FIDELITY + 1, REPORTS_PER_FIDELITY + 2):
                _report(self.folder, "ddd-model", number).with_suffix(".json").unlink()

        with it("should answer the newest report that has its result"):
            latest = ReportFile.from_fidelity(_fidelity(self.folder, "ddd-model"))
            expect(latest.file.name).to(equal(f"ddd-model-20261204T{REPORTS_PER_FIDELITY:06d}.md"))

        with it("should open only the report files back to that one"):
            _while_patched(Path, "open", _opening(Path.open), lambda: ReportFile.from_fidelity(_fidelity(self.folder, "ddd-model")))
            expect(len(opened)).to(equal(3))

    # Every fidelity of every ticket asks for its latest report on each board reading, so a report is read again only
    # once its file changes (#189).
    with context("that nothing has changed in since a fidelity's latest report was found"):
        with before.each:
            for number in (REPORTS_PER_FIDELITY + 1, REPORTS_PER_FIDELITY + 2):
                _report(self.folder, "ddd-model", number).with_suffix(".json").unlink()
            _all_settled(self.folder)
            ReportFile.from_fidelity(_fidelity(self.folder, "ddd-model"))

        with it("should open no report file to find it again"):
            expect(_opened_by(lambda: ReportFile.from_fidelity(_fidelity(self.folder, "ddd-model")))).to(equal(set()))

        with context("that its newest report has since been given its result"):
            with before.each:
                newest = self.folder / f"ddd-model-20261204T{REPORTS_PER_FIDELITY + 2:06d}.md"
                newest.write_text("# Graph rule validation\n\nwith its result\n", encoding="utf-8")
                newest.with_suffix(".json").write_text("{}", encoding="utf-8")

            with it("should find that report"):
                latest = ReportFile.from_fidelity(_fidelity(self.folder, "ddd-model"))
                expect(latest.file.name).to(equal(f"ddd-model-20261204T{REPORTS_PER_FIDELITY + 2:06d}.md"))

    # A report removed is forgotten, so one written again under its name later, even with the time and size the first
    # had, is read again.
    with context("whose newest report was found finished, then removed and claimed again with the time and size it had"):
        with before.each:
            _all_settled(self.folder)
            self.newest = self.folder / f"stories-scenarios-20261204T{REPORTS_PER_FIDELITY:06d}.md"
            finished = self.newest.stat()
            ReportFile.from_fidelity(_fidelity(self.folder, "stories-scenarios"))
            self.newest.unlink()
            ReportFile.from_fidelity(_fidelity(self.folder, "stories-scenarios"))
            self.newest.write_bytes(_claimed_as_long_as(finished.st_size))
            os.utime(self.newest, ns=(finished.st_atime_ns, finished.st_mtime_ns))

        with it("should say its validate did not finish"):
            expect(ReportFile.from_fidelity(_fidelity(self.folder, "stories-scenarios")).is_finished).to(equal(False))

    # The same report can be named by two paths to one folder, such as one through its parent's ``..``, so a report
    # removed is forgotten by whichever path it was asked by.
    with context("whose newest report was asked by another path to the folder, then removed and claimed again with the time and size it had"):
        with before.each:
            _all_settled(self.folder)
            name = f"stories-scenarios-20261204T{REPORTS_PER_FIDELITY:06d}.md"
            self.asked = validation_report.ValidationReport(self.folder.parent / ".." / self.folder.parent.name / self.folder.name / name, SimpleNamespace(slug="stories-scenarios"))
            newest = self.folder / name
            finished = newest.stat()
            _ = self.asked.is_finished
            newest.unlink()
            validation_report.REPORTS_FOLDER_LISTINGS.names(self.folder)
            newest.write_bytes(_claimed_as_long_as(finished.st_size))
            os.utime(newest, ns=(finished.st_atime_ns, finished.st_mtime_ns))

        with it("should say its validate did not finish"):
            expect(self.asked.is_finished).to(equal(False))

    with context("whose fidelity's newest report was claimed and never finished"):
        with it("should answer that report, so the board says its validate did not finish"):
            claimed = _fidelity(self.folder, "ddd-model").session_output.validation_reports.new()
            expect(ReportFile.from_fidelity(_fidelity(self.folder, "ddd-model")).file).to(equal(claimed.file))

    # Every validate saves a report and nothing else removed one, so a session's folder grew past two gigabytes. Once
    # the violation history has recorded a run, which folds in the judgment of the run before it, only the saved report
    # and the one before it are read again: the board answers the latest, or the one before while the latest has no
    # result yet.
    with context("that a fidelity's newest report has been saved and recorded in the violation history"):
        with before.each:
            self.ddd = _fidelity(self.folder, "ddd-model")
            self.saved = validation_report.ValidationReport(self.folder / f"ddd-model-20261204T{REPORTS_PER_FIDELITY:06d}.md", self.ddd)
            self.kept = [f"ddd-model-20261204T{number:06d}.md" for number in (REPORTS_PER_FIDELITY - 1, REPORTS_PER_FIDELITY)]

        with it("should keep only that report and the one before it of its fidelity"):
            self.ddd.session_output.validation_reports.drop_older(self.saved)
            expect([report.name for report in self.ddd.session_output.validation_reports.listed()]).to(equal(self.kept))

        with it("should remove the violations saved beside each report it drops"):
            self.ddd.session_output.validation_reports.drop_older(self.saved)
            expect(sorted(file.name for file in self.folder.glob("ddd-model-*.json"))).to(equal([Path(name).with_suffix(".json").name for name in self.kept]))

        with it("should leave every report of another fidelity in place"):
            self.ddd.session_output.validation_reports.drop_older(self.saved)
            expect(len(_fidelity(self.folder, "stories-scenarios").session_output.validation_reports.listed())).to(equal(REPORTS_PER_FIDELITY))

        # On Windows another process reading a report holds it, and its removal fails: the validate has saved its result
        # by then, so the report is left for the next validate to remove instead of failing it.
        with context("with an older report another process holds open"):
            with before.each:
                self.locked = f"ddd-model-20261204T{1:06d}.md"
                self.logged = _LoggedRecords()
                real_unlink = Path.unlink

                def unlinking(path, *args, **kwargs):
                    if Path(path).name == self.locked:
                        raise PermissionError(13, "The process cannot access the file because it is being used by another process", str(path))
                    return real_unlink(path, *args, **kwargs)

                self.dropping = lambda: _while_patched(Path, "unlink", unlinking, lambda: self.ddd.session_output.validation_reports.drop_older(self.saved))

            with it("should leave the held report in place"):
                self.dropping()
                expect((self.folder / self.locked).is_file()).to(equal(True))

            with it("should still remove the violations saved beside the held report"):
                self.dropping()
                expect((self.folder / self.locked).with_suffix(".json").exists()).to(equal(False))

            with it("should still remove every other report it drops"):
                self.dropping()
                expect([report.name for report in self.ddd.session_output.validation_reports.listed()]).to(equal([self.locked, *self.kept]))

            with it("should log the report it could not remove, naming its file"):
                self.logged.during(self.dropping)
                expect(any(self.locked in message for message in self.logged.messages)).to(equal(True))

        # Another validate dropping the same report removes it between this one's refused removal and its retry.
        with context("with an older report another validate removes while it is being dropped"):
            with before.each:
                self.vanishing = f"ddd-model-20261204T{1:06d}.md"
                self.logged = _LoggedRecords()
                real_unlink = Path.unlink

                def unlinking(path, *args, **kwargs):
                    if Path(path).name == self.vanishing:
                        real_unlink(path)
                        raise PermissionError(13, "The process cannot access the file because it is being used by another process", str(path))
                    return real_unlink(path, *args, **kwargs)

                self.dropping = lambda: _while_patched(Path, "unlink", unlinking, lambda: self.ddd.session_output.validation_reports.drop_older(self.saved))

            with it("should log nothing, as the report is gone"):
                self.logged.during(self.dropping)
                expect(self.logged.messages).to(equal([]))

        with context("with an older report whose file is already gone"):
            with it("should drop it and log no warning"):
                gone = validation_report.ValidationReport(self.folder / "ddd-model-20261204T000001.md", self.ddd)
                gone.file.unlink()
                gone.saved_graph.unlink()
                logged = _LoggedRecords()
                logged.during(gone.remove)
                expect(logged.messages).to(equal([]))

        with context("with two older reports validates still running have claimed, beside finished ones"):
            with before.each:
                self.running = [f"ddd-model-20261204T{number:06d}_2.md" for number in (REPORTS_PER_FIDELITY - 3, REPORTS_PER_FIDELITY - 1)]
                for name in self.running:
                    (self.folder / name).write_bytes(_claimed_as_long_as(40))
                self.ddd.session_output.validation_reports.drop_older(self.saved)

            with it("should keep each report still running"):
                expect(all((self.folder / name).is_file() for name in self.running)).to(equal(True))

            with it("should keep the finished report before the saved one, not count a running one as it"):
                expect((self.folder / self.kept[0]).is_file()).to(equal(True))

            with it("should remove every other finished report older than that one"):
                finished = [report.name for report in self.ddd.session_output.validation_reports.listed() if report.is_finished]
                expect(finished).to(equal(self.kept))

        with context("with reports of a fidelity whose slug begins with this fidelity's"):
            with it("should leave them alone while dropping this fidelity's older reports"):
                longer = _fidelity(self.folder, "ddd-model-something")
                for number in range(1, 6):
                    _report(self.folder, "ddd-model-something", number)
                self.ddd.session_output.validation_reports.drop_older(self.saved)
                expect(len(longer.session_output.validation_reports.listed())).to(equal(5))

        with context("with a newer report a validate still running has claimed"):
            with it("should keep the newer report"):
                claimed = self.ddd.session_output.validation_reports.new()
                self.ddd.session_output.validation_reports.drop_older(self.saved)
                expect([report.name for report in self.ddd.session_output.validation_reports.listed()]).to(equal([*self.kept, claimed.name]))


# How long the board's other reading may take to ask about its report while the kept reports are looked through.
ASKING_SECONDS = 5


class _NamedWhileAnotherReadingAsks(Path):
    """A report's path whose name, read as the kept reports are looked through for the ones gone, first has another
    thread ask about a report, as the board's other readings do on the server's other threads (board.overview,
    2026-12-11: RuntimeError: dictionary changed size during iteration)."""

    asking: tuple[validation_report.ReportReadings, Path] | None = None

    @property
    def name(self) -> str:
        if self.asking is not None:
            readings, asked = self.asking
            self.asking = None
            reading = threading.Thread(target=readings.answer, args=(asked, "is_finished", lambda: True))
            reading.start()
            reading.join(timeout=ASKING_SECONDS)
        return super().name


with description("the report readings kept for the board, while another reading asks about a report as the removed ones are forgotten") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made())
        self.readings = validation_report.ReportReadings()
        self.removed = _NamedWhileAnotherReadingAsks(_report(self.folder, "stories-scenarios", 1))
        self.readings.answer(self.removed, "is_finished", lambda: True)
        self.asked = _report(self.folder, "stories-scenarios", 2)
        _all_settled(self.folder)
        self.removed.asking = (self.readings, self.asked)
        self.removed.unlink()
        self.forgetting = lambda: self.readings.forget_gone(self.folder, [self.asked.name])

    with after.each:
        self.made.remove()

    with it("should forget the removed report without failing"):
        self.forgetting()
        expect(self.readings.answer(self.removed, "is_finished", lambda: True)).to(equal(False))

    with it("should keep the answer the other reading was given"):
        self.forgetting()
        expect(self.readings.answer(self.asked, "is_finished", lambda: False)).to(equal(True))
