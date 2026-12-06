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

Facts that cannot draw the canvas as they are written stop the render with *CanvasFactsUnusable*, naming them: a
prototype screen that names no component, a
prototype that needs a file in the folder the production views are bundled into, or a screen that names a view on a
map that names no production views to mount it from.

See ``story_canvas.md`` beside this file, *Prototype screens*."""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Dict, Optional

from cdd_guidance.practices.ux.model.claude_design.mounted_view import DESIGN_SYSTEMS_FOLDER, MountedViewBundle, MountedViewMarkup
from cdd_guidance.practices.ux.model.claude_design.screen_files import ScreenFiles
from cdd_guidance.practices.ux.model.claude_design.story_screen import PortedCanvasMarkup, StoryScreen, WrittenMarkup
from cdd_guidance.practices.ux.model.ux_map import UxMap

# The StoryScreen fields a prototype screen fact may set beside its markup.
_SCREEN_FIELDS = ("root_class", "width", "height")


class CanvasFactsUnusable(ValueError):
    """The UX map's canvas facts cannot draw the canvas as they are written, so the render stops before writing a
    version, naming the facts and how to mend them in ux.json."""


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
        if not fact.get("component"):
            raise CanvasFactsUnusable(
                "The UX map's (ux.json) prototype_screen names no component: name the component the prototype's .dc.html "
                "is drawn under (its dc-import name), then render again.")
        files =ScreenFiles(component=self._path(fact["file"]) if fact.get("file") else None,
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
        self._check_folders_apart(bundle)
        views = {screen.slug: screen.view for screen in self.ux_map.screens if screen.view}
        if views and bundle is None:
            named = ", ".join(f"{slug} ({view})" for slug, view in views.items())
            raise CanvasFactsUnusable(
                f"Screens of the UX map (ux.json) name a production view to mount: {named}; but the map names no "
                f"production_views to bundle them from. Add production_views (entry, folder, namespace) to ux.json, or take "
                f"the view off those screens, then render again.")
        found: Dict[str, StoryScreen] = {}
        for slug, screen in placed.items():
            view = views.get(slug)
            if view:
                screen = dataclasses.replace(screen, markup=MountedViewMarkup(view, bundle))
            elif not self.ux_map.prototype_screen:
                continue
            found[slug] = screen
        return found

    def _check_folders_apart(self, bundle: Optional[MountedViewBundle]) -> None:
        """Stop when a file or folder the prototype screen needs is copied into the folder the production views are
        bundled into, or holds it: the two would share it, and screen-sources.json could trace only one of them."""
        if bundle is None:
            return
        built = PurePosixPath(DESIGN_SYSTEMS_FOLDER, bundle.folder)
        for target in (self.ux_map.prototype_screen.get("needs") or {}):
            needed = PurePosixPath(target)
            if needed == built or built in needed.parents or needed in built.parents:
                raise CanvasFactsUnusable(
                    f"The UX map's (ux.json) prototype_screen needs {target}, which shares {built} with the production_views "
                    f"bundle (folder {bundle.folder!r}): the canvas version would mix the prototype's files with the bundle. "
                    f"Copy the prototype's files to a folder of their own in needs, or give production_views another folder, "
                    f"then render again.")

    def _path(self, written: str) -> Path:
        return self.project_root / written
