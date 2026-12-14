"""A checkout's commit history, read with real git: the commits in order, each by its full hash, the first later one that
changed a file, what is kept of an answer until the head moves, and a folder git keeps no commits for."""
from pathlib import Path

from expects import be_none, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.git.git import Git
from harness.metrics.commit_history import CommitHistoryUnreadable, GitCommitHistory
from space.session.spec_support.folder_reaper import remove_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _commit(git: Git, folder: Path, file: str, text: str) -> str:
    (folder / file).write_text(text, encoding="utf-8")
    git.run("add", file)
    git.run("-c", "user.name=spec", "-c", "user.email=spec@example.invalid", "commit", "-q", "-m", text)
    return git.run("rev-parse", "HEAD")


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
        remove_folder(self.folder)

    with it("should name each commit by its full hash, which no later commit makes longer"):
        expect([len(commit) for commit in self.history.order()]).to(equal([40, 40, 40]))

    with it("should list the commits oldest first"):
        expect(self.history.order()).to(equal([self.c1, self.c2, self.c3]))

    with it("should stand on the newest commit"):
        expect(self.history.head()).to(equal(self.c3))

    with it("should name the first later commit that changed a file"):
        expect(self.history.changed_after(self.c1, ["story_node.py"])).to(equal(self.c3))

    with it("should name none when no later commit changed the file"):
        expect(self.history.changed_after(self.c3, ["story_node.py"])).to(be_none)

    with context("read once, then again on the same head"):
        with before.each:
            self.history.order()
            self.history.changed_after(self.c1, ["story_node.py"])
            # Git can answer nothing more: what it is asked again is answered from what was kept.
            remove_folder(self.folder / ".git" / "objects")
            self.again = GitCommitHistory(self.folder)

        with it("should list the commits without asking git again"):
            expect(self.again.order()).to(equal([self.c1, self.c2, self.c3]))

        with it("should name the first later commit that changed a file without asking git again"):
            expect(self.again.changed_after(self.c1, ["story_node.py"])).to(equal(self.c3))

        with it("should say it cannot be read when asked what git was not asked before"):
            expect(lambda: self.again.changed_after(self.c2, ["story_node.py"])).to(raise_error(CommitHistoryUnreadable))

    with it("should list a commit made after it was read"):
        self.history.order()
        c4 = _commit(self.git, self.folder, "other.py", "four")
        expect(self.history.order()).to(equal([self.c1, self.c2, self.c3, c4]))

with description("the commit history of a folder that is no git repository") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="commit-history-"))
        self.history = GitCommitHistory(self.folder)

    with after.each:
        remove_folder(self.folder)

    with it("should hold no commit"):
        expect(self.history.order()).to(equal([]))

    with it("should hold no commit where an empty .git folder only marks the project's root"):
        (self.folder / ".git").mkdir()
        expect(self.history.order()).to(equal([]))

    with it("should hold no commit in a repository nobody has committed to"):
        Git(self.folder).run("init", "-q")
        expect(self.history.order()).to(equal([]))

    with it("should refuse to name a head to record a fact on"):
        expect(lambda: self.history.head()).to(raise_error(CommitHistoryUnreadable))
