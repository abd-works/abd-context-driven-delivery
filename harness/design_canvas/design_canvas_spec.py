"""Mamba spec for a Claude Design canvas: pages and boards become canvas.json; artboards land under project/."""

import json
from pathlib import Path

from mamba import after, before, context, description, it
from expects import contain, equal, expect, have_keys, raise_error

from harness.design_canvas.canvas import Artboard, CanvasJsonUnreadable, DesignCanvas, Place, artboard_stem, text_on_canvas
from harness.annotations.name import Name
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_LOOK = {"fill": "#000", "stroke": "#111", "color": "#fff", "size": 12, "weight": 400, "font": "Inter", "extra": ""}


with description("Design canvas") as self:
    with before.each:
        self.canvas = DesignCanvas("Story Map")
        self.canvas.add_page("story-map", "Story map")
        self.canvas.add_page("screens", "Screens")
        self.canvas.add(Artboard("Story map", 100, 100, "<map>", "", "", name="Main.dc.html"), {"x": 0, "y": 0, "page": "story-map"})
        self.canvas.place("screens/pick-number.dc.html", {"x": 0, "y": 1100, "page": "screens"})

    with context("its files"):
        with it("writes the artboards it was given text for, and canvas.json"):
            expect(self.canvas.files()).to(have_keys("project/Main.dc.html", "project/canvas.json"))
            expect(list(self.canvas.files())).to(equal(["project/Main.dc.html", "project/canvas.json"]))

        with it("places every board, in the order added, and launches on the first page"):
            canvas = json.loads(self.canvas.files()["project/canvas.json"])
            expect(canvas["order"]).to(equal(["Main.dc.html", "screens/pick-number.dc.html"]))
            expect(canvas["launch"]).to(equal({"view": "canvas", "page": "story-map"}))
            expect([page["name"] for page in canvas["pages"]]).to(equal(["Story map", "Screens"]))

    with context("that launches in play mode on one of its artboards"):
        with it("opens that artboard focused, on its page, as a link from outside the canvas finds it"):
            self.canvas.launch_in_play("screens/pick-number.dc.html")
            canvas = json.loads(self.canvas.files()["project/canvas.json"])
            expect(canvas["launch"]).to(equal({"view": "focused", "page": "screens", "file": "screens/pick-number.dc.html"}))

    with context("artboard names"):
        with it("names a dc-import by the file's stem, and its live flag in camel case"):
            expect(artboard_stem("screens/verify-ported-number.dc.html")).to(equal("verify-ported-number"))
            expect(Name("verify-ported-number").camel).to(equal("verifyPortedNumber"))


with description("a design canvas made with its project folder"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.project = Path(SPEC_FOLDERS.made(prefix="canvas-"))
        (self.project / "screens").mkdir()
        (self.project / "screens" / "plan.dc.html").write_text(
            '<script src="./support.js"></script>\n<link rel="stylesheet" href="../styles/app.css">\n'
            '<script src="../ds/app/bundle.js"></script>\n<script src="../screens.js"></script>',
            encoding="utf-8",
        )
        self.canvas = DesignCanvas("Story Map", self.project)

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should list the artboards already in a folder of the project"):
        expect(self.canvas.project.artboards_in("screens")).to(equal(["screens/plan.dc.html"]))

    with it("should name the stylesheets those artboards link"):
        expect(self.canvas.project.stylesheets_linked_by(["screens/plan.dc.html"])).to(equal(["../styles/app.css"]))

    with it("should name the scripts those artboards load, leaving out the canvas's own support.js"):
        expect(self.canvas.project.scripts_linked_by(["screens/plan.dc.html"])).to(equal(["../ds/app/bundle.js", "../screens.js"]))

    with it("should hold no file the project does not have"):
        expect(self.canvas.project.size_of("shots/missing.png")).to(equal(None))


with description("a zoomable artboard"):
    with before.each:
        self.text = Artboard("Story map", 2400, 1200, "<map>", "", "", zoomable=True).text

    with it("should fit the whole artboard into its frame when its middle zoom button is pressed"):
        expect('aria-label="Fit to window"' in self.text).to(equal(True))
        expect('onClick="{{zoomFit}}"' in self.text and ": this.fitted())" in self.text).to(equal(True))

    with it("should go back to actual size when its middle zoom button is pressed while the artboard already fits"):
        expect("? 1 : this.fitted()" in self.text).to(equal(True))

    with it("should measure the fit from its frame against its own width and height"):
        expect("Math.min(window.innerWidth / 2400, window.innerHeight / 1200)" in self.text).to(equal(True))


def _redrawn(project: Path) -> dict:
    """The canvas.json a render draws again over project, placing the story map and one screen where it always does."""
    canvas = DesignCanvas("Story Map", project)
    canvas.add_page("story-map", "Story map")
    canvas.add_page("screens", "Screens")
    canvas.add(Artboard("Story map", 100, 100, "<map>", "", "", name="Main.dc.html"), {"x": 0, "y": 0, "w": 100, "h": 100, "page": "story-map"})
    canvas.place("screens/plan.dc.html", {"x": 0, "y": 1100, "w": 390, "h": 844, "page": "screens", "title": "Plan"})
    return json.loads(canvas.files()["project/canvas.json"])


with description("a design canvas drawn again over a canvas.json people edited"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.project = Path(SPEC_FOLDERS.made(prefix="canvas-"))
        (self.project / "screens").mkdir()
        (self.project / "screens" / "plan.dc.html").write_text("<plan>", encoding="utf-8")
        (self.project / "screens" / "removed.dc.html").write_text("<removed>", encoding="utf-8")
        (self.project / "person-note.dc.html").write_text("<note>", encoding="utf-8")
        (self.project / "canvas.json").write_text(json.dumps({
            "pages": [{"id": "story-map", "name": "Story map"}, {"id": "screens", "name": "Screens"}, {"id": "ideas", "name": "Ideas"},
                      {"id": "screen-removed", "name": "Removed"}, {"id": "empty", "name": "Empty"}],
            "boards": {"Main.dc.html": {"x": 0, "y": 0, "w": 90, "h": 90, "page": "story-map"},
                       "screens/plan.dc.html": {"x": 55555, "y": 77, "w": 390, "h": 844, "page": "screens", "title": "Plan"},
                       "person-note.dc.html": {"x": 1, "y": 1, "w": 100, "h": 100, "page": "ideas", "title": "My note"},
                       "context/gone.dc.html": {"x": 5, "y": 5, "w": 10, "h": 10, "page": "screens"},
                       "screens/removed.dc.html": {"x": 9, "y": 9, "w": 390, "h": 844, "page": "screen-removed", "title": "Removed"}},
            "order": ["Main.dc.html", "screens/plan.dc.html", "person-note.dc.html", "context/gone.dc.html", "screens/removed.dc.html"],
            "notes": {"n1": {"text": "person note"}},
            "designSystems": [{"id": "abd"}],
        }), encoding="utf-8")
        self.redrawn = _redrawn(self.project)

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should keep a board where people moved it"):
        expect({key: self.redrawn["boards"]["screens/plan.dc.html"][key] for key in ("x", "y")}).to(equal({"x": 55555, "y": 77}))

    with it("should size a board as the render draws it"):
        expect(self.redrawn["boards"]["Main.dc.html"]["w"]).to(equal(100))

    with it("should keep a board people added whose artboard the project still holds"):
        expect(self.redrawn["boards"]["person-note.dc.html"]["title"]).to(equal("My note"))

    with it("should place the boards people added after the ones the render draws"):
        expect(self.redrawn["order"]).to(equal(["Main.dc.html", "screens/plan.dc.html", "person-note.dc.html"]))

    with it("should leave out a board whose artboard the project no longer holds"):
        expect("context/gone.dc.html" in self.redrawn["boards"]).to(equal(False))

    with it("should leave out a board the render drew before in a folder it draws into but draws no longer"):
        expect("screens/removed.dc.html" in self.redrawn["boards"]).to(equal(False))

    with it("should keep a page people added, and leave out a page every board of which is gone"):
        expect([page["name"] for page in self.redrawn["pages"]]).to(equal(["Story map", "Screens", "Ideas", "Empty"]))

    with it("should keep people's notes"):
        expect(self.redrawn["notes"]).to(equal({"n1": {"text": "person note"}}))

    with it("should keep the design systems people attached"):
        expect(self.redrawn["designSystems"]).to(equal([{"id": "abd"}]))


with description("a design canvas drawn over a project whose canvas.json cannot be read"):
    with it("should stop, naming the file, rather than draw over the edits it may hold"):
        project = Path(SPEC_FOLDERS.made(prefix="canvas-"))
        (project / "canvas.json").write_text("{", encoding="utf-8")
        expect(lambda: _redrawn(project)).to(raise_error(CanvasJsonUnreadable, contain(str(project / "canvas.json"))))


with description("text drawn on a canvas card"):
    with it("should escape the characters HTML reads as markup"):
        expect(Place(0, 0, 10, 10).card(_LOOK, 'Pay & "Ship" <Fast>')).to(contain("<span>Pay &amp; &quot;Ship&quot; &lt;Fast&gt;</span>"))

    with it("should keep double braces from reading as a template expression, so the name shows as written"):
        expect(Place(0, 0, 10, 10).card(_LOOK, "the page shows {{Product}}")).to(contain("<span>the page shows {<template></template>{Product}}</span>"))

    with it("should keep every brace of a longer run apart"):
        expect(text_on_canvas("{{{x}}}")).to(equal("{<template></template>{<template></template>{x}}}"))
