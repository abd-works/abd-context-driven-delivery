"""Mamba spec for what a UX map names the story canvas's screens are drawn with (CanvasConfiguration): facts that
cannot draw the canvas as written stop the render, naming the facts and how to mend them."""

from pathlib import Path

from expects import contain, expect, raise_error
from mamba import before, context, description, it

from cdd_guidance.practices.ux.model.claude_design.map_configuration import CanvasConfiguration, CanvasFactsUnusable
from cdd_guidance.practices.ux.model.claude_design.story_screen import StoryScreen, WrittenMarkup
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap

ROOT = Path("/work/shop")
PROTOTYPE = {"component": "plan-card", "file": "prototype/plan-card.dc.html"}
VIEWS = {"entry": "src/canvas-views.tsx", "folder": "pml", "namespace": "Pml"}


def configuration(prototype_screen=None, production_views=None, view="") -> CanvasConfiguration:
    screen = {"name": "view-cart", "slug": "view-cart", "story_keys": ["[View Cart](story_tests/shop/view_cart_story.test.md#story-view-cart)"], **({"view": view} if view else {})}
    document = {"name": "Shop screens", "prototype_screen": prototype_screen or {}, "production_views": production_views or {},
                "screens": [screen]}
    return CanvasConfiguration(ROOT, JsonUxMap().parse(document))


def placed() -> dict:
    return {"view-cart": StoryScreen(title="", story="", markup=WrittenMarkup(head="", body=""), positions={})}


with description("a UX map's canvas facts") as self:
    with context("whose prototype screen needs a folder the production views are bundled into"):
        with before.each:
            self.configuration = configuration({**PROTOTYPE, "needs": {"ds/pml": "prototype/ds"}}, VIEWS, view="CartScreen")

        with it("should stop the render, naming both facts and the folder they share"):
            expect(lambda: self.configuration.screens(placed())).to(raise_error(
                CanvasFactsUnusable, contain("prototype_screen", "needs", "production_views", "ds/pml")))

    with context("whose prototype screen needs a file inside that folder"):
        with it("should stop the render too, since the bundle's folder would hold the prototype's file"):
            clashing = configuration({**PROTOTYPE, "needs": {"ds/pml/tokens.css": "prototype/ds/tokens.css"}}, VIEWS)
            expect(lambda: clashing.screens(placed())).to(raise_error(CanvasFactsUnusable, contain("ds/pml")))

    with context("whose prototype screen needs a folder of its own beside the production views' folder"):
        with it("should draw the screens"):
            apart = configuration({**PROTOTYPE, "needs": {"ds/prototype": "prototype/ds"}}, VIEWS, view="CartScreen")
            expect(list(apart.screens(placed()))).to(contain("view-cart"))

    with context("whose screen names a production view, on a map that names no production views"):
        with it("should stop the render, naming the screen, its view and the missing production_views"):
            unbundled = configuration(PROTOTYPE, view="CartScreen")
            expect(lambda: unbundled.screens(placed())).to(raise_error(
                CanvasFactsUnusable, contain("view-cart", "CartScreen", "production_views")))

        with it("should stop it too when the map names no prototype screen, rather than leaving the screen off the canvas"):
            bare = configuration(view="CartScreen")
            expect(lambda: bare.screens(placed())).to(raise_error(CanvasFactsUnusable, contain("view-cart", "production_views")))

    with context("whose prototype screen names no component"):
        with it("should stop the render, naming ux.json, the prototype_screen fact and its missing component"):
            unnamed = configuration({"file": "prototype/plan-card.dc.html"})
            expect(lambda: unnamed.prototype_screen).to(raise_error(CanvasFactsUnusable, contain("ux.json", "prototype_screen", "component")))
