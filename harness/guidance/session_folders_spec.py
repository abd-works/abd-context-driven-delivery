"""The folders a session names for a practice (``PracticeGuidance.session_folders``), which every refresh and every view
of the graph asks for many times in one answer: worked out once for each answer the session gives."""

from pathlib import Path
from types import SimpleNamespace

from expects import equal, expect
from mamba import before, context, description, it

from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue


class _CountedOutput:
    """What a session holds for a practice: its folder, counted each time it is asked for, and no further folders."""

    def __init__(self, folder: Path) -> None:
        self.session = SimpleNamespace(answer=1)
        self._folder = folder
        self.asked = 0

    @property
    def folder(self) -> Path:
        self.asked += 1
        return self._folder

    def of_fidelity(self, fidelity) -> SimpleNamespace:
        return SimpleNamespace(roots=[])


with description("a practice working in a session"):

    with before.each:
        self.practice = next(practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories")
        self.output = _CountedOutput(Path.cwd())
        self.practice.work_in(self.output)

    with context("asked for its folders twice in one answer"):

        with before.each:
            self.first, self.second = self.practice.session_folders, self.practice.session_folders

        with it("should answer the same folders both times"):
            expect(self.second).to(equal(self.first))

        with it("should work out its folders once"):
            expect(self.output.asked).to(equal(1))

    with context("asked for its folders in a new answer"):

        with before.each:
            _ = self.practice.session_folders
            self.output.session.answer = 2
            _ = self.practice.session_folders

        with it("should work out its folders again"):
            expect(self.output.asked).to(equal(2))
