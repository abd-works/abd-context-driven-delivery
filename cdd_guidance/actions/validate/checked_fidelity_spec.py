"""The folders a validate naming no paths checks for one fidelity: those holding the files the fidelity has written, as
the session's knowledge graph places each file at the fidelity its nodes show. A BDD spec whose examples have bodies
is written at development, so a validate of behavior leaves its folder out, though the pattern both fidelities declare
names every spec."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from cdd_guidance.actions.validate.checked_fidelity import CheckedFidelity
from space.session import Sessions
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SIGNATURES = 'from mamba import description, it\n\nwith description("a basket"):\n    with it("should total its lines"):\n        # BDD: SIGNATURE\n        pass\n'
_BODIES = 'from expects import equal, expect\nfrom mamba import description, it\n\nwith description("a shelf"):\n    with it("should count its books"):\n        expect(1).to(equal(1))\n'


def _folders(session, fidelity: str) -> list[str]:
    """The folders a validate of the BDD fidelity checks, by their path from the session's folder."""
    guidance = session.practice("bdd").guidance.fidelities.entries[fidelity]
    work = Path(session.workpath).resolve()
    return [Path(folder).resolve().relative_to(work).as_posix() for folder in CheckedFidelity(session, guidance).written_folders]


with description("the folders a validate of a BDD fidelity checks in a session whose graph has read its specs") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="checked-fidelity-")).resolve()
        (self.repo / ".git").mkdir()
        work = self.repo / "work"
        (work / "basket").mkdir(parents=True)
        (work / "shelf").mkdir(parents=True)
        (work / "basket" / "basket_spec.py").write_text(_SIGNATURES, encoding="utf-8")
        (work / "shelf" / "shelf_spec.py").write_text(_BODIES, encoding="utf-8")
        Sessions(self.repo).switch("alpha", work, create=True)
        self.session = Sessions(self.repo).current()
        self.session.graph.load_working_copy(str(work), {"bdd": str(work)}, force=True)

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should check the folder of the spec with signatures alone at behavior"):
        expect(_folders(self.session, "behavior")).to(equal(["basket"]))

    with it("should check the folder of the spec with bodies at development"):
        expect(_folders(self.session, "development")).to(equal(["shelf"]))
