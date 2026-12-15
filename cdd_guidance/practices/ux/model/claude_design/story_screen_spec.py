"""Mamba spec for a story's prototype screen, built on the fixture bar from one of three sources of markup: written from
scratch, taken from a page of an existing app, or ported from another Claude Design canvas. Its script run by Node is
in story_screen_heavy_spec.py."""

import re
import shutil
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.ux.model.claude_design.screen_artboard import ScreenArtboard
from cdd_guidance.practices.ux.model.claude_design.screen_files import ScreenFiles
from cdd_guidance.practices.ux.model.claude_design.story_screen import AppPageMarkup, ComponentPropsUnreadable, PortedCanvasMarkup, StoryScreen, WrittenMarkup
from space.session.spec_support.spec_folders import SPEC_FOLDERS


APP_PAGE = """<!doctype html>
<html><head>
<link rel="stylesheet" href="/static/css/app.css">
<style>.plan{color:red}</style>
<script src="/static/js/app.js"></script>
</head>
<body class="app"><main class="plan">{{ cart.plan }}</main><script>boot()</script></body></html>"""


def screen(markup, **more):
    return StoryScreen(
        title="Add Line To Cart",
        story="Add Line To Cart",
        markup=markup,
        positions={"sc-onemor": [{"page": "plans"}, {"page": "cart", "cartOpen": True}]},
        step_group_states={"sc-onemor": [None, {"page": "cart", "cartOpen": True}]},
        **more,
    )


with description("a story's prototype screen") as self:
    with before.all:
        self.html = screen(WrittenMarkup(head='<link rel="stylesheet" href="../styles/app.css">', body="<main>{{ cart.plan }}</main>")).html
        self.script = re.search(r"data-dc-script[^>]*>(.*)</script>", self.html, re.S).group(1)

    with context("inside the story explorer"):
        with it("should declare story, scenario, step, stepIndex, stepKind and go"):
            expect(ScreenArtboard(self.html).declared_props).to(equal({"story", "storyId", "scenario", "scenarioId", "row", "example", "step", "stepIndex", "stepKind", "go", "$preview"}))

        with it("should open on no scenario until the explorer or its fixture bar picks one, so it names none by its name"):
            expect(self.script).to(contain("return (shown && shown.name) || '';"))

    with context("loading its scenario"):
        with it("should load through the fixture bar"):
            expect(ScreenArtboard(self.html).loads_fixtures).to(equal(True))

        with it("should keep every object the scenario bound, and the repositories its Givens filled"):
            expect(self.script).to(contain("return { bound: Object.assign({}, bindings || {}), repositories: repositories || {} };"))

        with it("should hand the markup each bound object under its own name"):
            expect(self.script).to(contain("...(st.bound || {}),"))

        with it("should hand the markup the values of the outline row the explorer picked, so the screen starts from them"):
            expect(self.script).to(contain("example: this.props.example || {},"))

        with it("should hand the markup every bound object at once, the repositories, and the explorer's go"):
            expect(self.script).to(contain(r"bound: st.bound || {}," + "\n" + "repositories: st.repositories || {}," + "\n" + "example: this.props.example || {}," + "\n" + "go: this.props.go || null,"))

        with it("should load the fixtures bundle after its own stylesheets"):
            expect(self.html).to(contain('<link rel="stylesheet" href="../styles/app.css">\n<script src="../fixtures/canvas-fixtures.js"></script>'))

    with context("handing the markup the scenario and the states its step groups reach"):
        with it("should hand the markup the path of the scenario the explorer picked"):
            expect(self.script).to(contain("scenario: (this.choice() || {}).id || '',"))

        with it("should hand the markup the states of the step groups from the scenario's first to the one on show"):
            expect(self.script).to(contain("states: this.statesShown()"))

        with it("should keep each step group's own state, and none for a group that keeps none, such as the Givens"):
            expect(self.script).to(contain('return {"sc-onemor": [null, {"page": "cart", "cartOpen": true}]};'))

        with it("should leave out each group that keeps no state of its own, so the Givens reach no state"):
            expect(self.script).to(contain("return kept.slice(0, at + 1).filter(Boolean);"))

        with it("should take an outline row's own states over the outline's"):
            expect(self.script).to(contain("const kept = all[choice.id + '/' + choice.row] || all[choice.id] || [];"))

    with context("with its markup written from scratch"):
        with it("should draw that markup inside the screen's frame, which leaves every press to the markup's own controls"):
            expect(self.html).to(contain('contain: layout paint">\n<main>{{ cart.plan }}</main>\n</div>'))

        with it("should hand the markup no press that moves the explorer, so a control works on its own at any step"):
            expect(("advance" in self.script, "onClickCapture" in self.html)).to(equal((False, False)))

    with context("drawn at its own size"):
        with it("should draw its markup in a frame a phone wide, centred, at least a phone tall"):
            expect(self.html).to(contain('<div class="canvas-screen" style="box-sizing: border-box; width: 390px; min-height: 844px; margin: 0 auto;'))

        with it("should make the frame the canvas-screen size container, which the stylesheets' container rules ask"):
            expect(self.html).to(contain("container-type: inline-size; container-name: canvas-screen; contain: layout paint\""))

        with it("should draw a screen of another size in a frame of that size, and state that size to the canvas"):
            wide = screen(WrittenMarkup(head="", body="<main></main>"), width=768, height=1024)
            expect((wide.html.count("width: 768px; min-height: 1024px"), ScreenArtboard(wide.html).preview_size)).to(equal((1, (768, 1024))))

    with context("with its markup taken from a page of an existing app"):
        with before.all:
            self.page = AppPageMarkup(APP_PAGE, stylesheet_folder="../styles")
            self.app_html = screen(self.page).html

        with it("should link the page's stylesheets from the canvas's stylesheet folder"):
            expect(self.app_html).to(contain('<link rel="stylesheet" href="../styles/app.css">'))

        with it("should name the stylesheets the project copies into that folder"):
            expect(self.page.stylesheets).to(equal(("/static/css/app.css",)))

        with it("should keep the page's own styles"):
            expect(self.app_html).to(contain("<style>.plan{color:red}</style>"))

        with it("should draw the page's body without its scripts"):
            expect((self.app_html.count('<main class="plan">{{ cart.plan }}</main>'), "boot()" in self.app_html, "app.js" in self.app_html)).to(equal((1, False, False)))

    with context("with its markup ported from another Claude Design canvas"):
        with before.all:
            self.ported_html = screen(PortedCanvasMarkup(component="flow", head='<script src="../flow.js"></script>', attributes={"theme": "dark"}, size="100%,844px",
                                                         inputs=("cart",))).html

        with it("should draw the ported component with each bound object it takes, the scenario, the states and each position setting"):
            expect(self.ported_html).to(contain('<dc-import name="flow" theme="dark" cart="{{ cart }}" scenario="{{ scenario }}" states="{{ states }}" cart-open="{{ position.cartOpen }}" page="{{ position.page }}" hint-size="100%,844px"></dc-import>'))

        with it("should hand the scenario and the states once when the component names them among the bound objects it takes"):
            named = screen(PortedCanvasMarkup(component="flow", inputs=("cart", "states"))).html
            expect((named.count('states="{{ states }}"'), named.count('scenario="{{ scenario }}"'))).to(equal((1, 1)))

        with it("should load the ported component's scripts"):
            expect(self.ported_html).to(contain('<script src="../flow.js"></script>'))

    with context("with a ported component whose file declares the props it takes"):
        with before.all:
            self.folder = Path(SPEC_FOLDERS.made(prefix="story-screen-"))
            component = self.folder / "Flow.dc.html"
            component.write_text("""<x-dc></x-dc><script type="text/x-dc" data-dc-script data-props='{"cart":{"editor":null},"scenario":{"editor":null},"states":{"editor":null},"page":{"editor":null}}'></script>""", encoding="utf-8")
            self.declared_html = screen(PortedCanvasMarkup(component="flow", inputs=("cart",), files=ScreenFiles(component=component))).html

        with after.all:
            shutil.rmtree(self.folder, ignore_errors=True)

        with it("should hand it only the position settings it declares, so a setting the states now carry is dropped"):
            expect(self.declared_html).to(contain('<dc-import name="flow" cart="{{ cart }}" scenario="{{ scenario }}" states="{{ states }}" page="{{ position.page }}" hint-size="100%,100%"></dc-import>'))

        with it("should read props declared in a double-quoted attribute, its quotes written as entities"):
            component = self.folder / "Quoted.dc.html"
            component.write_text('<script type="text/x-dc" data-dc-script data-props="{&quot;page&quot;:{&quot;editor&quot;:null}}"></script>', encoding="utf-8")
            expect(PortedCanvasMarkup(component="flow", files=ScreenFiles(component=component)).declared_props()).to(equal({"page"}))

        with it("should read props whose JSON holds an apostrophe, written as an entity"):
            component = self.folder / "Apostrophe.dc.html"
            component.write_text("""<script data-props='{"page":{"label":"the person&#39;s page"}}'></script>""", encoding="utf-8")
            expect(PortedCanvasMarkup(component="flow", files=ScreenFiles(component=component)).declared_props()).to(equal({"page"}))

        with it("should refuse props that are not a JSON object, naming the component's file"):
            component = self.folder / "Listed.dc.html"
            component.write_text("""<script data-props='["page"]'></script>""", encoding="utf-8")
            expect(lambda: PortedCanvasMarkup(component="flow", files=ScreenFiles(component=component)).declared_props()).to(
                raise_error(ComponentPropsUnreadable, contain(str(component))))

        with it("should refuse props that are not JSON at all, naming the component's file"):
            component = self.folder / "Broken.dc.html"
            component.write_text("""<script data-props='{"page":'></script>""", encoding="utf-8")
            expect(lambda: PortedCanvasMarkup(component="flow", files=ScreenFiles(component=component)).declared_props()).to(
                raise_error(ComponentPropsUnreadable, contain(str(component))))

    with context("drawn in the canvas's theme"):
        with it("should hand the ported component the theme, over any it was given, and set it on the screen's frame"):
            themed = screen(PortedCanvasMarkup(component="flow", attributes={"theme": "light"}), theme="dark").html
            expect((themed.count(' theme="dark"'), 'theme="light"' in themed, themed.count('<div class="canvas-screen" data-theme="dark"'))).to(equal((1, False, 1)))

    with context("with a ported component that takes a bound object whose name is not a JavaScript name"):
        with it("should refuse it"):
            markup = PortedCanvasMarkup(component="flow", inputs=("the cart",))
            expect(lambda: StoryScreen(title="x", story="x", markup=markup, positions={}).html).to(raise_error(ValueError))
