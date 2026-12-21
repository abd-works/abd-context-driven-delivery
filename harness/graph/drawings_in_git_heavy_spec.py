"""The drawings of a checkout, asked of a real git: what the stamps of a checkout just opened are taken from."""

import shutil
import subprocess
import sys
from pathlib import Path

from expects import be_empty, be_false, be_true, contain, contain_only, equal, expect, raise_error
from mamba import after, before, context, description, it

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from space.repo.built_once import BuiltOnce
from harness.graph.drawings_in_git import DrawingsInGit
from harness.graph.drawn_mark import DrawnMark
from harness.graph.file_texts import FileChangedOutside
from harness.graph.render_stamps import RenderedBy, RenderStamps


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

    # Card bdf717056bba: git lists them while a saved graph is restored, not after it.
    with it("should be the same drawings when git listed them started ahead"):
        in_git = DrawingsInGit(self.clone / "shop")
        in_git.start()
        expect((set(in_git.all()), set(in_git.uncommitted()))).to(equal((set(DrawingsInGit(self.clone).all()), {self.clone / "shop/changed.drawio", self.clone / "added.drawio"})))

    with context("under the render stamps of a cdd server opened on it"):
        with before.each:
            self.drawing = self.clone / "shop/prix d'été.drawio"
            self.stamps = RenderStamps(kept_in=lambda: self.clone / ".sessions" / "main")
            self.stamps.opened_on(DrawingsInGit(self.clone))
            self.card = '<mxfile host="drawn">\n<diagram id="shop" name="shop"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/><mxCell id="shop--cart" value="Cart{}" vertex="1" parent="1"><mxGeometry x="0" y="0" width="90" height="60" as="geometry"/></mxCell></root></mxGraphModel></diagram>\n</mxfile>'
            self.stamps.write(self.drawing, self.card.format(""), RenderedBy("clean_engineering", "model"))

        with context("with a person's edit made in draw.io and committed"):
            with before.each:
                self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace('value="Cart"', 'value="My Cart"'), encoding="utf-8")
                _git(self.clone, "commit", "-q", "-a", "-m", "renamed by hand")

            with it("should keep the person's words when the model's card is drawn again"):
                self.stamps.write(self.drawing, self.card.format("&lt;br/&gt;+ total()"), RenderedBy("clean_engineering", "model"), over=self.stamps.read(self.drawing))
                expect(self.drawing.read_text(encoding="utf-8")).to(contain("My Cart"))

        # Card c51ea64a8c6e: draw.io writes its top elements anew as a person saves, so the mark goes with their edit.
        with context("with a tool's draw and a person's edit, its mark dropped, committed, then opened as a new worktree"):
            with before.each:
                self.tools = self.clone / "shop/tools.drawio"
                self.stamps.write(self.tools, self.card.format(""), RenderedBy("clean_engineering", "model"))
                self.drawing.write_text(DrawnMark(self.drawing.read_text(encoding="utf-8")).unmarked.replace('value="Cart"', 'value="My Cart"'), encoding="utf-8")
                _git(self.clone, "add", "-A", "shop")
                _git(self.clone, "commit", "-q", "-m", "drawn, and renamed by hand")
                self.worktree = self.clone.parent / "new-ticket"
                _git(self.clone, "worktree", "add", "-q", "--detach", str(self.worktree), "HEAD")
                self.opened = RenderStamps(kept_in=lambda: self.worktree / ".sessions" / "main")
                self.opened.opened_on(DrawingsInGit(self.worktree))

            with it("should find no hand edit in the tool's draw, its mark holding"):
                expect(self.opened.changed_by_hand(self.worktree / "shop/tools.drawio")).to(be_false)

            with it("should count the person's edit as changed by hand"):
                expect(self.opened.changed_by_hand(self.worktree / "shop/prix d'été.drawio")).to(be_true)

            with it("should refuse to draw over the person's edit"):
                drawing = self.worktree / "shop/prix d'été.drawio"
                drawn = self.card.format("&lt;br/&gt;+ total()")
                expect(lambda: self.opened.write(drawing, drawn, RenderedBy("clean_engineering", "model"), over=drawn)).to(raise_error(FileChangedOutside))

    with context("a folder in no checkout"):
        with it("should hold none"):
            expect(DrawingsInGit(self.clone.parent).all()).to(be_empty)

    with context("a checkout not made yet"):
        with it("should not be there"):
            expect(DrawingsInGit(self.clone / "not-made").is_there).to(be_false)
