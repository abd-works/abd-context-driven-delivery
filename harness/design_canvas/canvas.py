"""A Claude Design canvas as files: pages, boards, and the artboards they show.

Practices lay their own artboards out (the story map, the screens) and hand them to a ``DesignCanvas``; the canvas
owns ``canvas.json`` and where the files land: ``project/<artboard>`` beside ``project/canvas.json``.
"""

from __future__ import annotations

import html
import json
import re
from functools import cached_property
from pathlib import Path
from typing import Dict, List, NamedTuple, Optional, TypedDict



PROJECT = "project"
# The date canvas.json gives for its files. It is fixed, so regenerating a canvas whose boards did not change writes
# the same canvas.json, and a version shows only the changes people or the generator made.
FILES_CREATED_AT = "2026-10-28T18:00:00Z"
# How round a card's corners are.
CARD_RADIUS = 6


class CardLook(TypedDict):
    """How a card is drawn: its fill, border, and text colours, its font, size, and weight, and any further css. A
    practice keeps its own looks; the canvas draws a card in whichever it is handed."""

    fill: str
    stroke: str
    color: str
    size: int
    weight: int
    font: str
    extra: str


class CanvasBoard(TypedDict, total=False):
    """Where canvas.json places one artboard: its place and size on the canvas, the page it is on, its title, and
    whether it runs and fills its frame."""

    x: int
    y: int
    w: int
    h: int
    page: str
    title: str
    is_interactive: bool
    expand: str


CANVAS_JSON = "canvas.json"


class CanvasJsonUnreadable(ValueError):
    """The project's canvas.json is there but is not a canvas's JSON, so drawing the canvas again would write over the
    edits it may hold."""


class CanvasProject:
    """The files a canvas's project folder (``<version>/project``) already holds: the artboards people edited there,
    the stylesheets they link, the images they show, and the canvas.json people arranged (``layout``). A canvas drawn
    fresh has no folder, and holds none."""

    def __init__(self, folder: Optional[Path] = None) -> None:
        self.folder = Path(folder) if folder is not None else None

    def artboards_in(self, folder: str) -> List[str]:
        """The artboards already in folder of the project, as ``folder/<name>.dc.html``, in name order."""
        found = self.folder / folder if self.folder is not None else None
        if found is None or not found.is_dir():
            return []
        return [f"{folder}/{path.name}" for path in sorted(found.glob("*.dc.html"))]

    def holds(self, name: str) -> bool:
        """True when the project already holds the file name, a path under ``project/``."""
        return self.folder is not None and (self.folder / name).is_file()

    def size_of(self, name: str) -> Optional[int]:
        """The bytes in the project's file name; none when the project does not hold it."""
        return (self.folder / name).stat().st_size if self.holds(name) else None

    @cached_property
    def layout(self) -> dict:
        """The canvas.json the project already holds, as people left it: their pages, the boards they moved or added,
        their notes; empty when the project holds none. Stops with *CanvasJsonUnreadable* when it is not JSON."""
        if not self.holds(CANVAS_JSON):
            return {}
        file = self.folder / CANVAS_JSON
        try:
            found = json.loads(file.read_text(encoding="utf-8"))
        except json.JSONDecodeError as unreadable:
            raise CanvasJsonUnreadable(f"{file} is not a canvas's JSON ({unreadable}); mend it or remove it, then render again.") from unreadable
        if not isinstance(found, dict):
            raise CanvasJsonUnreadable(f"{file} holds no canvas: its JSON is not an object; mend it or remove it, then render again.")
        return found

    def stylesheets_linked_by(self, names: List[str]) -> List[str]:
        """The stylesheets the project's artboards names link, each once, in the order they are first linked."""
        return self._linked_by(names, r'<link rel="stylesheet" href="([^"]+)"')

    def scripts_linked_by(self, names: List[str]) -> List[str]:
        """The scripts the project's artboards names load, each once, in the order they are first loaded, leaving out
        the canvas's own ``support.js``, which every artboard loads for itself: a design system's components and a
        screen's own logic, which an artboard that draws those screens must load too."""
        return [src for src in self._linked_by(names, r'<script src="([^"]+)"') if src.rsplit("/", 1)[-1] != "support.js"]

    def _linked_by(self, names: List[str], linked: str) -> List[str]:
        found: List[str] = []
        for name in names:
            if not self.holds(name):
                continue
            for href in re.findall(linked, (self.folder / name).read_text(encoding="utf-8")):
                if href not in found:
                    found.append(href)
        return found


class DesignCanvas:
    """The pages, boards and artboard files of one Claude Design canvas, with the files its project folder already
    holds (``project``, a *CanvasProject*). Drawn again over a project whose canvas.json people arranged, it keeps their
    arrangement: each board stays where they moved it, and the boards, pages, notes and design systems they added stay."""

    def __init__(self, title: str, project: Optional[Path] = None) -> None:
        self.title = title
        # The canvas's project folder (``<version>/project``) when it is already on disk; one holding nothing for a
        # canvas drawn fresh.
        self.project = CanvasProject(project)
        self._pages: List[dict] = []
        self._boards: Dict[str, CanvasBoard] = {}
        self._order: List[str] = []
        self._files: Dict[str, str] = {}
        self._launch_board: Optional[str] = None

    def launch_in_play(self, name: str) -> None:
        """Open the canvas with artboard name filling the window in play mode, on its page. Claude Design opens this
        view for an address it does not know, such as a link from outside the canvas naming a node, and passes that
        address on to the canvas's page, so the artboard opened finds the node in play mode."""
        self._launch_board = name

    def _launch(self) -> dict:
        if self._launch_board is not None:
            return {"view": "focused", "page": self._boards[self._launch_board].get("page"), "file": self._launch_board}
        return {"view": "canvas", "page": self._pages[0]["id"] if self._pages else None}

    def add_page(self, page_id: str, name: str) -> None:
        self._pages.append({"id": page_id, "name": name})

    def add(self, artboard: Artboard, at: CanvasBoard) -> None:
        """Put artboard on the canvas where at places it, and write its file under its name."""
        self.place(artboard.name, at, artboard.text)

    def place(self, name: str, at: CanvasBoard, text: Optional[str] = None) -> None:
        """Place the artboard file name (its path under ``project/``) where at says, or where the project's canvas.json
        already has it when people moved it there; text is its file when the canvas writes it, none for an artboard the
        project already holds, such as a screen people edited."""
        kept = self.project.layout.get("boards", {}).get(name, {})
        self._boards[name] = {**at, **{key: kept[key] for key in ("x", "y") if key in kept}}
        self._order.append(name)
        if text is not None:
            self._files[f"{PROJECT}/{name}"] = text

    def placed(self, name: str) -> CanvasBoard:
        """Where the canvas placed artboard name: its place and size, its page and its title."""
        return self._boards[name]

    def files(self) -> Dict[str, str]:
        """Every file the canvas writes, ``canvas.json`` included, by path."""
        return {**self._files, f"{PROJECT}/canvas.json": self._canvas_json()}

    def _canvas_json(self) -> str:
        layout = self.project.layout
        kept = layout.get("boards", {})
        # A board in a folder this render draws into, such as screens/, that it no longer draws is one it drew before
        # for a screen now gone; a board people added elsewhere stays while the project holds its artboard.
        drawn_into = {name.rsplit("/", 1)[0] for name in self._boards if "/" in name}
        added = {name: board for name, board in kept.items()
                 if name not in self._boards and self.project.holds(name) and not ("/" in name and name.rsplit("/", 1)[0] in drawn_into)}
        # A page people added stays, unless every board it held is gone, as a screen's own page is once its screen is.
        shown_on = {board.get("page") for board in {**self._boards, **added}.values()}
        emptied = {board.get("page") for board in kept.values()} - shown_on
        own = {page["id"] for page in self._pages}
        pages = self._pages + [page for page in layout.get("pages", []) if page.get("id") not in own and page.get("id") not in emptied]
        return json.dumps({
            "v": 3,
            "createdOnFiles": {"v": 1, "at": FILES_CREATED_AT},
            "title": self.title,
            "launch": self._launch(),
            "pages": pages,
            "boards": {**self._boards, **added},
            "order": self._order + list(added),
            "notes": layout.get("notes", {}),
            "designSystems": layout.get("designSystems", []),
        }, indent=1, ensure_ascii=False)


# A static artboard page: its body absolutely placed inside a root of its size.
_STATIC_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>{head}<style>{style}</style></helmet>
<div style="position: relative; width: {width}px; height: {height}px; {root_style}">
{body}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{width},"height":{height}}}}}'>
class Component extends DCLogic {{
renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
"""

ZOOM_BUTTON = ("font: 600 12px/1 ui-monospace, Consolas, monospace; padding: 6px 10px; border: 1px solid #2A2A2A; "
               "border-radius: 4px; background: #111113; color: #E8E8ED; cursor: pointer")


ZOOM_STEP = 5
# The canvas opens a linked artboard without the link's #hash, so a zoomable artboard also keeps the hash of a link
# clicked on it in local storage under this key plus the linked page; the linked artboard reads it from there.
LINK_KEY = "design-canvas.link:"
ZOOM_RANGE = range(20, 301, ZOOM_STEP)
# A pinch or ctrl + wheel of this many pixels zooms by a factor of e, so a trackpad pinch feels even at any zoom.
PINCH_PIXELS_PER_E = 200
# Each press of + or − zooms by this factor.
ZOOM_BUTTON_FACTOR = 1.25


# The − / fit / + buttons every zoomable artboard shows in its top right corner; fit shows the zoom it is at, and a press
# on it fits the whole artboard into its frame, or goes back to actual size once it already fits.
ZOOM_CONTROLS = f"""<div style="position: fixed; top: 12px; right: 12px; display: flex; gap: 6px; z-index: 10">
<button type="button" style="{ZOOM_BUTTON}" onClick="{{{{zoomOut}}}}" aria-label="Zoom out">−</button>
<button type="button" style="{ZOOM_BUTTON}" onClick="{{{{zoomFit}}}}" aria-label="Fit to window" title="Fit to window; press again for actual size">{{{{zoomLabel}}}}</button>
<button type="button" style="{ZOOM_BUTTON}" onClick="{{{{zoomIn}}}}" aria-label="Zoom in">+</button>
</div>
"""
# The script every zoomable artboard runs: it keeps the hash of a link clicked on it, zooms on a pinch, and answers the
# zoom class and label its buttons show.
ZOOM_COMPONENT = f"""const LINK_KEY = '{LINK_KEY}';
class Component extends DCLogic {{
componentDidMount() {{
this.keepLink = (event) => {{
const link = event.target && event.target.closest ? event.target.closest('a[href*="#"]') : null;
if (!link) return;
const [page, hash] = link.getAttribute('href').split('#');
try {{ window.localStorage.setItem(LINK_KEY + page, hash + '&at=' + Date.now()); }} catch (problem) {{ console.warn('canvas link target not kept', problem); }}
}};
document.addEventListener('click', this.keepLink, true);
this.pinch = (event) => {{
if (!event.ctrlKey) return;
event.preventDefault();
this.zoomTo(this.zoom() * Math.exp(-event.deltaY / {PINCH_PIXELS_PER_E}));
}};
window.addEventListener('wheel', this.pinch, {{ passive: false }});
}}
componentWillUnmount() {{
document.removeEventListener('click', this.keepLink, true);
window.removeEventListener('wheel', this.pinch);
}}
zoom() {{
return (this.state && this.state.zoom) || 1;
}}
// The zoom that shows the whole artboard in its frame, never larger than actual size.
fitted() {{
return Math.min(1, Math.min(window.innerWidth / __WIDTH__, window.innerHeight / __HEIGHT__));
}}
zoomTo(zoom) {{
this.setState({{ zoom: Math.min({ZOOM_RANGE[-1] / 100}, Math.max({ZOOM_RANGE[0] / 100}, zoom)) }});
}}
renderVals() {{
const zoom = this.zoom();
const level = Math.round(zoom * 100 / {ZOOM_STEP}) * {ZOOM_STEP};
return {{
zoomClass: 'zoom-' + level,
zoomLabel: level + '%',
zoomIn: () => this.zoomTo(zoom * {ZOOM_BUTTON_FACTOR}),
zoomOut: () => this.zoomTo(zoom / {ZOOM_BUTTON_FACTOR}),
zoomFit: () => this.zoomTo(Math.abs(zoom - this.fitted()) < 0.01 ? 1 : this.fitted())
}};
}}
}}
"""


# A zoomable artboard page: it fills its frame and scrolls, and the map inside zooms with CSS ``zoom`` through one class
# per 5% step (the canvas fills holes in class names, not inside styles), so zooming never shrinks the frame.
_ZOOMABLE_PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>{head}<style>{style}{zoom_classes}</style></helmet>
<div style="position: relative; width: 100%; height: 100vh; overflow: auto; {root_style}">
<div class="{{{{zoomClass}}}}" style="position: relative; width: {width}px; height: {height}px">
{body}
</div>
</div>
{controls}</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{width},"height":{height}}}}}'>
{component}</script>
</body>
</html>
"""
_ZOOM_CLASSES = "".join(f".zoom-{level}{{zoom:{level / 100}}}" for level in ZOOM_RANGE)


class Artboard(NamedTuple):
    """A ``.dc.html`` artboard: *body* absolutely placed inside a *width* × *height* root, with its styles and what its
    head adds. A *zoomable* artboard zooms with a trackpad pinch (or ctrl + wheel) and its − / fit / + buttons."""

    title: str
    width: int
    height: int
    body: str
    style: str
    root_style: str
    head: str = ""
    zoomable: bool = False
    name: str = ""
    """Its path under ``project/``, such as ``Main.dc.html``, where the canvas writes it."""

    @property
    def stem(self) -> str:
        """Its name without its folder or its .dc.html ending: the name a dc-import uses."""
        return artboard_stem(self.name)

    @property
    def text(self) -> str:
        """The artboard's file text."""
        fields = {**self._asdict(), "title": html.escape(self.title)}
        if self.zoomable:
            component = ZOOM_COMPONENT.replace("__WIDTH__", str(self.width)).replace("__HEIGHT__", str(self.height))
            return _ZOOMABLE_PAGE.format(**fields, zoom_classes=_ZOOM_CLASSES, controls=ZOOM_CONTROLS, component=component)
        return _STATIC_PAGE.format(**fields)


def artboard_stem(path: str) -> str:
    """An artboard file's name without its folder or its .dc.html ending, such as ``verify-ported-number`` for
    ``screens/verify-ported-number.dc.html``: the name a dc-import uses."""
    return Path(path).name.removesuffix(".dc.html")


# What keeps two braces apart in text an artboard draws: an empty template element, which shows nothing and splits the
# text, so the canvas's x-dc template never reads a name's {{...}} as an expression.
_BRACE_BREAK = "<template></template>"


def text_on_canvas(text: str) -> str:
    """text as an artboard draws it, reading as written: HTML escaped, and each brace that another follows kept apart
    from it, so a story named ``Show {{Product}}`` shows its braces instead of the value of ``Product``."""
    return re.sub(r"\{(?=\{)", "{" + _BRACE_BREAK, html.escape(text))


class Place(NamedTuple):
    """Where a card or a thumbnail sits on an artboard: its top left corner and its size, in pixels."""

    left: int
    top: int
    width: int
    height: int

    def card(self, look: CardLook, text: str, icon: str = "") -> str:
        """A labelled card here, drawn in *look* (fill, stroke, color, font, size, weight, extra css), with *icon* before
        its text."""
        return self._drawn(look, "div", f"{icon}<span>{text_on_canvas(text)}</span>")

    def linked_card(self, look: CardLook, text: str, href: str) -> str:
        """A labelled card here, drawn in *look*, that links to *href*, so a click on the card opens what it names."""
        return self._drawn(look, f'a href="{html.escape(href)}"', f"<span>{text_on_canvas(text)}</span>")

    def _drawn(self, look: CardLook, opening: str, content: str) -> str:
        """content in an element here, opened as *opening* (its tag and any attributes before its style), drawn in
        *look*."""
        tag = opening.split(" ", 1)[0]
        return (f'<{opening} style="position: absolute; text-decoration: none; left: {self.left}px; top: {self.top}px; width: {self.width}px; height: {self.height}px; '
                f'box-sizing: border-box; padding: 4px 8px; gap: 6px; display: flex; align-items: center; justify-content: center; '
                f'text-align: center; background: {look["fill"]}; border: 1px solid {look["stroke"]}; border-radius: {CARD_RADIUS}px; '
                f'font-family: {look["font"]}; font-size: {look["size"]}px; font-weight: {look["weight"]}; color: {look["color"]}; '
                f'{look["extra"]}">{content}</{tag}>')

    def thumbnail(self, caption: str, image: str, href: str) -> str:
        """A screen here at thumbnail size, captioned, that links to *href*; *image* is its screenshot, empty when there
        is none."""
        label = html.escape(caption)
        picture = (f'<img src="{image}" alt="{label}" style="display: block; width: 100%; height: 100%; object-fit: cover; object-position: top">' if image
                   else '<span style="display: flex; height: 100%; align-items: center; justify-content: center; color: #9B9BA8; font-size: 11px">No screenshot</span>')
        return (f'<a href="{href}" aria-label="{label}" style="position: absolute; left: {self.left}px; top: {self.top}px; display: block; '
                f'width: {self.width}px; height: {self.height}px; background: #111113; border: 1px solid #2A2A2A; '
                f'border-radius: 6px; overflow: hidden; box-sizing: border-box">{picture}</a>')
