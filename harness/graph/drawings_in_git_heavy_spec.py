"""The drawings of a checkout, asked of a real git: what the stamps of a checkout just opened are taken from."""

import shutil
import subprocess
import sys
from pathlib import Path

from expects import be_empty, be_false, be_true, contain_only, equal, expect
from mamba import after, before, context, description, it

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from space.repo.built_once import BuiltOnce
from harness.graph.drawings_in_git import DrawingsInGit


def _git(folder: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=folder, capture_output=True, check=True)


def _clone_with_drawings(top: Path) -> None:
    """A clone with three drawings and a board committed, a drawing git ignores, then one drawing changed, one deleted
    and one added."""
    clone = top / "clone"
    _git(top, "init", "-q", "-b", "main", str(clone))
    _git(clone, "config", "user.email", "spec@example.invalid")
    _git(clone, "config", "user.name", "Spec")
    (clone / "shop").mkdir()
    (clone / ".gitignore").write_text("ignored.drawio\n", encoding="utf-8")
    for name in ("shop/prix d'été.drawio", "shop/changed.drawio", "deleted.drawio", "map.whiteboard", "readme.md", "ignored.drawio"):
        (clone / name).write_text("drawn", encoding="utf-8")
    _git(clone, "add", "-A")
    _git(clone, "commit", "-q", "-m", "drawn")
    (clone / "shop/changed.drawio").write_text("drawn by hand", encoding="utf-8")
    (clone / "deleted.drawio").unlink()
    (clone / "added.drawio").write_text("drawn by hand", encoding="utf-8")


_CLONE = BuiltOnce("cdd-drawings-in-git-", _clone_with_drawings)


with description("the drawings of a checkout, as its git knows them"):
    with before.each:
        self.clone = (_CLONE.copy() / "clone").resolve()

    with after.each:
        shutil.rmtree(self.clone.parent, ignore_errors=True)

    with it("should be each drawing and board on disk that git does not ignore, its name as it is on disk"):
        expect(DrawingsInGit(self.clone).all()).to(contain_only(*(self.clone / name for name in ("shop/prix d'été.drawio", "shop/changed.drawio", "map.whiteboard", "added.drawio"))))

    with it("should name as uncommitted the one changed and the one never committed"):
        expect(DrawingsInGit(self.clone).uncommitted()).to(contain_only(self.clone / "shop/changed.drawio", self.clone / "added.drawio"))

    with it("should be the whole checkout's when asked from a folder inside it"):
        expect(set(DrawingsInGit(self.clone / "shop").uncommitted())).to(equal({self.clone / "shop/changed.drawio", self.clone / "added.drawio"}))

    with context("asked of one drawing, as once a merge may have brought it"):
        with it("should hold one committed and unchanged as it is"):
            expect(DrawingsInGit(self.clone).holds_as_it_is(self.clone / "shop/prix d'été.drawio")).to(be_true)

        with it("should not hold one changed since it was committed as it is"):
            expect(DrawingsInGit(self.clone).holds_as_it_is(self.clone / "shop/changed.drawio")).to(be_false)

        with it("should not hold one never committed as it is"):
            expect(DrawingsInGit(self.clone).holds_as_it_is(self.clone / "added.drawio")).to(be_false)

        with it("should not hold one it ignores as it is"):
            expect(DrawingsInGit(self.clone).holds_as_it_is(self.clone / "ignored.drawio")).to(be_false)

    with context("a folder in no checkout"):
        with it("should hold none"):
            expect(DrawingsInGit(self.clone.parent).all()).to(be_empty)

    with context("a checkout not made yet"):
        with it("should not be there"):
            expect(DrawingsInGit(self.clone / "not-made").is_there).to(be_false)
