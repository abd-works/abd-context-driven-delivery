"""What the Render action answers for one guidance, written as the fields an agent reads."""
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.render.rendered_file import RenderedFile
from cdd_guidance.actions.render.render_result import (
    AnsweredContent,
    DroppedCell,
    KeptMember,
    SavedBoard,
    SavedCode,
    SavedFile,
    SignatureDiffers,
    UnjoinedNode,
)
from cdd_guidance.actions.render.render_result import DECIDE_EACH
from harness.guidance.practice_formats import UNLINKED, Rendered
from harness.installation.data_class import data_of
from harness.markdown.format import Format
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_FILE = Path("docs/story-map.drawio")


with description("a render's result") as self:
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with it("should answer a render it saved nothing of with its format and content"):
        expect(data_of(AnsweredContent(Rendered(Format("json"), "{}")))).to(equal({"format": "json", "unlinked": "", "content": "{}"}))

    # Every link comes from the knowledge graph, so a drawing of what it holds no node of says it was drawn without any.
    with it("should say why a drawing it saved was drawn without links"):
        result = SavedFile(Rendered(Format("drawio"), "<mxfile/>", unlinked=UNLINKED), _FILE)
        expect(data_of(result)["unlinked"]).to(equal(UNLINKED))

    with it("should answer a drawing it saved with the file, and the cell only the drawing held"):
        result = SavedFile(Rendered(Format("drawio"), "<mxfile/>"), _FILE, [KeptMember(_FILE, "person-note 'Ask Dana'", ["order 'Order'"])])
        expect(data_of(result)).to(equal({
            "format": "drawio",
            "unlinked": "",
            "path": str(_FILE),
            "migrate": [{"file": str(_FILE), "kept": "person-note 'Ask Dana'", "may_have_replaced_it": ["order 'Order'"]}],
            "decide": DECIDE_EACH,
        }))

    # pml-web's systems domain model lost its inventory and mid-tier cards to a render whose result named none of them.
    with it("should answer each cell of the drawing already there that the render left out"):
        result = SavedFile(Rendered(Format("drawio"), "<mxfile/>"), _FILE, [DroppedCell(_FILE, "cart 'Cart', drawn again as cart-2")])
        expect(data_of(result)["migrate"]).to(equal([{"file": str(_FILE), "dropped": "cart 'Cart', drawn again as cart-2"}]))

    with it("should name each cell the render left out of the drawing it saved onto"):
        drawing = Path(SPEC_FOLDERS.made()) / "model.drawio"
        cell = '<mxCell id="{0}" value="Cart" vertex="1" parent="1"><mxGeometry x="20" y="40" width="120" height="60" as="geometry" /></mxCell>'
        page = '<mxfile><diagram name="Model" id="model"><mxGraphModel><root><mxCell id="0" /><mxCell id="1" parent="0" />{0}</root></mxGraphModel></diagram></mxfile>'
        drawing.write_text(page.format(cell.format("cart")), encoding="utf-8")
        saved = RenderedFile(drawing, Format("drawio")).save(Rendered(Format("drawio"), page.format(cell.format("cart-2"))))
        expect([migration.member for migration in saved.migrate]).to(equal(["cart 'Cart', drawn again as cart-2"]))

    with it("should answer a whiteboard it saved with its board and the writes that put it there"):
        result = SavedBoard(Rendered(Format("claude_artifact"), "{}"), Path("map.whiteboard"), [], "https://claude.ai/artifact/Board", [[{"op": "set", "path": "board/meta"}]], "map")
        expect(sorted(data_of(result))).to(equal(["batches", "board", "decide", "format", "migrate", "path", "publish", "title", "unlinked"]))

    with it("should answer code it saved with each file, and each member waiting to be moved"):
        migrate = [KeptMember(Path("cart.py"), "Cart.total", ["Cart.subtotal"]), SignatureDiffers(Path("cart.py"), "Cart.add", "def add(self, book):")]
        result = SavedCode(Rendered(Format("python"), "class Cart: ..."), [Path("cart.py")], migrate)
        expect(data_of(result)).to(equal({
            "format": "python",
            "unlinked": "",
            "paths": ["cart.py"],
            "migrate": [
                {"file": "cart.py", "kept": "Cart.total", "may_have_replaced_it": ["Cart.subtotal"]},
                {"file": "cart.py", "signature_differs": "Cart.add", "model_has": "def add(self, book):"},
            ],
            "decide": DECIDE_EACH,
        }))

    with it("should name the files it saved"):
        expect(SavedCode(Rendered(Format("python"), ""), [Path("a.py"), Path("b.py")], []).saved).to(equal([Path("a.py"), Path("b.py")]))

    with it("should name the member each migration is about"):
        expect([KeptMember(_FILE, "Cart").member, SignatureDiffers(_FILE, "Cart.add", "x").member]).to(equal(["Cart", "Cart.add"]))

    # Card 8171655e763e: a story map drawn again answered 1.25 MB, 75 cells kept each listing the same 105 cells the
    # render added. Each cell kept lists only the few added cells that share the most words with it.
    with context("that kept a cell of a drawing after the render added many"):
        with before.all:
            added = [f"add-story-{each} 'Add Story {each} To Board'" for each in range(20)]
            self.kept = KeptMember.from_added(_FILE, "add-file-to-practice 'Add File Or Folder To Practice'", [*added, "add-file-to-area 'Add File Or Folder To Area'"])

        with it("should name first the added cell that shares the most words with it"):
            expect(self.kept.may_have_replaced_it[0]).to(equal("add-file-to-area 'Add File Or Folder To Area'"))

        with it("should name at most five of the cells added"):
            expect(len(self.kept.may_have_replaced_it)).to(equal(5))

    with it("should name no added cell that shares no word with the cell kept"):
        expect(KeptMember.from_added(_FILE, "cart 'Cart'", ["order 'Order'"]).may_have_replaced_it).to(equal([]))

    # The person's ruling, 2026-11-22: what the source no longer holds is handed to an AI pass that decides by reading;
    # no rule tells what a render drew from what a person added, and who added or removed it plays no part.
    with it("should hand nothing to decide when it kept nothing"):
        expect(SavedFile(Rendered(Format("drawio"), "<mxfile/>"), _FILE, []).decide).to(equal(""))

    with context("that kept something the source no longer holds"):
        with it("should tell the agent to go through each entry and decide by reading it against what the source now holds"):
            expect(DECIDE_EACH).to(contain("Go through every entry of migrate", "decide by reading", "against what the source now holds"))

        with it("should name the four ways an entry can go"):
            expect(DECIDE_EACH).to(contain(
                "moved somewhere, so move it there and take the leftover out",
                "merged into something else, so fold it in and take the leftover out",
                "no longer needed, so remove it",
                "still wanted and the source is behind, so put it back in the source",
            ))

        with it("should say that who added or removed it plays no part"):
            expect(DECIDE_EACH).to(contain("who added it or who removed it plays no part"))

        with it("should say what to do with a cell the render left out"):
            expect(DECIDE_EACH).to(contain("An entry that names dropped"))

        with it("should say to ask the person where reading cannot tell"):
            expect(DECIDE_EACH).to(contain("ask the person"))

        with it("should say the entry stays where it is until it is decided"):
            expect(DECIDE_EACH).to(contain("Until you have decided an entry, it stays where it is"))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()


with description("a render that joined one of the nodes it wrote to no node of the file it was saved over") as self:
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with context("saved onto that file"):
        with it("should name the node in migrate as unjoined, with the file"):
            file = Path(SPEC_FOLDERS.made(prefix="render-unjoined-")) / "story-map.md"
            file.write_text("# (E) Sell Books\n", encoding="utf-8")
            saved = RenderedFile(file, Format("markdown")).save(Rendered("markdown", "# (E) Sell Books\n", unjoined=("Pay For Order",)))
            expect(data_of(saved)["migrate"]).to(equal([data_of(UnjoinedNode(file, "Pay For Order"))]))

        with it("should tell the agent how to decide an unjoined entry"):
            expect(DECIDE_EACH).to(contain("An entry that names unjoined"))

    with context("answered by a worker process"):
        with it("should read back the nodes it joined to nothing"):
            answered = Rendered("markdown", "text", unjoined=("Pay For Order",)).answer
            expect(Rendered.from_data(answered).unjoined).to(equal(("Pay For Order",)))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()
