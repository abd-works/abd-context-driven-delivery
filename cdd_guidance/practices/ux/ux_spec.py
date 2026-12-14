"""BDD spec for Ux generator - fidelity defaults, transform, ensure_javascript."""

import inspect
import shutil
import sys
from types import SimpleNamespace
from pathlib import Path

from expects import be, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("tools", "cdd_guidance/practices", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import cdd_guidance.practices  # noqa: F401
import cdd_guidance.patterns  # noqa: F401  (registers lern_domain_driven, which a session can overlay)
from cdd_guidance.practices.ux.model.claude_design import project_story_canvas
from cdd_guidance.practices.ux.model.claude_design.project_story_canvas import FixturesNotBuilt
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.ux import Ux, UxOutsideSession, ViewNotRendered
from cdd_guidance.practices.ux.model.nodes import Control, Region, Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from space.session.sessions import Sessions
from harness.drawio import DrawioFile
from harness.guidance.practice_formats import Rendered
from harness.markdown.format import Format, SourceDocument
from harness.mcp.mcp_annotations import LongCall, Mcp
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A story map small enough to render in an example: one epic holding one story.
_STORY_MAP = "# Story Map\n\n## Epic: Sign Up\n\n- Story: Enter Email\n"
# A story map the story canvas reads from the Stories practice's root: one epic holding one story.
_CANVAS_STORY_MAP = "# (E) Place Order\n## (S) Customer --> Order Plan\n"


class UxJsonSample:
    def render(self) -> str:
        ux_map = UxMap.create(name="demo")
        ux_map.scope = "Place New Order"
        screen = Screen("Catalog", 0)
        screen.apply_layout("stack")
        ux_map.append_screen(screen)
        return JsonUxMap.create().render(ux_map)


class _FixturesThatBuild:
    """A pattern's fixtures builder whose runtime check passes."""

    def check(self) -> None:
        return None


class _CanvasDrawn:
    """A story canvas that records, in drawn, whether the classes its steps name were read when it rendered."""

    def __init__(self, drawn: list, made: dict, pages: list | None = None) -> None:
        self._drawn = drawn
        self._classes_read = made["classes_read"]
        self.pages = pages or []

    def render(self) -> "_CanvasDrawn":
        self._drawn.append(self._classes_read)
        return self

    def summary(self) -> str:
        return "rendered"


with description("Ux fidelity and format defaults"):
    with context("Ux constructed with fidelity ia"):
        with before.each:
            self.ux = Ux(fidelity="ia")

        with it("should work in the UX map, its current group"):
            expect(self.ux.format).to(equal("json"))

        with it("should retain fidelity ia"):
            expect(self.ux.fidelities.current.name).to(equal("ia"))

    with context("Ux constructed with fidelity mockup"):
        with before.each:
            self.ux = Ux(fidelity="mockup")

        with it("should default format to html"):
            expect(self.ux.format).to(equal("html"))

        with it("should retain fidelity mockup"):
            expect(self.ux.fidelities.current.name).to(equal("mockup"))

    with context("Ux constructed with fidelity front_end_code"):
        with before.each:
            self.ux = Ux(fidelity="front_end_code")

        with it("should default to typescript, a format the fidelity writes"):
            expect(self.ux.format).to(equal("typescript"))

    with context("at each of its fidelities"):
        with it("should default to a format that fidelity writes"):
            strays = [fidelity.name for fidelity in Ux().fidelities if fidelity.own_format.name not in fidelity.outputs]
            expect(strays).to(equal([]))

    # A file list and the graph tree show the files a fidelity declares, so a file no fidelity declares is shown nowhere.
    with context("with the files a UX project holds beside its mockup"):
        with it("should hold the mockup's drawing in the epic's .context as the mockup's file"):
            expect(Ux().fidelities["mockup"].declared.includes("bookshop/.context/buy-a-book.drawio", "drawio")).to(equal(True))

        with it("should hold the mockup's design canvas as the mockup's Claude artifact"):
            expect(Ux().fidelities["mockup"].declared.includes("design-canvas/version-1/project/canvas.json", "claude_artifact")).to(equal(True))

        with it("should hold the information architecture's board beside its drawing"):
            expect(Ux().fidelities["ia"].outputs["claude_artifact"]).to(equal("{epic}/.context/information-architecture.whiteboard"))

        with it("should hold the UX map's ux-map.json in an epic's folder as the information architecture's file"):
            expect(Ux().fidelities["ia"].declared.includes("bookshop/ux-map.json", "json")).to(equal(True))

        with it("should hold the UX map's ux/ux.json as the information architecture's file"):
            expect(Ux().fidelities["ia"].declared.includes("ux/ux.json", "json")).to(equal(True))

        with it("should offer the drawing and the design canvas as formats a person picks for the mockup"):
            outputs = Ux().fidelities["mockup"].outputs
            expect(("drawio" in outputs, "claude_artifact" in outputs)).to(equal((True, True)))

        with it("should hold a view written in TypeScript as the front end code's file"):
            expect(Ux().fidelities["front_end_code"].declared.includes("bookshop/src/CartView.tsx", "typescript")).to(equal(True))

        with it("should hold a view written in JavaScript as the front end code's file"):
            expect(Ux().fidelities["front_end_code"].declared.includes("bookshop/src/CartView.jsx", "javascript")).to(equal(True))

    with context("Ux constructed with an unsupported fidelity"):
        with it("should raise ValueError"):
            expect(lambda: Ux(fidelity="nope")).to(raise_error(ValueError))

    with context("Ux constructed with an unsupported format"):
        with it("should raise ValueError"):
            expect(lambda: Ux(fidelity="ia", format="yaml")).to(raise_error(ValueError))


with description("Ux transform tool"):
    with context("transform from json to markdown"):
        with before.each:
            self.ux = Ux(fidelity="ia")
            self.result = self.ux.render(
                format="markdown",
                content=UxJsonSample().render(),
                source="json",
            )

        with it("should return a dict"):
            expect(isinstance(self.result, Rendered)).to(be_true)

        with it("should set format to markdown"):
            expect(self.result.format).to(equal("markdown"))

        with it("should render markdown content that names the scope"):
            expect("Place New Order" in self.result.content).to(be_true)

    with context("transform with an unsupported source format"):
        with it("should raise ValueError"):
            expect(
                lambda: Ux().render("json", "{}", source="yaml")
            ).to(raise_error(ValueError))


with description("a mockup rendered to its board and back"):
    with before.each:
        self.link = "[Browse Product Catalog › Products are listed](#order/browse-product-catalog/products-are-listed)"
        ux_map = UxMap.create(name="demo")
        screen = Screen("Catalog", 0)
        region = Region("product list", 0)
        control = Control("Products", 0)
        control.show_scenario(self.link)
        region.append_control(control)
        screen.append_region(region)
        ux_map.append_screen(screen)
        self.ux = Ux(fidelity="mockup")
        board = self.ux.render("claude_artifact", JsonUxMap.create().render(ux_map), source="json").content
        self.back = JsonUxMap.create().parse(self.ux.render("json", board, source="claude_artifact").content)

    with it("should keep the scenario a control serves, with the place it is written at"):
        expect(self.back.screens[0].regions[0].controls[0].scenario_keys).to(equal([self.link]))


with description("a front-end view rendered to another format"):
    with before.each:
        self.ux = Ux(fidelity="front_end_code")
        self.typed = "export function CheckoutView({ total }: { total: number }): JSX.Element {\n  return <main>Total: {total}</main>;\n}\n"
        self.untyped = "export function CheckoutView({ total }) {\n  return <main>Total: {total}</main>;\n}\n"

    with context("from typescript to javascript"):
        with it("should be the same view with its type annotations dropped"):
            expect(self.ux.render("javascript", self.typed, source="typescript")).to(equal(Rendered("javascript", self.untyped)))

    with context("from javascript to typescript"):
        with it("should be the view as it is written, with no type annotation made up for it"):
            expect(self.ux.render("typescript", self.untyped, source="javascript")).to(equal(Rendered("typescript", self.untyped)))

    with context("from typescript with no source format named, at the fidelity that works in typescript"):
        with it("should read it as typescript"):
            expect(self.ux.render("javascript", self.typed).content).to(equal(self.untyped))

    with context("that starts with a brace, as a JSON document does"):
        with it("should still be read as a view"):
            view = "{\n  const total = 1;\n}\nexport function CartView() {\n  return <p>Cart</p>;\n}\n"
            expect(self.ux.render("javascript", view, source="typescript").content).to(equal(view))

    with context("to a format of the UX map"):
        with it("should refuse it, since no UX map is read from a view, naming both formats"):
            expect(lambda: self.ux.render("drawio", self.typed)).to(
                raise_error(ViewNotRendered, "A front-end view is rendered between typescript and javascript only: no render makes drawio from typescript.")
            )

    with context("from a mockup page to typescript"):
        with it("should refuse it, since no view is written from a UX map"):
            def render():
                self.ux.render("typescript", "<html></html>", source="html")

            expect(render).to(raise_error(ViewNotRendered, "A front-end view is rendered between typescript and javascript only: no render makes typescript from html."))


with description("Ux ensure_javascript tool"):
    with context("with Ux working in no session"):
        with it("should refuse it as a Ux with no practices of its own"):
            expect(
                lambda: Ux().ensure_javascript("stories", "markdown", "")
            ).to(raise_error(UxOutsideSession))

    with context("with Ux working in a session"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="ux-"))
            (self.project / ".git").mkdir()
            sessions = Sessions(self.project)
            self.session = sessions.opened.open(sessions.create("alpha", self.project), "")
            self.ux = self.session.practices["ux"].guidance

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should get the JavaScript from that session's own Stories practice"):
            stories = self.session.practices["stories"].guidance
            expect(self.ux.ensure_javascript("stories", "markdown", _STORY_MAP)).to(equal(stories.render("javascript", _STORY_MAP, source="markdown")))

        with context("finding its root while nobody chose one"):
            with it("should write under ux in the session's root while no folder holds a UX map or a design canvas"):
                expect(self.session.practices["ux"].folder).to(equal(self.session.work_root / "ux"))

            with it("should write under the folder holding the project's UX map"):
                (self.project / "apps" / "web" / "screens").mkdir(parents=True)
                (self.project / "apps" / "web" / "screens" / "ux.json").write_text("{}", encoding="utf-8")
                expect(self.session.practices["ux"].folder).to(equal(self.session.work_root / "apps" / "web" / "screens"))

            with it("should write under the folder holding the project's design canvas"):
                (self.project / "design" / "design-canvas").mkdir(parents=True)
                expect(self.session.practices["ux"].folder).to(equal(self.session.work_root / "design"))

            with it("should write under the folder the project's config names, wherever the UX map is"):
                (self.project / "design" / "design-canvas").mkdir(parents=True)
                (self.project / "screens").mkdir()
                self.session.context_config.update(practice_folders={"ux": "screens"})
                expect(self.session.practices["ux"].folder).to(equal(self.session.work_root / "screens"))

            # A ticket's worktree is not there until it is opened, and not after it is removed, yet the board reads the
            # ticket's practices in both moments.
            with context("while the session's root is not there"):
                with before.each:
                    self.session.workpath = self.project / "gift-cards"

                with it("should write under ux in the session's root"):
                    expect(self.session.practices["ux"].folder).to(equal(self.session.work_root / "ux"))

                with it("should find the folder holding the design canvas once the root is there"):
                    _ = self.session.practices["ux"].folder
                    (self.project / "gift-cards" / "design" / "design-canvas").mkdir(parents=True)
                    expect(self.session.practices["ux"].folder).to(equal(self.session.work_root / "design"))

        with context("rendering the story canvas"):
            with before.each:
                stories = self.session.practices["stories"].folder
                (stories / ".context").mkdir(parents=True, exist_ok=True)
                (stories / ".context" / "story-map.md").write_text(_CANVAS_STORY_MAP, encoding="utf-8")
                ux_root = self.session.practices["ux"].folder
                ux_root.mkdir(parents=True, exist_ok=True)
                (ux_root / "ux.json").write_text('{"name": "Shop", "screens": []}', encoding="utf-8")

            with it("should stop, rendering nothing, when the session overlays no pattern that builds canvas fixtures"):
                expect(lambda: self.ux.render_story_canvas()).to(raise_error(FixturesNotBuilt, contain("No pattern the session overlays")))
                expect((self.session.practices["ux"].folder / "design-canvas" / "version-1" / "project" / "canvas.json").exists()).to(equal(False))

            with it("should stop with the pattern's runtime check when the project's step library lacks the story runtime"):
                self.session.choose_overlays(["lern_domain_driven"])
                expect(lambda: self.ux.render_story_canvas()).to(raise_error(FixturesNotBuilt, contain("story-test.ts")))

            with it("should stop before it makes the session's graph current, so a render that stops reads no graph"):
                made_current = []
                self.session.session_graph.current_drawing = lambda practices, call=None: made_current.append(call)
                expect(lambda: self.ux.render_story_canvas()).to(raise_error(FixturesNotBuilt))
                expect(made_current).to(equal([]))

            # With no saved graph, Stories and UX are read first and the classes the steps name with the rest after them.
            with context("while the classes its steps name are still being read with the rest of the graph"):
                with before.each:
                    self.drawn = []
                    self.after_rest = []
                    self.rest_held = False
                    self.ux._canvas_fixtures = lambda root: _FixturesThatBuild()
                    graph = self.session.session_graph
                    graph.current_drawing = lambda practices, call=None: self.rest_held
                    graph.after_rest = self.after_rest.append
                    self.kept_canvas = project_story_canvas.ProjectStoryCanvas
                    self.page = self.session.practices["ux"].folder / "design-canvas" / "version-1" / "project" / "screens" / "cart.dc.html"
                    self.page.parent.mkdir(parents=True, exist_ok=True)
                    self.page.write_text("<html><body>Cart</body></html>\n", encoding="utf-8")
                    project_story_canvas.ProjectStoryCanvas = lambda **made: _CanvasDrawn(self.drawn, made, [self.page])
                    self.ux.render_story_canvas()

                with after.each:
                    project_story_canvas.ProjectStoryCanvas = self.kept_canvas

                with it("should render the canvas from Stories and UX, its classes left out"):
                    expect(self.drawn).to(equal([False]))

                # Card 3ea25f483991: a fidelity lists a page in a render format only when a UX render stamped it.
                with it("should list the screen page it wrote at mockup, stamped as mockup's render drew it"):
                    written = self.session.practice("ux").fidelities["mockup"].session_output.written
                    expect(written.holds(self.page)).to(be_true)

                with context("that the rest of the graph is read"):
                    with before.each:
                        self.rest_held = True
                        for then in self.after_rest:
                            then()

                    with it("should render the canvas again with its classes"):
                        expect(self.drawn).to(equal([False, True]))


with description("the UX practice's render_story_canvas on MCP"):
    with before.each:
        self.published = {tool.mcp_name: tool for tool in Ux(fidelity="mockup").tools_published_to(Mcp)}

    with it("should be in the MCP catalogue as ux.render_story_canvas"):
        expect(list(self.published)).to(contain("ux.render_story_canvas"))

    with it("should be a long call, since it builds the fixtures and makes the graph current"):
        expect(LongCall.annotates(self.published["ux.render_story_canvas"].callable)).to(be_true)

    with it("should name no project's own folder in what it tells the agent"):
        expect(Ux.render_story_canvas.__doc__).not_to(contain("C:/dev"))

    with it("should take new_version, off unless asked, to render a new version beside the live canvas"):
        expect(inspect.signature(Ux.render_story_canvas).parameters["new_version"].default).to(equal(False))

    # The server serves a Ux of its own that no session works in; each call works on the Ux of the call's session.
    with context("served to a call"):
        with before.each:
            self.project = Path(SPEC_FOLDERS.made(prefix="ux-"))
            (self.project / ".git").mkdir()
            sessions = Sessions(self.project)
            self.session = sessions.opened.open(sessions.create("alpha", self.project), "")
            self.served = Ux(fidelity="mockup")

        with after.each:
            shutil.rmtree(self.project, ignore_errors=True)

        with it("should answer the call with the Ux of the session the call's chat has open"):
            call = SimpleNamespace(arguments={}, session=self.session)
            expect(self.served.for_call(call)).to(be(self.session.practices["ux"].guidance))

        with it("should answer a call in no session with the served Ux itself"):
            call = SimpleNamespace(arguments={}, session=None)
            expect(self.served.for_call(call)).to(be(self.served))


with description("Ux contexts instruction"):
    with context("the contexts section is expanded"):
        with before.each:
            self.ux = Ux(fidelity="ia")
            self.contexts = self.ux.scoped_markdown

        with it("should return non-empty prose"):
            expect(len(self.contexts) > 0).to(be_true)


_UX_CONTEXT = (
    "# UX context\n\n"
    "Scope: Browse Books, Fill Cart\n\n"
    "## Invariants\n- A Cart Line shows one Book and its quantity.\n\n"
    "## Notes\n- A Customer reaches the Cart from every screen through the Main Nav.\n"
)
_IA_DRAWING = (
    '<mxfile host="drawio-ux"><diagram id="site-map" name="Site Map"><mxGraphModel><root>'
    '<mxCell id="0"/><mxCell id="1" parent="0"/>'
    '<mxCell id="2" value="Book List" style="rounded=1;" vertex="1" parent="1"><mxGeometry x="40" y="40" width="200" height="48" as="geometry"/></mxCell>'
    '<mxCell id="3" value="Cart" style="rounded=1;" vertex="1" parent="1"><mxGeometry x="300" y="40" width="200" height="48" as="geometry"/></mxCell>'
    '<mxCell id="4" value="View cart" style="html=1;" edge="1" source="2" target="3" parent="1"><mxGeometry relative="1" as="geometry"/></mxCell>'
    "</root></mxGraphModel></diagram></mxfile>"
)


def _cells_of(drawing: str) -> list:
    """Each cell a drawing draws, by its id, words and style."""
    return [(cell.id, cell.label, cell.style.text) for cell in DrawioFile.from_text(drawing).whole.cells if cell.is_vertex or cell.is_edge]


with description("a UX map rendered over the other file its fidelity keeps"):
    with before.each:
        self.ux = Ux(fidelity="ia")

    with context("from its drawing, which holds no scope or notes, over the UX context a person wrote"):
        with before.each:
            self.result = self.ux.render("markdown", _IA_DRAWING, source="drawio", previous=_UX_CONTEXT)

        with it("should keep the scope, the invariants, and the notes the UX context holds"):
            expect(self.result.content).to(equal(_UX_CONTEXT))

    with context("from its UX context, which holds no screens, over the drawing a person made"):
        with before.each:
            self.result = self.ux.render("drawio", _UX_CONTEXT, source="markdown", previous=_IA_DRAWING)

        with it("should keep the drawing with its screens and transitions"):
            expect(_cells_of(self.result.content)).to(equal(_cells_of(_IA_DRAWING)))

        with it("should keep the UX context it was rendered from hidden in the drawing"):
            expect(DrawioFile.from_text(self.result.content).kept_document).to(equal(SourceDocument(Format("markdown"), _UX_CONTEXT)))

    with context("from a map that holds its own scope, over the UX context a person wrote"):
        with before.each:
            self.result = self.ux.render("markdown", UxJsonSample().render(), source="json", previous=_UX_CONTEXT)

        with it("should write the map's scope"):
            expect("Scope: Place New Order" in self.result.content).to(be_true)

        with it("should keep the invariants the map does not hold"):
            expect("- A Cart Line shows one Book and its quantity." in self.result.content).to(be_true)
