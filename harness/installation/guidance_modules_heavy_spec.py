"""Every guidance module of this checkout imported, as a cdd server imports them when it starts, so the server runs one
version of each practice's code until its next restart (card b5f1327aa861, fix-plan step 11: a render imported
story_canvas.py for the first time after a commit, against the DesignCanvas class loaded before it). Heavy: it imports
the whole of cdd_guidance."""
from pathlib import Path
import sys

from expects import contain, equal, expect
from mamba import before, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

CHECKOUT = Path(__file__).resolve().parents[2]


with description("this checkout's guidance modules, imported as a cdd server starts") as self:
    with before.all:
        self.failed = RepositoryToolsets(CHECKOUT).import_guidance_modules()

    with it("should import each one"):
        expect(self.failed).to(equal([]))

    with it("should have the story canvas loaded before any render asks for it"):
        expect(list(sys.modules)).to(contain("cdd_guidance.practices.ux.model.claude_design.story_canvas"))
