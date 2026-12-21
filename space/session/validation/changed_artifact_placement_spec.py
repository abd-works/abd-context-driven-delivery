"""The fidelity an edited file is checked at after its edit: the one the session's knowledge graph places it at once
the edit is read, not the one it was placed at before. A BDD spec whose examples gain bodies is written at
development, so its check runs development's rules alone, though the pattern both BDD fidelities declare names every
spec."""

import shutil
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from harness.graph.practice_files import PracticeFiles
from space.kanban.changed_artifact_examples import checked_by_worker
from space.session import Sessions
from space.session.spec_support.throwaway_project import ExampleHome
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.guidance_presses import press

_SIGNATURES = 'from mamba import description, it\n\nwith description("a basket"):\n    with it("should total its lines"):\n        # BDD: SIGNATURE\n        pass\n'
_BODIES = 'from expects import equal, expect\nfrom mamba import description, it\n\nwith description("a basket"):\n    with it("should total its lines"):\n        expect(1).to(equal(1))\n'


with description("a BDD spec checked after an edit gives its examples bodies") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = Path(SPEC_FOLDERS.made(prefix="changed-placement-")).resolve()
        (self.repo / ".git").mkdir()
        work = self.repo / "work"
        (work / "basket").mkdir(parents=True)
        spec = work / "basket" / "basket_spec.py"
        spec.write_text(_SIGNATURES, encoding="utf-8")
        Sessions(self.repo).switch("alpha", work, create=True)
        self.session = Sessions(self.repo).current()
        # Behavior is a Discovery fidelity and development an Implementation one, so the session shows every stage.
        for stage in ("discovery", "specification", "implementation"):
            if stage not in self.session.stages.enabled:
                press(self.session, "stage", stage)
        self.session.graph.load_files(str(work), ["bdd"], ["."])
        self.before_edit = checked_by_worker(self.session, "work/basket/basket_spec.py").checked
        spec.write_text(_BODIES, encoding="utf-8")
        # Every file a practice is written in is worked out from every node it holds, about half a second a check on
        # this repository; the edited file's fidelity is decided from the nodes that name its lines alone.
        made = PracticeFiles.__init__
        self.practice_files_made = 0

        def counted(files, reading):
            self.practice_files_made += 1
            made(files, reading)

        with patch.object(PracticeFiles, "__init__", counted):
            self.after_edit = checked_by_worker(self.session, "work/basket/basket_spec.py").checked

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with it("should check the spec with signatures alone at behavior"):
        expect(self.before_edit).to(equal(["bdd-behavior"]))

    with it("should check the spec with bodies at development, where the edit places it"):
        expect(self.after_edit).to(equal(["bdd-development"]))

    with it("should place the edited spec without working out every file its practice is written in"):
        expect(self.practice_files_made).to(equal(0))
