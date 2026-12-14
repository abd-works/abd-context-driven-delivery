"""A checkout's commit history, read with real git: the commits in order, and the first later one that changed a file."""
import shutil
from pathlib import Path

from expects import be_none, equal, expect
from mamba import after, before, description, it

from harness.git.git import Git
from harness.metrics.commit_history import GitCommitHistory
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _commit(git: Git, folder: Path, file: str, text: str) -> str:
    (folder / file).write_text(text, encoding="utf-8")
    git.run("add", file)
    git.run("-c", "user.name=spec", "-c", "user.email=spec@example.invalid", "commit", "-q", "-m", text)
    return git.run("rev-parse", "--short", "HEAD")


with description("a checkout's commit history") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="commit-history-"))
        self.git = Git(self.folder)
        self.git.run("init", "-q")
        self.c1 = _commit(self.git, self.folder, "story_node.py", "one")
        self.c2 = _commit(self.git, self.folder, "other.py", "two")
        self.c3 = _commit(self.git, self.folder, "story_node.py", "three")
        self.history = GitCommitHistory(self.folder)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should list the commits oldest first"):
        expect(self.history.order()).to(equal([self.c1, self.c2, self.c3]))

    with it("should stand on the newest commit"):
        expect(self.history.head()).to(equal(self.c3))

    with it("should name the first later commit that changed a file"):
        expect(self.history.changed_after(self.c1, ["story_node.py"])).to(equal(self.c3))

    with it("should name none when no later commit changed the file"):
        expect(self.history.changed_after(self.c3, ["story_node.py"])).to(be_none)
