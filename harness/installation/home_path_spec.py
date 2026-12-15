"""A path an installed file names, written from the person's home folder when it lies under it, so a project that
commits the file reads the same on every machine it is installed on, whatever each machine names its home folder."""
import json
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.installation.home_path import HomePath
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("a path an installed file names") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.home = Path(SPEC_FOLDERS.made(prefix="home-path-")) / "thoma"

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that lies under the person's home folder"):
        with before.each:
            self.path = HomePath(self.home / ".cdd" / "runtime" / "scripts" / "install.py", home=self.home)

        with it("should be written for a shell from the home variable, which PowerShell and Git Bash both expand in double quotes"):
            expect(self.path.shell_argument).to(equal('"$HOME/.cdd/runtime/scripts/install.py"'))

        with it("should be written for TypeScript as Node's home folder joined with the rest"):
            expect(self.path.typescript).to(equal('join(homedir(), ".cdd", "runtime", "scripts", "install.py")'))

    with context("that is the person's home folder itself"):
        with it("should be written for TypeScript as Node's home folder"):
            expect(HomePath(self.home, home=self.home).typescript).to(equal("homedir()"))

    with context("that lies outside the person's home folder"):
        with before.each:
            self.outside = Path(SPEC_FOLDERS.made(prefix="home-path-outside-")).resolve() / "scripts" / "install.py"
            self.path = HomePath(self.outside, home=self.home)

        with it("should be written for a shell as its whole path, quoted"):
            expect(self.path.shell_argument).to(equal(f'"{self.outside}"'))

        with it("should be written for TypeScript as its whole path, as a string"):
            expect(self.path.typescript).to(equal(json.dumps(str(self.outside))))
