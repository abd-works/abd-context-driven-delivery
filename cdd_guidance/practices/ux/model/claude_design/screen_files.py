"""The files a prototype screen's markup source needs in a canvas version (*ScreenFiles*).

A screen ported from another Claude Design canvas draws that canvas's component, a ``.dc.html`` file, which loads
scripts and stylesheets by relative links; a page taken from an existing app links its stylesheets. Each version
carries its own copies of those files (``each-version-carries-its-files``), so the source names them and the render
copies them into the version's project folder. The component is copied beside the screens, its links to the files
copied repointed at the copies from where it now sits, and the links the source names to drop (a vendor script the
canvas supplies itself, a prototype tool's script) removed with their line. Each view the component mounts through
``<dc-import name="X">`` is copied beside it as ``X.dc.html``, and each view those mount, as deep as they go: from the
folder beside the component named for it in kebab case (``GuidancePage.dc.html`` keeps its views in ``guidance-page/``),
else from the component's own folder.

A story screen draws in a frame of its own size (``.canvas-screen``, a size container named ``canvas-screen``), while
the browser window around the canvas is always wide. So each stylesheet copied, and each ``<style>`` block of the
component, has its width and height ``@media`` rules turned into ``@container canvas-screen`` rules and each window-width length (``vw``, ``dvw``, ``svw``, ``lvw``, ``vmin``, ``vmax``) into
``cqw`` (*ContainerCss*, the size conversion ``mounted_view/scope-css.mjs`` makes), and the screen lays out at its own
width. Selectors stay as written: a ported design system's tokens answer to ``:root`` and to the theme the component
sets on ``<html>``.

See ``story_canvas.md`` beside this file, *Prototype screens*."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import Mapping, Optional, Sequence

from harness.annotations.name import Name

# A script or stylesheet tag, its link (src or href) in group 2, and the line break after it.
_LINKED_TAG = re.compile(
    r"(<script\b[^>]*?\bsrc=[\"']([^\"']+)[\"'][^>]*>\s*</script>|<link\b[^>]*?\bhref=[\"']([^\"']+)[\"'][^>]*>)(\r?\n)?",
    re.IGNORECASE)
# A view mounted through dc-import, its name in group 1.
_IMPORT = re.compile(r"<dc-import\b[^>]*?\bname=[\"']([^\"']+)[\"']", re.IGNORECASE)
# A link that leaves the project: a URL with a scheme, a path from the site's root, an anchor, inline data.
_OFF_PROJECT = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|/|#)", re.IGNORECASE)
# A <style> block: its opening tag, its stylesheet, and its closing tag.
_STYLE_BLOCK = re.compile(r"(<style\b[^>]*>)([\s\S]*?)(</style>)", re.IGNORECASE)
# What the size conversion changes: a media rule, or a length in the window's width.
_SIZED = re.compile(r"@media\b|\d[dsl]?vw\b|\dv(min|max)\b", re.IGNORECASE)
SCOPE_CSS = Path(__file__).resolve().parent / "mounted_view" / "scope-css.mjs"


class ContainerCssFailed(RuntimeError):
    """Node could not convert a screen's stylesheets to container rules, so the screen would lay out as the window."""


class ScreenViewMissing(FileNotFoundError):
    """A ported component, or a view it mounts, imports a view that neither the component's views folder nor its own
    folder holds, so the screen would draw an empty import where the view should be."""


class ContainerCss:
    """The size conversion of ``mounted_view/scope-css.mjs`` (``containerCss``): each width and height ``@media`` rule
    becomes an ``@container canvas-screen`` rule, each window-width length becomes ``cqw`` (``vmin`` and ``vmax`` ``cqmin`` and ``cqmax``), and every selector and every other media rule
    stays as written. One Node run converts every stylesheet handed to it; a stylesheet with no media rule and no
    window-width length is handed back as it is, without starting Node."""

    def converted(self, stylesheets: Sequence[str]) -> list[str]:
        """Each of stylesheets converted, in the same order."""
        sized = [index for index, text in enumerate(stylesheets) if _SIZED.search(text)]
        if not sized:
            return list(stylesheets)
        try:
            run = subprocess.run(["node", str(SCOPE_CSS), "--container"], input=json.dumps([stylesheets[index] for index in sized]),
                                 capture_output=True, text=True, encoding="utf-8", check=True)
        except (OSError, subprocess.CalledProcessError) as failed:
            detail = getattr(failed, "stderr", "") or str(failed)
            raise ContainerCssFailed(f"The screen's stylesheets could not be converted to container rules:\n{detail.strip()}") from failed
        found = list(stylesheets)
        for index, text in zip(sized, json.loads(run.stdout)):
            found[index] = text
        return found


@dataclass(frozen=True)
class ScreenFiles:
    """What a markup source needs in the version: *component*, the file it draws (a ported canvas's ``.dc.html``);
    *needs*, each file or folder it loads, by the path its copy takes in the version's project folder; and *dropped*,
    patterns of the links in the component to remove rather than copy."""

    component: Optional[Path] = None
    needs: Mapping[str, Path] = field(default_factory=dict)
    dropped: Sequence[str] = ()

    def copy_into(self, project: Path, component_at: str = "") -> list[Path]:
        """Copy every file it needs into project, over any copy already there, and the component to component_at, a
        path in project, with its links rewritten, and each view it mounts beside it (*views*); with no component_at
        neither is copied. Each stylesheet copied, and each ``<style>`` block of the component and its views, lays out
        by the screen's frame (*ContainerCss*). Returns the files written."""
        written = [self._copy(source, project / target) for target, source in self.needs.items()]
        stylesheets = [path for copy in written for path in ([copy] if copy.is_file() else sorted(copy.rglob("*"))) if path.suffix.lower() == ".css"]
        markups = {target: self.relinked(project, project / target, source) for target, source in self._markup_sources(component_at).items()}
        blocks = {target: [block.group(2) for block in _STYLE_BLOCK.finditer(text)] for target, text in markups.items()}
        texts = [path.read_text(encoding="utf-8") for path in stylesheets] + [style for styles in blocks.values() for style in styles]
        converted = ContainerCss().converted(texts)
        for path, original, text in zip(stylesheets, texts, converted):
            if text != original:
                path.write_text(text, encoding="utf-8")
        styles = iter(converted[len(stylesheets):])
        for target, text in markups.items():
            copy = project / target
            copy.parent.mkdir(parents=True, exist_ok=True)
            copy.write_text(_STYLE_BLOCK.sub(lambda block: block.group(1) + next(styles) + block.group(3), text), encoding="utf-8")
            written.append(copy)
        return written

    def sources(self, component_at: str = "") -> dict[str, Path]:
        """Where each copy it makes comes from, by the path the copy takes in the version's project folder: each file
        or folder it needs, and the component at component_at and each view it mounts beside it, when it is copied."""
        found = {target: Path(source) for target, source in self.needs.items()}
        found.update(self._markup_sources(component_at))
        return found

    def views(self) -> dict[str, Path]:
        """Each view the component mounts through ``<dc-import name="X">``, and each view those mount, as deep as they
        go, by the name it is imported under: ``X.dc.html`` in the component's views folder, the folder beside it named
        for it in kebab case, else in the component's own folder. Stops with *ScreenViewMissing* for a view neither
        holds."""
        if self.component is None:
            return {}
        component = Path(self.component)
        folders = [component.parent / Name(component.name.removesuffix(".dc.html")).kebab, component.parent]
        found: dict[str, Path] = {}
        waiting = [component]
        while waiting:
            mounting = waiting.pop(0)
            for name in dict.fromkeys(_IMPORT.findall(mounting.read_text(encoding="utf-8"))):
                if name in found:
                    continue
                view = next((folder / f"{name}.dc.html" for folder in folders if (folder / f"{name}.dc.html").is_file()), None)
                if view is None:
                    looked = " and ".join(str(folder) for folder in folders)
                    raise ScreenViewMissing(f"{mounting} mounts the view {name} (<dc-import name=\"{name}\">), but neither {looked} "
                                            f"holds {name}.dc.html: write the view there, or take the import out, then render again.")
                if view.resolve() == component.resolve():
                    continue
                found[name] = view
                waiting.append(view)
        return found

    def _markup_sources(self, component_at: str) -> dict[str, Path]:
        """The component at component_at and each view it mounts beside it, each by the path its copy takes; none when
        the component is not copied."""
        if self.component is None or not component_at:
            return {}
        beside = Path(component_at).parent
        return {component_at: Path(self.component),
                **{(beside / f"{name}.dc.html").as_posix(): view for name, view in self.views().items()}}

    def relinked(self, project: Path, target: Path, source: Optional[Path] = None) -> str:
        """The text of source, the component when none is given, as it reads at target: each link to a file it needs
        pointed at that file's copy, each link matching *dropped* removed, every other link as it was."""
        source = Path(source if source is not None else self.component)

        def rewritten(tag: re.Match) -> str:
            link = tag.group(2) or tag.group(3)
            if any(re.search(pattern, link) for pattern in self.dropped):
                return ""
            copy = self._copy_of(link, source.parent, project)
            if copy is None:
                return tag.group(0)
            relative = Path(os.path.relpath(copy, target.parent)).as_posix()
            return tag.group(0).replace(f'"{link}"', f'"{relative}"').replace(f"'{link}'", f"'{relative}'")

        return _LINKED_TAG.sub(rewritten, source.read_text(encoding="utf-8"))

    def _copy_of(self, link: str, folder: Path, project: Path) -> Optional[Path]:
        """Where the file link names, read from folder, is copied in project; None for a link that leaves the project
        or names a file it does not copy."""
        if _OFF_PROJECT.match(link):
            return None
        linked = (folder / link).resolve()
        for target, source in self.needs.items():
            source = Path(source).resolve()
            if linked == source or linked.is_relative_to(source):
                return project / target / linked.relative_to(source)
        return None

    def _copy(self, source: Path, target: Path) -> Path:
        """Copy the file or folder source to target, over what is there."""
        target.parent.mkdir(parents=True, exist_ok=True)
        if Path(source).is_dir():
            shutil.copytree(source, target, dirs_exist_ok=True)
        else:
            shutil.copyfile(source, target)
        return target
