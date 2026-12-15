"""BDD spec — the report files one validate call claims in its session, and the whole graph it builds beside them for
its judge: a newer report of a fidelity drops the checked graphs of its earlier reports, except the one a validate still
running in this process builds or reads. Reported 2026-12-13: an after-edit check's validate of clean-engineering-code
failed with FileNotFoundError on its own checked graph, which a validate of the same fidelity started three seconds
later had removed on saving its report."""

import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_true, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.actions.validate.report_files import ReportFiles
from space.repo.cdd_written import VALIDATION_REPORTS_FOLDER
from space.session.validation.validation_report import ValidationReport
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FIDELITY = SimpleNamespace(slug="clean-engineering-code")
_EARLIER = "20261213T123401"
_LATER = "20261213T123404"


class _Session:
    """A session's work folder, in a folder of its own, where validate calls claim their reports."""

    def __init__(self) -> None:
        self.work_folder = Path(SPEC_FOLDERS.made(prefix="report-files-"))

    def call(self, stamp: str) -> ReportFiles:
        """The report files of a validate call whose report is dated stamp, with its checked graph written."""
        files = ReportFiles(self, [SimpleNamespace(report=self._report(stamp))])
        files.graph_file().write_text("{}", encoding="utf-8")
        return files

    def graph_of(self, stamp: str) -> Path:
        """Where the checked graph of the call whose report is dated stamp is written."""
        return self._report(stamp).checked_graph

    def _report(self, stamp: str) -> ValidationReport:
        report = ValidationReport(self.work_folder / VALIDATION_REPORTS_FOLDER / f"{_FIDELITY.slug}-{stamp}.md", _FIDELITY)
        report.file.parent.mkdir(parents=True, exist_ok=True)
        return report

    def close(self) -> None:
        shutil.rmtree(self.work_folder, ignore_errors=True)


with description("the report files of validate calls of one fidelity"):
    with before.each:
        self.session = _Session()

    with after.each:
        self.session.close()

    with context("with an earlier call still running when a later call saves its report"):
        with before.each:
            self.earlier = self.session.call(_EARLIER)
            self.later = self.session.call(_LATER)
            self.later.save("later report")
            self.later.release()

        with it("should keep the earlier call's checked graph for it to read"):
            expect(self.session.graph_of(_EARLIER).is_file()).to(be_true)

        with context("that ends"):
            with before.each:
                self.earlier.save("earlier report")
                self.earlier.release()

            with it("should keep the later call's checked graph"):
                expect(self.session.graph_of(_LATER).is_file()).to(be_true)

            with context("before a third call saves its report"):
                with before.each:
                    self.session.call("20261213T123523").save("third report")

                with it("should drop the earlier call's checked graph"):
                    expect(self.session.graph_of(_EARLIER).parent.exists()).to(equal(False))

    # Reported 2026-12-13: another validate removed an earlier checked graph while this one's removal walked it, and the
    # walk's FileNotFoundError failed the validate; a folder already gone is nothing left to remove.
    with context("with an earlier call's checked graph another validate removes while it is being dropped"):
        with before.each:
            self.session.call(_EARLIER).release()
            self.vanishing = self.session.graph_of(_EARLIER).parent
            real_scandir = os.scandir

            def scanning(path=".", *args, **kwargs):
                if Path(path) == self.vanishing and self.vanishing.exists():
                    patcher.stop()
                    shutil.rmtree(self.vanishing)
                    patcher.start()
                return real_scandir(path, *args, **kwargs)

            patcher = mock.patch.object(os, "scandir", scanning)
            self.scanning = patcher
            self.scanning.start()
            self.later = self.session.call(_LATER)

        with after.each:
            self.scanning.stop()

        with it("should save the later report without failing"):
            expect(lambda: self.later.save("later report")).not_to(raise_error)

        with it("should drop the earlier call's checked graph"):
            self.later.save("later report")
            expect(self.session.graph_of(_EARLIER).parent.exists()).to(equal(False))

    with context("with an earlier call that ended without saving its report, such as one that failed"):
        with before.each:
            self.session.call(_EARLIER).release()
            self.session.call(_LATER).save("later report")

        with it("should drop the earlier call's checked graph"):
            expect(self.session.graph_of(_EARLIER).parent.exists()).to(equal(False))
