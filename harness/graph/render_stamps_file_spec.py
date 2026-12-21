"""The stamps of the drawings the graph wrote, kept on disk beside its Change Log: what the next cdd server, or another
running at the same time, knows of them (card 335eeb2ad3ed)."""

import shutil
from pathlib import Path

from expects import be_false, be_true, contain, equal, expect, have_key, raise_error
from mamba import after, before, context, description, it

from harness.git.git import RepoConnectError
from harness.graph import render_stamps_file
from harness.graph.drawings_last_drawn import LAST_DRAWN_FOLDER
from harness.graph.drawn_mark import DrawnMark
from harness.graph.file_texts import FileChangedOutside
from harness.graph.render_stamps import GIT_UNANSWERED_FOR_NS, RenderedBy, RenderStamps, RenderStampsUnreadable
from harness.graph.render_stamps_file import RENDER_STAMPS_FILE_NAME
from harness.guidance.practice_formats import DrawnPart
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A clock a full second after any file's time, so no stamp a spec takes is unsure.
_LATE = lambda: 2**62  # noqa: E731
_PARTS = [DrawnPart("shop", "Shop")]
_BY = RenderedBy("ux", "mockup")
# A tool's draw of a drawing, marked as one in the file (*DrawnMark*), as a checkout git brings it to holds it.
_TOOLS_BOARD = DrawnMark('{\n "v": 1,\n "title": "map",\n "order": [\n  "epic.shop"\n ]\n}\n').marked
_TOOLS_PAGE = DrawnMark('<!doctype html>\n<html lang="en">\n<body><p>Cart</p></body>\n</html>\n').marked
_TOOLS_DRAW = DrawnMark('<mxfile host="cdd"><diagram id="shop" name="shop"><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>').marked


class _InGit:
    """The drawings of a checkout as *DrawingsInGit* answers them, with no git."""

    def __init__(self, drawings: list[Path], uncommitted: list[Path]) -> None:
        self._drawings, self._uncommitted = drawings, uncommitted
        self.times_asked_uncommitted = 0
        self.times_asked_all = 0
        self.is_there, self.answers = True, True

    def all(self) -> list[Path]:
        self.times_asked_all += 1
        if not self.answers:
            raise RepoConnectError("Cannot connect git: git status exceeded 10 seconds.")
        return [each.resolve() for each in self._drawings]

    def uncommitted(self) -> list[Path]:
        self.times_asked_uncommitted += 1
        return [each.resolve() for each in self._uncommitted]

    def dropped(self) -> None:
        pass


def _server(root: Path) -> RenderStamps:
    """The stamps of a cdd server on the project at root, as it starts."""
    return RenderStamps(clock=_LATE, kept_in=lambda: root / ".sessions" / "main")


with description("the stamps of a project's drawings, kept on disk"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made()) / "shop"
        self.root.mkdir()
        self.drawing = self.root / "map.drawio"
        self.file = self.root / ".sessions" / "main" / RENDER_STAMPS_FILE_NAME
        self.first = _server(self.root)
        self.first.write(self.drawing, "drawn once", _BY)
        self.first.keep_parts(self.drawing, _PARTS)

    with after.each:
        shutil.rmtree(self.root.parent, ignore_errors=True)

    with context("with another cdd server started in the place of the first"):
        with before.each:
            self.next = _server(self.root)

        with it("should say whose render the drawing is"):
            expect(self.next.rendered_by("ux")).to(equal({self.drawing.resolve(): "mockup"}))

        with it("should know the parts the drawing draws, so the next edit draws only what it changes"):
            expect(self.next.draws(self.drawing, "drawn once", _PARTS)).to(be_true)

        with it("should find no hand edit in the drawing as it was left"):
            expect(self.next.changed_by_hand(self.drawing)).to(be_false)

        with it("should find the hand edit of a drawing changed since"):
            self.drawing.write_text("drawn by hand", encoding="utf-8")
            expect(self.next.changed_by_hand(self.drawing)).to(be_true)

        with it("should take the first server's last drawing for no hand edit, made once the second had read the stamps"):
            self.next.changed_by_hand(self.drawing)
            self.first.write(self.drawing, "drawn by the first as it ends")
            expect(self.next.changed_by_hand(self.drawing)).to(be_false)

        with it("should take the second server's drawing for no hand edit in the first"):
            self.next.write(self.drawing, "drawn by the second")
            expect(self.first.changed_by_hand(self.drawing)).to(be_false)

    with context("of a drawing deleted, then let go of by a synch"):
        with it("should keep no stamp of it for the next server"):
            self.drawing.unlink()
            self.first.let_go_of_deleted()
            expect(_server(self.root).kept()).to(equal({}))

    with context("whose checkout is moved to another folder, its session's folder with it"):
        with it("should stand for the drawing where it is now"):
            moved = self.root.parent / "moved"
            shutil.copytree(self.root, moved)
            (moved / "map.drawio").write_text("drawn by hand", encoding="utf-8")
            expect(_server(moved).changed_by_hand(moved / "map.drawio")).to(be_true)

    with context("as a cdd server opens a checkout whose other drawings have none"):
        with before.each:
            self.committed, self.uncommitted = self.root / "committed.drawio", self.root / "uncommitted.drawio"
            self.committed.write_text(_TOOLS_DRAW, encoding="utf-8")
            self.uncommitted.write_text("changed where git has not seen it", encoding="utf-8")
            self.first.opened_on(_InGit([self.drawing, self.committed, self.uncommitted], [self.uncommitted]))

        with it("should find no hand edit in one git holds as it is"):
            expect(self.first.changed_by_hand(self.committed)).to(be_false)

        with it("should find the hand edit of it made since"):
            self.committed.write_text("drawn by hand", encoding="utf-8")
            expect(self.first.changed_by_hand(self.committed)).to(be_true)

        with it("should find the hand edit of it made since in the next server"):
            self.committed.write_text("drawn by hand", encoding="utf-8")
            expect(_server(self.root).changed_by_hand(self.committed)).to(be_true)

        with it("should count one with changes git does not hold as changed by hand"):
            expect(self.first.changed_by_hand(self.uncommitted)).to(be_true)

        with it("should count one with changes git does not hold as changed by hand in the next server"):
            expect(_server(self.root).changed_by_hand(self.uncommitted)).to(be_true)

        with it("should find no hand edit in that one once it is rendered again"):
            self.first.stamp(self.uncommitted, self.first.as_it_is(self.uncommitted))
            expect(self.first.changed_by_hand(self.uncommitted)).to(be_false)

        with it("should keep the stamp of one that has one"):
            expect(self.first.draws(self.drawing, "drawn once", _PARTS)).to(be_true)

        with it("should not ask git what is uncommitted once every drawing has a stamp"):
            asked = _InGit([self.drawing, self.committed, self.uncommitted], [])
            _server(self.root).opened_on(asked)
            expect(asked.times_asked_uncommitted).to(equal(0))

        with context("git not answering"):
            with before.each:
                self.late = self.root / "late.drawio"
                self.late.write_text(_TOOLS_DRAW, encoding="utf-8")
                self.in_git = _InGit([self.late], [])
                self.in_git.answers = False
                self.now = [2**62]
                self.slow = RenderStamps(clock=lambda: self.now[0], kept_in=lambda: self.root / ".sessions" / "main")
                self.slow.opened_on(self.in_git)

            with it("should count a drawing with no stamp as changed by hand"):
                expect(self.slow.changed_by_hand(self.late)).to(be_true)

            # Card 6c0ce42c10d4: each render waited out git's whole timeout again.
            with it("should not ask git again while it has only just failed to answer"):
                self.slow.changed_by_hand(self.late)
                expect(self.in_git.times_asked_all).to(equal(1))

            with it("should find no hand edit in it once git answers, after the wait"):
                self.in_git.answers = True
                self.now[0] += GIT_UNANSWERED_FOR_NS
                expect(self.slow.changed_by_hand(self.late)).to(be_false)

        # Card c51ea64a8c6e: draw.io writes its top elements anew as a person saves, so the mark goes with their edit.
        with context("with a person's edit committed, whose mark draw.io dropped as they saved it"):
            with before.each:
                self.edited = self.root / "edited.drawio"
                self.edited.write_text(DrawnMark(_TOOLS_DRAW).unmarked.replace('name="shop"', 'name="my shop"'), encoding="utf-8")
                self.first.opened_on(_InGit([self.edited], []))

            with it("should count it as changed by hand"):
                expect(self.first.changed_by_hand(self.edited)).to(be_true)

            with it("should count it as changed by hand in the next server"):
                expect(_server(self.root).changed_by_hand(self.edited)).to(be_true)

            with it("should refuse to draw over it"):
                expect(lambda: self.first.write(self.edited, _TOOLS_DRAW, _BY, over=_TOOLS_DRAW)).to(raise_error(FileChangedOutside))

        with context("with a person's edit committed, whose mark no longer matches its text"):
            with it("should count it as changed by hand"):
                edited = self.root / "edited.drawio"
                edited.write_text(_TOOLS_DRAW.replace('name="shop"', 'name="my shop"'), encoding="utf-8")
                self.first.opened_on(_InGit([edited], []))
                expect(self.first.changed_by_hand(edited)).to(be_true)

        with context("with a person's edit committed to a drawing whose name ends in capitals"):
            with it("should count it as changed by hand"):
                edited = self.root / "EDITED.DRAWIO"
                edited.write_text(DrawnMark(_TOOLS_DRAW).unmarked.replace('name="shop"', 'name="my shop"'), encoding="utf-8")
                self.first.opened_on(_InGit([edited], []))
                expect(self.first.changed_by_hand(edited)).to(be_true)

        # Card e2a3eca59432: a board and a page are drawn by a tool as a drawing is, and a person's edit of each is kept
        # the same way.
        with context("with a tool's board committed, its mark holding"):
            with it("should find no hand edit in it"):
                board = self.root / "map.whiteboard"
                board.write_text(_TOOLS_BOARD, encoding="utf-8")
                self.first.opened_on(_InGit([board], []))
                expect(self.first.changed_by_hand(board)).to(be_false)

        with context("with a person's edit of a board committed"):
            with it("should count it as changed by hand"):
                board = self.root / "map.whiteboard"
                board.write_text(_TOOLS_BOARD.replace("epic.shop", "epic.till"), encoding="utf-8")
                self.first.opened_on(_InGit([board], []))
                expect(self.first.changed_by_hand(board)).to(be_true)

        with context("with a tool's page committed, its mark holding"):
            with it("should find no hand edit in it"):
                page = self.root / "cart.html"
                page.write_text(_TOOLS_PAGE, encoding="utf-8")
                self.first.opened_on(_InGit([page], []))
                expect(self.first.changed_by_hand(page)).to(be_false)

        with context("with a person's edit of a page committed"):
            with it("should count it as changed by hand"):
                page = self.root / "cart.html"
                page.write_text(_TOOLS_PAGE.replace("<p>Cart</p>", "<p>My cart</p>"), encoding="utf-8")
                self.first.opened_on(_InGit([page], []))
                expect(self.first.changed_by_hand(page)).to(be_true)

        # Card 31469da3fb10: every committed page was stamped, a page no tool ever drew among them.
        with context("with a page no tool drew committed, carrying no mark"):
            with it("should keep no stamp of it"):
                page = self.root / "notes.html"
                page.write_text("<!doctype html>\n<html><body><p>Notes</p></body></html>\n", encoding="utf-8")
                self.first.opened_on(_InGit([page], []))
                expect(self.first.kept()).not_to(have_key(page.resolve()))

        with context("the checkout not made yet, as a new ticket's worktree"):
            with it("should stamp its drawings once one is asked for"):
                late = self.root / "late.drawio"
                in_git = _InGit([late], [late])
                in_git.is_there = False
                self.first.opened_on(in_git)
                late.write_text("drawn by hand", encoding="utf-8")
                in_git.is_there = True
                expect(self.first.changed_by_hand(late)).to(be_true)

    with context("on a drawing a person changed by hand"):
        with before.each:
            self.card = '<mxCell id="{0}" value="{1}" vertex="1" parent="1"><mxGeometry x="{2}" y="0" width="9" height="9" as="geometry"/></mxCell>'
            self.page = '<mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>{}</root></mxGraphModel>'
            self.drawn = self.page.format(self.card.format("cart", "Cart", 0) + self.card.format("till", "Till", 9))

        def _changed(self, old: str, new: str) -> None:
            self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")

        with it("should read it for a write as it was last drawn, where the person put each cell, in the next server too"):
            self.first.write(self.drawing, self.drawn, _BY)
            self._changed('"Cart"', '"My Cart"')
            self._changed('x="9"', 'x="70"')
            held = _server(self.root).read(self.drawing)
            expect(('"Cart"' in held, "My Cart" in held, 'x="70"' in held)).to(equal((True, False, True)))

        with it("should keep what the person changed under what is written, and draw a part alone over it from then on"):
            self.first.write(self.drawing, self.drawn, _BY)
            self._changed('"Cart"', '"My Cart"')
            drawn = self.first.read(self.drawing).replace("Till", "Desk")
            self.first.write(self.drawing, drawn, _BY, over=self.first.read(self.drawing))
            self.first.keep_parts(self.drawing, _PARTS)
            expect([word in self.drawing.read_text(encoding="utf-8") for word in ("My Cart", "Desk", "Till")]).to(equal([True, True, False]))
            server = _server(self.root)
            expect((server.changed_by_hand(self.drawing), server.draws(self.drawing, server.read(self.drawing), _PARTS))).to(equal((False, True)))

        with it("should refuse a write when the person moved a cell after it was read"):
            self.first.write(self.drawing, self.drawn, _BY)
            self._changed('"Cart"', '"My Cart"')
            held = self.first.read(self.drawing)
            self._changed('x="9"', 'x="70"')
            expect(lambda: self.first.write(self.drawing, held, _BY, over=held)).to(raise_error(FileChangedOutside))

        with it("should tell a hand edit from what git held when the checkout was opened"):
            other = self.root / "other.drawio"
            other.write_text(DrawnMark(self.drawn).marked, encoding="utf-8")
            self.first.opened_on(_InGit([other], []))
            other.write_text(self.drawn.replace('"Cart"', '"My Cart"'), encoding="utf-8")
            expect(self.first.read(other)).to(contain('"Cart"'))

        with it("should keep no text of it once it is deleted"):
            self.first.write(self.drawing, self.drawn, _BY)
            kept = self.file.parent / LAST_DRAWN_FOLDER
            held = len(list(kept.iterdir()))
            self.drawing.unlink()
            self.first.let_go_of_deleted()
            expect((held, list(kept.iterdir()))).to(equal((1, [])))

    with context("of a class drawing whose text changed since the graph last drew it"):
        with before.each:
            card = '<UserObject label="&lt;b&gt;Explorer&lt;/b&gt;&lt;hr/&gt;{0}" id="files--explorer"><mxCell vertex="1" parent="1"><mxGeometry x="0" y="0" width="90" height="60" as="geometry"/></mxCell></UserObject>'
            page = '<mxfile host="drawn">\n<diagram id="files" name="files"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/>{}</root></mxGraphModel></diagram>\n</mxfile>'
            self.members = lambda *names: page.format(card.format("".join(f"+ {name}()&lt;br/&gt;" for name in names)))
            self.first.write(self.drawing, self.members("members"), _BY)
            self.first.opened_on(_InGit([self.drawing], []))

        with context("to a tool's draw of another checkout, as a merge of another branch brings it"):
            with before.each:
                other = self.root.parent / "other"
                other.mkdir()
                _server(other).write(other / "map.drawio", self.members("trees", "members"), _BY)
                # Taken out here as git takes it out on Windows, each line end two letters.
                self.drawing.write_bytes((other / "map.drawio").read_bytes().replace(b"\n", b"\r\n"))

            with it("should find no hand edit in it"):
                expect(self.first.changed_by_hand(self.drawing)).to(be_false)

            with it("should draw the card with every member the model has now, keeping none of the card the merge brought as a person's"):
                drawn = self.members("graph_trees", "members", "_totals")
                self.first.write(self.drawing, drawn, _BY, over=self.first.read(self.drawing))
                expect(DrawnMark(self.drawing.read_text(encoding="utf-8")).unmarked).to(equal(drawn))

            with it("should find no hand edit in it in the next server either"):
                self.first.changed_by_hand(self.drawing)
                expect(_server(self.root).changed_by_hand(self.drawing)).to(be_false)

        with context("to a person's edit made in draw.io and committed, which git holds as it is"):
            with before.each:
                self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace("+ members()", "+ members()&lt;br/&gt;+ my_note()"), encoding="utf-8")

            with it("should count it as changed by hand, also in the next server"):
                expect([self.first.changed_by_hand(self.drawing), _server(self.root).changed_by_hand(self.drawing)]).to(equal([True, True]))

            with it("should keep the line the person wrote when the model's card is drawn again"):
                drawn = self.members("members", "_totals")
                self.first.write(self.drawing, drawn, _BY, over=self.first.read(self.drawing))
                expect(self.drawing.read_text(encoding="utf-8")).to(contain("my_note"))

        with context("to a text that carries no mark, as a drawing drawn before tools marked their draws"):
            with it("should count it as changed by hand"):
                self.drawing.write_text(self.members("trees", "members"), encoding="utf-8")
                expect(self.first.changed_by_hand(self.drawing)).to(be_true)

    with context("with a line another server has not finished writing"):
        with it("should read it once it is whole"):
            line = self.file.read_bytes().splitlines(keepends=True)[-1].replace(b"map.drawio", b"plan.drawio")
            server = _server(self.root)
            with open(self.file, "ab") as kept:
                kept.write(line[:20])
            before_whole = list(server.kept())
            with open(self.file, "ab") as kept:
                kept.write(line[20:])
            expect((before_whole, list(server.kept()))).to(equal(([self.drawing.resolve()], [self.drawing.resolve(), (self.root / "plan.drawio").resolve()])))

    with context("with a line its server was stopped before it finished"):
        with before.each:
            with open(self.file, "ab") as kept:
                kept.write(self.file.read_bytes().splitlines()[-1][:20])

        with it("should keep each stamp taken since, and those before it"):
            plan = self.root / "plan.drawio"
            _server(self.root).write(plan, "drawn after")
            expect(list(_server(self.root).kept())).to(equal([self.drawing.resolve(), plan.resolve()]))

    with context("with a line that is no stamp"):
        with it("should refuse, naming the file and the line"):
            with open(self.file, "ab") as kept:
                kept.write(b'{"drawing": "map.drawio"}\n')
            expect(lambda: _server(self.root).kept()).to(raise_error(RenderStampsUnreadable, contain(RENDER_STAMPS_FILE_NAME, '{"drawing": "map.drawio"}')))

    with context("grown past the size it is written again over"):
        with before.each:
            self.kept_size = render_stamps_file._WRITTEN_AGAIN_OVER
            render_stamps_file._WRITTEN_AGAIN_OVER = 100
            self.next = _server(self.root)
            self.kept = self.next.kept()

        with after.each:
            render_stamps_file._WRITTEN_AGAIN_OVER = self.kept_size

        with it("should hold the last stamp of each drawing alone"):
            expect((len(self.file.read_bytes().splitlines()), _server(self.root).kept())).to(equal((1, self.kept)))

        with it("should still be read by the server that wrote it before"):
            self.next.write(self.drawing, "drawn by the second")
            expect(self.first.changed_by_hand(self.drawing)).to(be_false)
