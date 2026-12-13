"""The Story Demo of an HTML mockup in a real browser: the mockup HtmlUxMap renders, its Story Demo scripts served from
/practices/ux/story-demo and its story module beside it, carrying each story's and scenario's path in its
`// id:` comments. The explorer plays a story and a scenario by path, marks the running step, and shows the screens
the tree shows the story on; story-demo.spec.js and screen-tree.spec.js prove the same logic in Node, and this proves
that the page reads the paths from the module's source and plays by them.

Card ff7965954e8a (8b: no link by matching names or words)."""

import functools
import shutil
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it
from playwright.sync_api import sync_playwright

from cdd_guidance.practices.stories.model.story_tree import KEY_SEPARATOR
from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, StepType, Story, StoryMap
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.nodes import Region, Screen, StoryDemoControl, StoryStep
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import made, path_of
from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

SHOWN_MILLISECONDS = 5000
_PRACTICES = Path(__file__).resolve().parents[2]
_STORY_MODULE = "stories/shop.js"
# The names the story module's code gives two of the map's nodes, which it was written with before they were renamed on
# the story map: only their paths join them, so a Story Demo that matched names would play neither.
_CODE_NAMES = {"Pay For Cart": "Pay The Cart", "Pay in cash": "Pay with cash"}
# The path of the story map's one epic, under which each story and scenario is found by its kebab name.
_EPIC = "shop"


def _story_map(graph: Graph) -> StoryMap:
    """Browse Catalog, shown on the Catalog, and Pay For Cart, with two scenarios, shown on the Cart."""
    story_map = StoryMap(graph=graph)
    shop = Epic("Shop", 0)
    browse = Story("Browse Catalog", 0)
    listed = Scenario("List the products", 0)
    for order, (text, kind) in enumerate((("the shop has products", StepType.GIVEN), ("the Customer opens the catalog", StepType.WHEN))):
        listed.steps.append(Step(text, kind, order))
    browse.scenarios.append(listed)
    pay = Story("Pay For Cart", 1)
    for index, (name, words) in enumerate((("Pay by card", "card"), ("Pay in cash", "cash"))):
        scenario = Scenario(name, index)
        scenario.steps.append(Step(f"the cart is ready for {words}", StepType.GIVEN, 0))
        scenario.steps.append(Step(f"the Customer pays by {words}", StepType.WHEN, 1))
        pay.scenarios.append(scenario)
    shop.stories.extend((browse, pay))
    story_map.epics.append(shop)
    return story_map


def _module(story_map: StoryMap) -> str:
    """The story module as Stories writes JavaScript: each story and scenario line carries its path; two carry the
    names the code was written with (*_CODE_NAMES*)."""
    lines = ['import { scenario, story } from "/practices/ux/story-demo/play-dual-runner/story-test-core.js";']
    for story in story_map.epics[0].stories:
        lines.append(f"export function create{story.name.replace(' ', '')}Story(_mode) {{")
        lines.append(f"  story({_CODE_NAMES.get(story.name, story.name)!r}, () => {{  // id:{path_of(_EPIC, story.name)}")
        for scenario in story.scenarios:
            lines.append(f"    scenario({_CODE_NAMES.get(scenario.name, scenario.name)!r}, ({{ given, when, then, expose }}) => {{  // id:{path_of(_EPIC, KEY_SEPARATOR.join((story.name, scenario.name)))}")
            for step in scenario.steps:
                lines.append(f"      {step.step_type.value.lower()}({step.text!r}, () => {{}});")
            lines.append("      expose(() => ({}));")
            lines.append("    });")
        lines.append("  });")
        lines.append("}")
    return "\n".join(lines) + "\n"


def _mockup(story_map: StoryMap, graph: Graph) -> str:
    """The Catalog and the Cart, each showing its story; the Cart's Pay control runs Pay by card's When."""
    ux_map = UxMap.create(graph)
    ux_map.name = "shop"
    ux_map.story_references = [_STORY_MODULE]
    browse, pay = story_map.epics[0].stories
    catalog = made(Screen, "Catalog", 0, slug="catalog")
    catalog.show_story(browse)
    cart = made(Screen, "Cart", 1, slug="cart")
    cart.show_story(pay)
    card = pay.scenarios[0]
    region = made(Region, "payment", 0, area="body")
    region.append_control(made(StoryDemoControl, "Pay", 0, control_type="button", label="Pay", bound_field="", story_steps=StoryStep.from_values([
        {"kind": "when", "label": card.steps[1].text, "step": f"[Pay For Cart › Pay by card › {card.steps[1].text}](#{path_of(_EPIC, KEY_SEPARATOR.join((pay.name, card.name)))}/step-2)"}])))
    cart.append_region(region)
    for screen in (catalog, cart):
        ux_map.append_screen(screen)
    return HtmlUxMap.create().render(ux_map)


class _Handler(SimpleHTTPRequestHandler):
    """Serves /practices/ from the CDD practices folder, as the mockup names its Story Demo scripts, and the rest from
    the mockup's own folder."""

    def translate_path(self, path: str) -> str:
        if path.startswith("/practices/"):
            return str(_PRACTICES / path[len("/practices/"):].split("?")[0])
        return super().translate_path(path)

    def log_message(self, *_args) -> None:
        pass


class MockupInBrowser:
    """The shop's mockup served for real and open in a headless browser."""

    def __init__(self) -> None:
        graph = Graph()
        self.story_map = _story_map(graph)
        self._folder = Path(SPEC_FOLDERS.made(prefix="story-demo-e2e-"))
        (self._folder / "shop.html").write_text(_mockup(self.story_map, graph), encoding="utf-8")
        (self._folder / _STORY_MODULE).parent.mkdir(parents=True)
        (self._folder / _STORY_MODULE).write_text(_module(self.story_map), encoding="utf-8")
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(_Handler, directory=str(self._folder)))
        threading.Thread(target=self._server.serve_forever, daemon=True).start()
        self._playwright = sync_playwright().start()
        self._browser = self._playwright.chromium.launch()
        self.page = self._browser.new_page(viewport={"width": 1600, "height": 900})
        self.errors: list[str] = []
        self.page.on("pageerror", lambda error: self.errors.append(str(error)))
        self.page.goto(f"http://127.0.0.1:{self._server.server_address[1]}/shop.html")
        self.page.locator("#explorer-tree li").first.wait_for(timeout=SHOWN_MILLISECONDS)

    def shown_screens(self) -> list[str]:
        return self.page.locator("#mockup .screen:not([hidden])").evaluate_all("screens => screens.map(s => s.dataset.slug)")

    def click_label(self, kind: str, name: str) -> None:
        self.page.get_by_role("button", name=f"{kind} {name}", exact=True).first.click()

    def current(self, kind: str) -> list[str]:
        return self.page.locator(f"#explorer-tree li.{kind}-node.current > button.node-label").evaluate_all("labels => labels.map(l => l.textContent.trim())")

    def current_step(self) -> list[str]:
        return self.page.locator("#explorer-tree li.step.current").evaluate_all("steps => steps.map(s => s.textContent.trim())")

    def close(self) -> None:
        self._browser.close()
        self._playwright.stop()
        self._server.shutdown()
        shutil.rmtree(self._folder, ignore_errors=True)


with description("the Story Demo of an HTML mockup, in a real browser") as self:
    with before.all:
        self.mockup = MockupInBrowser()

    with after.all:
        self.mockup.close()

    with it("should open on the first story of the module, showing only the screen the tree shows it on"):
        expect(self.mockup.shown_screens()).to(equal(["catalog"]))

    with it("should mark the story it plays as current by its path"):
        expect(self.mockup.current("story")).to(equal(["Browse Catalog"]))

    with it("should play the story the explorer opens, by its path though its code names it otherwise, and show the screen the tree shows it on"):
        self.mockup.click_label("Screen", "cart")
        self.mockup.click_label("Story", "Pay For Cart")
        expect((self.mockup.current("story"), self.mockup.shown_screens())).to(equal((["Pay For Cart"], ["cart"])))

    with it("should play the scenario the explorer opens, by its path though its code names it otherwise, and mark it current"):
        self.mockup.click_label("Scenario", "Pay in cash")
        expect(self.mockup.current("scenario")).to(equal(["Pay in cash"]))

    with it("should mark the running step of that scenario current as it plays"):
        self.mockup.page.locator("[data-play-next]").click()
        self.mockup.page.locator("[data-play-next]").click()
        expect(self.mockup.current_step()).to(equal(["when the Customer pays by cash"]))

    with it("should raise no error in the page"):
        expect(self.mockup.errors).to(equal([]))
