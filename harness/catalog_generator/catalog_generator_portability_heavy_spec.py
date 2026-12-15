"""Acceptance tests for the "Make Catalog Output Portable" epic that read the real checkout with git. Heavy: runs git."""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_none, be_true, equal, expect
from mamba import after, before, description, it

from harness.catalog_generator.git_citation import GitCitation
from harness.git.git import Git
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _checkout(branch: str, origin: str = "") -> Path:
    """A throwaway checkout with branch out, whose origin is origin when one is named."""
    folder = Path(SPEC_FOLDERS.made(prefix="git-citation-"))
    Git(folder).run("init", "-q", "-b", branch)
    if origin:
        Git(folder).run("remote", "add", "origin", origin)
    return folder


with description("Regenerate Catalog Via CLI With Default And Override Flags"):
    with description("given the bare command with no flags"):
        with it("resolves repo_url and ref from git remote origin and current HEAD"):
            citation = GitCitation.from_checkout(_REPO_ROOT)
            expect(citation.repo_url.startswith("https://")).to(be_true)
            expect(len(citation.ref)).to(equal(40))


with description("the citation of the branch a checkout has out"):
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.checkout = _checkout("pets", "git@github.com:bookshop/shelf.git")
        self.folder = self.checkout / ".context"
        self.folder.mkdir()

    with after.all:
        self.made.remove()

    with it("should cite a file of a folder inside it by its origin, its branch and the file's path from its root"):
        cited = GitCitation.from_branch(self.folder).blob_url(self.folder / "story-map.md")
        expect(cited).to(equal("https://github.com/bookshop/shelf/blob/pets/.context/story-map.md"))

    with it("should be none for a folder in no checkout, and for a checkout with no origin"):
        expect(GitCitation.from_branch(Path(SPEC_FOLDERS.made(prefix="git-citation-")))).to(be_none)
        expect(GitCitation.from_branch(_checkout("pets"))).to(be_none)
