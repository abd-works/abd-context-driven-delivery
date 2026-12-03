"""What a UX map names the story canvas's screens are drawn with (*CanvasConfiguration*), so the UX practice renders a
project's canvas with no script of the project's own.

The map keeps three facts (``UxMap.theme``, ``UxMap.prototype_screen``, ``UxMap.production_views``) and each screen
one (``Screen.view``):

- ``theme``: the one theme of the design system every screen is drawn in, the prototype's and the production views' alike;
- ``prototype_screen``: the screen ported from another Claude Design canvas that draws each story until its story
  mounts a production view (*PortedCanvasMarkup*): ``component`` (the name it is drawn under), ``file`` (its
  ``.dc.html``, from the project's root), ``needs`` (each file or folder it loads, by the path it takes in the version,
  from the project's root), ``dropped`` (the links it loads that the screen's head replaces), ``head``, ``inputs``
  (the bound objects it takes), ``attributes``, ``size``, ``root_class``, ``width`` and ``height``;
- ``production_views``: the product's view entry the canvas bundles (*MountedViewBundle*): ``entry`` (from the
  project's root), ``folder``, ``namespace`` and ``tsconfig``;
- a screen's ``view``: the production view of that bundle the screen mounts in place of the prototype
  (*MountedViewMarkup*).

See ``story_canvas.md`` beside this file, *Prototype screens*."""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

from cdd_guidance.practices.ux.model.claude_design.mounted_view import MountedViewBundle, MountedViewMarkup
from cdd_guidance.practices.ux.model.claude_design.screen_files import ScreenFiles
from cdd_guidance.practices.ux.model.claude_design.story_screen import PortedCanvasMarkup, StoryScreen, WrittenMarkup
from cdd_guidance.practices.ux.model.ux_map import UxMap

# The StoryScreen fields a prototype screen fact may set beside its markup.
_SCREEN_FIELDS = ("root_class", "width", "height")


@dataclass(frozen=True)
class CanvasConfiguration:
    """What *ux_map* names the screens of a project's story canvas are drawn with, its paths read from *project_root*."""

    project_root: Path
    ux_map: UxMap

    @property
    def prototype_screen(self) -> Optional[StoryScreen]:
        """The prototype screen every story is drawn with, ready to be placed at each screen's positions; none when the
        map names none."""
        fact = self.ux_map.prototype_screen
        if not fact:
            return None
        files = ScreenFiles(component=self._path(fact["file"]) if fact.get("file") else None,
                            needs={target: self._path(source) for target, source in (fact.get("needs") or {}).items()},
                            dropped=tuple(fact.get("dropped") or ()))
        markup = PortedCanvasMarkup(fact["component"], fact.get("head", ""), dict(fact.get("attributes") or {}),
                                    fact.get("size", "100%,100%"), files=files, inputs=tuple(fact.get("inputs") or ()))
        shaped = {name: fact[name] for name in _SCREEN_FIELDS if name in fact}
        return StoryScreen(title="", story="", markup=markup, positions={}, **shaped)

    @property
    def production_views(self) -> Optional[MountedViewBundle]:
        """The bundle of the product's production views the map's screens mount; none when the map names none."""
        fact = self.ux_map.production_views
        if not fact:
            return None
        return MountedViewBundle(project_root=self.project_root, **{name: fact[name] for name in ("entry", "folder", "namespace", "tsconfig") if name in fact})

    @property
    def unconfigured_screen(self) -> StoryScreen:
        """The screen a story's positions are placed on before the production view it mounts takes its place, when the
        map names no prototype screen."""
        return StoryScreen(title="", story="", markup=WrittenMarkup(head="", body=""), positions={})

    def screens(self, placed: Dict[str, StoryScreen]) -> Dict[str, StoryScreen]:
        """placed, the screens of the map placed at their positions, each that names a production view mounting it in
        place of the prototype; a screen that names none is left out when the map names no prototype screen."""
        bundle = self.production_views
        views = {screen.slug: screen.view for screen in self.ux_map.screens if screen.view}
        found: Dict[str, StoryScreen] = {}
        for slug, screen in placed.items():
            view = views.get(slug)
            if view and bundle is not None:
                screen = dataclasses.replace(screen, markup=MountedViewMarkup(view, bundle))
            elif not self.ux_map.prototype_screen:
                continue
            found[slug] = screen
        return found

    def _path(self, written: str) -> Path:
        return self.project_root / written
