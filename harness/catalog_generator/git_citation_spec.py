"""BranchCitations: the citation of the branch a folder's checkout has out, asked of git once for as long as the
checkout keeps its branch and its configuration. The checkouts here are a ``.git`` folder and a worktree's ``.git`` file
written by hand, and git is a function that counts how often it is asked, so no git process runs."""
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.catalog_generator.git_citation import BranchCitations, GitCitation
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class _Git:
    """git as from_branch asks it, citing the branch the checkout's HEAD names; counts each time it is asked."""

    def __init__(self) -> None:
        self.asked = 0

    def __call__(self, folder: Path) -> GitCitation | None:
        self.asked += 1
        top = next(each for each in (folder, *folder.parents) if (each / ".git").exists())
        head = (top / ".git" / "HEAD").read_text(encoding="utf-8") if (top / ".git").is_dir() else ""
        return GitCitation("https://github.com/bookshop/shelf", head.rsplit("/", 1)[-1].strip(), top)


with description("the citations of the branches checkouts have out") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.top = Path(SPEC_FOLDERS.made(prefix="branch-citations-"))
        (self.top / ".git").mkdir()
        (self.top / ".git" / "HEAD").write_text("ref: refs/heads/pets\n", encoding="utf-8")
        (self.top / ".git" / "config").write_text("[remote \"origin\"]\n", encoding="utf-8")
        self.folder = self.top / ".context"
        self.folder.mkdir()
        self.git = _Git()
        self.citations = BranchCitations()

    with after.each:
        self.made.remove()

    with description("with a folder's citation asked twice and its checkout unchanged"):
        with it("should ask git once"):
            self.citations.of(self.folder, self.git)
            self.citations.of(self.folder, self.git)
            expect(self.git.asked).to(equal(1))

        with it("should cite the branch the checkout has out both times"):
            first = self.citations.of(self.folder, self.git)
            expect([first.ref, self.citations.of(self.folder, self.git).ref]).to(equal(["pets", "pets"]))

    with description("with the checkout switched to another branch between the two"):
        with it("should cite the branch it switched to"):
            self.citations.of(self.folder, self.git)
            (self.top / ".git" / "HEAD").write_text("ref: refs/heads/toys\n", encoding="utf-8")
            expect(self.citations.of(self.folder, self.git).ref).to(equal("toys"))

    with description("with the checkout's configuration changed between the two, as a new origin changes it"):
        with it("should ask git again"):
            self.citations.of(self.folder, self.git)
            (self.top / ".git" / "config").write_text("[remote \"origin\"]\n\turl = git@github.com:bookshop/toys.git\n", encoding="utf-8")
            self.citations.of(self.folder, self.git)
            expect(self.git.asked).to(equal(2))

    with description("with a worktree, whose .git file names its own HEAD"):
        with it("should cite the branch again once the worktree's HEAD names another"):
            own = self.top / ".git" / "worktrees" / "toys"
            own.mkdir(parents=True)
            (own / "HEAD").write_text("ref: refs/heads/toys\n", encoding="utf-8")
            (own / "commondir").write_text("../..\n", encoding="utf-8")
            worktree = Path(SPEC_FOLDERS.made(prefix="branch-citations-worktree-"))
            (worktree / ".git").write_text(f"gitdir: {own}\n", encoding="utf-8")
            self.citations.of(worktree, self.git)
            (own / "HEAD").write_text("ref: refs/heads/games\n", encoding="utf-8")
            self.citations.of(worktree, self.git)
            expect(self.git.asked).to(equal(2))
