from pathlib import Path

from expects import be_none, equal, expect
from mamba import after, before, context, description, it

from harness.guidance_actions.patterns_file import PatternsFile
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("a folder's patterns file") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made())
        self.app = self.root / "space" / "kanban" / "app"
        (self.app / "src").mkdir(parents=True)

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that generate records patterns in"):
        with before.each:
            PatternsFile(self.app).record(["lern_domain_driven", "cdd_architecture"])

        with it("should name each pattern"):
            expect(PatternsFile(self.app).patterns).to(equal(["lern_domain_driven", "cdd_architecture"]))

        with it("should be found from a file below the folder"):
            expect(PatternsFile.nearest(self.app / "src" / "board.tsx", self.root).folder).to(equal(self.app))

        with context("with roles a person named, and a later generate"):
            with before.each:
                patterns = PatternsFile(self.app)
                patterns.path.write_text("# Patterns\n\n- lern_domain_driven\n- cdd_architecture: View, Client\n", encoding="utf-8")
                patterns.record(["cdd_architecture", "cdd_claude_mod"])

            with it("should keep the roles and add the new pattern"):
                expect(PatternsFile(self.app).roles).to(equal({"lern_domain_driven": [], "cdd_architecture": ["View", "Client"], "cdd_claude_mod": []}))

    with context("that no folder up to the root holds"):
        with it("should be none"):
            expect(PatternsFile.nearest(self.app / "src" / "board.tsx", self.root)).to(be_none)
