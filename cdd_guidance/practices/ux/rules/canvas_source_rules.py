"""The story canvas rules on where a screen's files and values come from, at the mockup fidelity. A screen on the
canvas shows the product: every file it loads traces back to the product's own code, and every value it shows comes
from the scenario's fixtures, so a position kept for a step group says only where the screen is. Each rule reads the
canvas version the UX map's own file leads to (*PortedCanvas*); a map with no canvas beside it finds nothing."""

from __future__ import annotations

import json
import posixpath
import re
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Iterator, Optional

from harness.graph.practice_rule import PracticeGraphRule
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.graph.violation import Finding

from cdd_guidance.practices.ux.model.claude_design.screen_artboard import PortedCanvas, ScreenArtboard
from cdd_guidance.practices.ux.model.claude_design.screen_sources import FIXTURES, ScreenSources
from cdd_guidance.practices.ux.rules.canvas_rules import ported_canvas

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.rule_context import RuleCheckContext

SCREENS = "screens"
EXPLORER = "explorer.dc.html"
# The canvas's own runtime, which Claude Design supplies beside every screen.
CANVAS_RUNTIME = ("screens/support.js",)


def screen_artboards(canvas: PortedCanvas) -> Iterator[tuple[str, ScreenArtboard]]:
    """Each story screen's artboard in the canvas's screens folder, by its slug; the explorer is left out."""
    folder = canvas.project / SCREENS
    for path in sorted(folder.glob("*.dc.html")) if folder.is_dir() else []:
        if path.name != EXPLORER:
            yield path.name[: -len(".dc.html")], ScreenArtboard.at(path)


def _components(canvas: PortedCanvas, artboard: ScreenArtboard, seen: Optional[set] = None) -> list[tuple[str, ScreenArtboard]]:
    """The artboards a screen draws through ``dc-import``, by their path in the project folder, and the ones those
    draw in turn."""
    seen = set() if seen is None else seen
    found = []
    for name in artboard.imports:
        path = f"{SCREENS}/{name}.dc.html"
        if path in seen or not (canvas.project / path).is_file():
            continue
        seen.add(path)
        imported = ScreenArtboard.at(canvas.project / path)
        found += [(path, imported), *_components(canvas, imported, seen)]
    return found


def _loaded(artboard: ScreenArtboard) -> list[str]:
    """Each file the artboard loads, by its path in the project folder (the artboard sits in the screens folder)."""
    return [posixpath.normpath(posixpath.join(SCREENS, link.split("?")[0].split("#")[0])) for link in artboard.links]


class ScreenFilesFromProduction(PracticeGraphRule):
    """Every file a canvas screen loads (its scripts, its stylesheets, the artboards it draws through dc-import, and
    what those load) traces to the product's own code: the render records each copy's source in
    ``screen-sources.json``, and a source in the UX practice's folder, where prototypes live, or one nobody recorded,
    is reported by name with where it came from. A screen drawn from prototype code is work not yet built: its
    message says so, and that building the story's production view and mounting it clears it."""

    slug = "screen-files-from-production"
    node_types = ("UxMap",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        canvas = ported_canvas(node)
        if canvas is None:
            return []
        loaded: dict[str, list[str]] = {}
        for slug, artboard in screen_artboards(canvas):
            components = _components(canvas, artboard)
            for path in [*_loaded(artboard), *(component for component, _ in components),
                         *(file for _, imported in components for file in _loaded(imported))]:
                if path not in CANVAS_RUNTIME and slug not in loaded.setdefault(path, []):
                    loaded[path].append(slug)
        sources = ScreenSources(canvas.project)
        ux_folder = PurePosixPath(Path(node.source.file).parent.as_posix())
        findings = []
        reported: set[tuple] = set()
        for path, slugs in sorted(loaded.items()):
            origin = sources.origin(path)
            shown = ", ".join(slugs)
            if origin is None:
                findings.append(Finding(node, f"Screens {shown} load {path}, which screen-sources.json does not trace to any source; "
                                              f"copy it from the product's code through the screen's markup files and render again."))
            elif origin.get("kind") != FIXTURES and not _production(origin.get("from", ""), ux_folder):
                findings.append(Finding(node, f"Screens {shown}: not yet built in production; drawn by the prototype's {path} "
                                              f"(copied from {origin.get('from')}). Build its production view (ux-front-end-code) "
                                              f"and mount it on the canvas to clear this."))
            else:
                bundle = sources.holder(path)
                for module in origin.get("inputs", []):
                    if not _production(module, ux_folder) and (bundle, module) not in reported:
                        reported.add((bundle, module))
                        findings.append(Finding(node, f"Screens {shown}: not yet built in production; drawn partly by the prototype's "
                                                      f"{module}, which the bundle {bundle} (built from {origin.get('from')}) imports. "
                                                      f"Move that code into production and render again to clear this."))
        return findings


def _production(source: str, ux_folder: PurePosixPath) -> bool:
    """Whether source, named from the project's root, is the product's code: inside the project and outside the UX
    practice's folder, which holds the prototypes and the canvases."""
    path = PurePosixPath(source)
    if path.is_absolute() or source.startswith("..") or ":" in source:
        return False
    return str(ux_folder) in ("", ".") or not (path == ux_folder or ux_folder in path.parents)


class PositionsHoldNoData(PracticeGraphRule):
    """A screen's positions say only where the screen is (a page, an open sheet, a choice among the component's own
    options), because every value a reader sees comes from the scenario's fixtures. A setting is a position when its
    value is true or false, one of the options the component's data-props give that setting, or, on a screen that
    mounts a production view, a page name (``cart``, ``order-checklist``); other text, a number, or a value the
    component does not offer is example data, reported by screen, setting and scenario, unless the UX map
    names the setting among its ``position_settings``."""

    slug = "positions-hold-no-data"
    node_types = ("UxMap",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        canvas = ported_canvas(node)
        if canvas is None:
            return []
        accepted = {name for name in node.get_fact("position_settings") or [] if isinstance(name, str)}
        findings = []
        for slug, artboard in screen_artboards(canvas):
            settings: dict = {}
            for _, component in _components(canvas, artboard):
                settings.update(component.settings)
            held: dict[str, list[str]] = {}
            for scenario, groups in artboard.positions.items():
                for group in groups:
                    for setting, value in group.items():
                        if setting in accepted or _is_position(value, settings.get(setting), bool(artboard.mounted_view)):
                            continue
                        shown = f"{scenario or 'the story'} ({json.dumps(value, ensure_ascii=False)})"
                        if shown not in held.setdefault(setting, []):
                            held[setting].append(shown)
            for setting, scenarios in held.items():
                findings.append(Finding(node, f"Screen {slug} keeps {setting} as a position, but it holds example data in "
                                              f"{', '.join(scenarios)}; give the value through the scenario's fixtures."))
        return findings


# A page a production view opens on: lower-case words joined by hyphens, as a route names a page.
_PAGE_NAME = re.compile(r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*")


def _is_position(value, setting: Optional[dict], mounted: bool = False) -> bool:
    """Whether value places the screen: true or false, one of the options the component gives the setting, or, on a
    screen that mounts a production view, which takes its position whole and offers no options, a page name."""
    if value is None or isinstance(value, bool):
        return True
    if mounted and isinstance(value, str) and _PAGE_NAME.fullmatch(value):
        return True
    editor = (setting or {}).get("editor")
    if editor == "boolean":
        return True
    if editor == "enum":
        return value in ((setting or {}).get("options") or [])
    return False



# A colour written in a stylesheet or a screen's markup: a hex colour of three, four, six or eight digits, or an rgb()
# or rgba() of three numbers.
_HEX_COLOUR = re.compile(r"#([0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b")
_RGB_COLOUR = re.compile(r"rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})")
# The most colours one finding names for one artboard, so a screen drawn with no tokens at all stays readable.
_COLOURS_NAMED = 8


def colours_in(text: str) -> list[str]:
    """Each colour text writes, in the order it first writes it, as six upper-case hex digits: a short hex colour
    spelled out, an alpha left aside, and an rgb() or rgba() written in hex, so one colour reads as one however it is
    written."""
    found: dict[str, None] = {}
    for match in _HEX_COLOUR.finditer(text):
        digits = match.group(1)
        if len(digits) in (3, 4):
            digits = "".join(digit * 2 for digit in digits[:3])
        found[digits[:6].upper()] = None
    for match in _RGB_COLOUR.finditer(text):
        found["".join(f"{min(int(part), 255):02X}" for part in match.groups())] = None
    return list(found)


class ColoursFromTheTheme(PracticeGraphRule):
    """Every colour a canvas screen draws with is one of its theme's design tokens: the UX map names the stylesheet
    that holds them (its ``theme_tokens``, by its path from the map's folder), such as the brand's, and each screen's
    artboard, each view it draws and the story explorer's page are read for the colours they write, which are reported
    by page when neither the tokens nor the practices hold them: each practice declares the colour a session board draws
    its chips in (``PracticeGuidance.COLOUR``), and a canvas marks that practice's nodes in it. A map that names no tokens holds its screens to no colours, since a greybox is drawn in the
    product's own; one whose tokens name no file is reported, as it checks nothing."""

    slug = "colours-from-the-theme"
    node_types = ("UxMap",)

    def check(self, node: Node, context: RuleCheckContext) -> list[Finding]:
        named = node.get_fact("theme_tokens") or ""
        source = node.source
        if not named or source is None or not source.root or not source.file:
            return []
        tokens_file = Path(source.root, source.file).parent / named
        if not tokens_file.is_file():
            return [Finding(node, f"The UX map's theme_tokens names {named!r}, which is no file in the map's folder, so no screen's "
                                  f"colours are checked; name the stylesheet that holds the theme's design tokens.")]
        tokens = set(colours_in(tokens_file.read_text(encoding="utf-8", errors="replace"))) | _practice_colours()
        canvas = ported_canvas(node)
        if canvas is None:
            return []
        findings = []
        for path in sorted((canvas.project / SCREENS).glob("*.dc.html")) if (canvas.project / SCREENS).is_dir() else []:
            stray = [colour for colour in colours_in(path.read_text(encoding="utf-8", errors="replace")) if colour not in tokens]
            if stray:
                shown = ", ".join(f"#{colour}" for colour in stray[:_COLOURS_NAMED]) + (f" and {len(stray) - _COLOURS_NAMED} more" if len(stray) > _COLOURS_NAMED else "")
                findings.append(Finding(node, f"{SCREENS}/{path.name} draws with colours the theme's tokens ({named}) do not hold: {shown}; "
                                              f"draw it with the tokens' colours, through their variables."))
        return findings


def _practice_colours() -> set[str]:
    """The colour each registered practice declares, as six upper-case hex digits."""
    return {colour for practice in (*PRACTICE_CATALOGUE.practice_classes, *PRACTICE_CATALOGUE.supplement_classes) for colour in colours_in(practice.COLOUR or "")}
