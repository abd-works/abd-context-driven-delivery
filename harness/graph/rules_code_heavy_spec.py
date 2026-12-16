"""What git says of the files of a practice's rules (*CommittedFiles*), asked of a real checkout: each committed file
with the id its last commit left, and none for a file with changes not committed or that no commit holds, so the
rules' version is the commit that last changed them, or new until they are committed (card c40dd5ee40a3)."""

import subprocess
from pathlib import Path

from expects import equal, expect, have_key
from mamba import after, before, description, it

from harness.graph.rules_code import CommittedFiles
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _git(folder: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(folder), *arguments], check=True, capture_output=True, text=True).stdout.strip()


with description("the files of a practice's rules in a checkout"):
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.root = Path(SPEC_FOLDERS.made(prefix="committed-rules-"))
        self.rules = self.root / "practices" / "stories" / "rules"
        self.rules.mkdir(parents=True)
        for name in ("scenarios.py", "story_map.py"):
            (self.rules / name).write_text("LIMIT = 3\n", encoding="utf-8")
        _git(self.root, "init", "-q")
        _git(self.root, "add", "-A")
        _git(self.root, "-c", "user.name=spec", "-c", "user.email=spec@example.com", "commit", "-q", "-m", "rules")
        (self.rules / "story_map.py").write_text("LIMIT = 4\n", encoding="utf-8")
        (self.rules / "acceptance_tests.py").write_text("LIMIT = 5\n", encoding="utf-8")
        self.versions = CommittedFiles().versions_in(self.rules)
        self.outside = CommittedFiles().versions_in(Path(SPEC_FOLDERS.made(prefix="no-checkout-")))

    with after.all:
        self.made.remove()

    with it("should give a committed file the id its last commit left"):
        expect(self.versions["scenarios.py"]).to(equal(_git(self.root, "rev-parse", "HEAD:practices/stories/rules/scenarios.py")))

    with it("should give no id to a file with changes not committed"):
        expect(self.versions).not_to(have_key("story_map.py"))

    with it("should give no id to a file no commit holds"):
        expect(self.versions).not_to(have_key("acceptance_tests.py"))

    with it("should give no id to a file of a folder in no checkout"):
        expect(self.outside).to(equal({}))
