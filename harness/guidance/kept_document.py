"""A document or a drawing rendered onto one that is already there: what only the file held stays in it.

A format's adapter is handed the file as it was (``previous``) and keeps what it knows how to keep: a drawing's layout,
a document's own words. What it does not keep would be lost when the render is saved, so the Render action puts it back
before it writes the file, whatever the adapter did:

- **Markdown**: each line of the file that carried content and is nowhere in the rendered document is kept below the
  document, under a heading saying it is no longer in the model, in the order the file had it.
- **A draw.io drawing**, page by page (*KeptDrawing*): each cell the file drew that the render does not is added back to
  the page that draws it, a page of a person's own stays its own page, and a cell both draw keeps the place on the page
  the file gave it, since people lay a drawing out by hand; unless the render placed the file's cells itself
  (``Rendered.layout_kept``), such as a thin slice that moves columns over to make room for a new one, when each stays
  where the render put it.
- **A whiteboard**: the same, for its elements.

A cell or element is the one the render drew when both carry the identity of the node they draw (``cdd_id`` on a
draw.io cell, the end of a whiteboard element's id), whatever their names or words, so a node the source renamed or
moved keeps the place a person gave it and is not drawn twice; a markdown line is written by the render when a line it
wrote carries the identity mark the file's line carries. Anything that carries no identity is the render's by its name.

A cell or element the render does not draw under the name the file gives it is kept, with one exception: a format
that names its cells anew on every render draws the same cards again under other names, and adding the file's cells
back would draw them twice. So a file's cell is left out when the render drew a cell saying the same words under
another name. A cell with no words on it, such as an arrow, cannot be told apart that way: it is kept when the render
drew at least half of the file's other cells under the names the file gives them, which is a format that keeps its
names, and left out otherwise. Nothing here asks who made a cell or a line: whether a person added it or an earlier
render drew it plays no part.

What is kept this way is named in the result, each line, cell or element by itself, with what the render wrote that the
file did not hold, which may have replaced it: an agent decides each by reading it against what the source now holds.
"""

from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Optional

from harness.guidance.kept_drawing import KeptDrawing
from harness.guidance.practice_formats import ExistingText, KeptMark, Reshaped
from harness.markdown.format import Format
from harness.markdown.identity_mark import IdentityMark
from harness.whiteboard.whiteboard import ElementId

_HEADING = f"## Kept from this file, {KeptMark.WORDS}"
_HEADING_NOTE = "The lines below were in this file and the render did not write them. Move each to where it belongs, then delete it from here."
_PLACE = ("x", "y")


class ExistingFileUnreadable(ValueError):
    """The drawing or board a render would be saved onto cannot be read for what it holds, so saving the render would
    write over every card a person placed there and name none of them. The file is left as it was."""

    def __init__(self, path: Optional[Path], reason: str) -> None:
        self.path = path
        self.reason = reason
        named = path.as_posix() if path is not None else "the file the render is saved onto"
        super().__init__(f"{named} cannot be read ({reason}), so the render was not saved over it; repair the file, or move it aside to draw it afresh")


class KeptDocument:
    """One format's way to keep, in a rendered document or drawing, what only the file already there held."""

    def __init__(self, format: Format, layout_kept: bool = False, path: Optional[Path] = None, changed: frozenset[str] = frozenset(), rewritten: tuple[str, ...] = ()) -> None:
        self._format = format
        # Whether the render placed the file's cells itself (``Rendered.layout_kept``), so each stays where it put it.
        self._layout_kept = layout_kept
        # The file the render is saved onto, which a refusal names.
        self._path = path
        # The identities of the nodes the source changed on purpose, such as a story an edit renamed, described anew or
        # took off its map: what the file wrote of them is written anew or no longer in the model, so it is not put back.
        self._changed = changed
        # The lines of the file the render wrote again in other words (``Rendered.rewritten``), such as the heading of a
        # story renamed in a drawing: a rename is a move, so the old line is not put back.
        self._rewritten = frozenset(line.strip() for line in rewritten)

    def onto(self, existing: str, rendered: str) -> Reshaped:
        """rendered with what only existing held put back, and what was put back named; rendered itself, untouched,
        when existing is empty or held nothing more. A drawing or board that cannot be read is refused
        (*ExistingFileUnreadable*), since rendered alone would write over all it holds. What existing wrote of a changed
        node is not put back: a markdown line carrying its identity mark and the lines under it up to the next heading
        or marked line, and a drawing's cell carrying its identity."""
        if not existing.strip():
            return Reshaped(rendered, [], [])
        if self._format.name == "markdown":
            return self._markdown(self._without_changed_lines(existing), rendered)
        try:
            return self._drawio(existing, rendered) if self._format.name == "drawio" else self._whiteboard(existing, rendered)
        except (ET.ParseError, json.JSONDecodeError, KeyError, TypeError) as unreadable:
            raise ExistingFileUnreadable(self._path, str(unreadable)) from unreadable

    def _markdown(self, existing: str, rendered: str) -> Reshaped:
        lines = existing.splitlines()
        marked = next((index for index, line in enumerate(lines) if line.strip() == _HEADING), len(lines))
        carried = [line for line in lines[marked + 1:] if line.strip() and line.strip() != _HEADING_NOTE]
        drawn = self._identities_in(rendered.splitlines())
        apart = [
            line for line in ExistingText("\n".join([*carried, *lines[:marked]])).lines_not_in(rendered)
            if IdentityMark(line).identity not in drawn and line.strip() not in self._rewritten
        ]
        if not apart:
            return Reshaped(rendered, [], [])
        below = "\n\n".join(apart)
        text = f"{rendered.rstrip(chr(10))}\n\n{_HEADING}\n\n{_HEADING_NOTE}\n\n{below}\n"
        held = self._identities_in(lines[:marked])
        written = [line for line in ExistingText(rendered).lines_not_in("\n".join(lines[:marked])) if IdentityMark(line).identity not in held]
        return Reshaped(text, [line.strip() for line in apart], [line.strip() for line in written], set_apart=len(apart))

    def _without_changed_lines(self, existing: str) -> str:
        """existing without what it wrote of a changed node: each line carrying a changed identity, and the lines under
        it, such as a story's description, up to the next heading or line carrying an identity."""
        if not self._changed:
            return existing
        kept, removing = [], False
        for line in existing.splitlines():
            identity = IdentityMark(line).identity
            if identity or line.lstrip().startswith("#"):
                removing = identity in self._changed
            if not removing:
                kept.append(line)
        return "\n".join(kept)

    def _identities_in(self, lines: list[str]) -> set[str]:
        """The identities the markdown lines carry as their marks."""
        return {identity for line in lines if (identity := IdentityMark(line).identity)}

    def _drawio(self, existing: str, rendered: str) -> Reshaped:
        return KeptDrawing(existing, rendered, self._layout_kept, self._changed).reshaped()

    def _are_mostly_drawn(self, held: dict, drawn: dict) -> bool:
        """Whether the render drew at least half of what the file holds under the names the file gives it: a format that
        keeps its names. One that names its cells anew draws few or none of them."""
        return bool(held) and 2 * sum(1 for name in held if name in drawn) >= len(held)

    def _is_kept(self, words: str, said: set[str], keeps_names: bool) -> bool:
        """Whether a cell only the file holds goes back into the drawing: one whose words no drawn cell says; one with
        no words only when the format keeps its names."""
        return words not in said if words else keeps_names

    def _whiteboard(self, existing: str, rendered: str) -> Reshaped:
        before, after = json.loads(existing), json.loads(rendered)
        drawn = after["elements"]
        by_identity = {identity: name for name in drawn if (identity := ElementId.read(name).identity)}
        named = {name: by_identity.get(ElementId.read(name).identity, name) for name in before["elements"]}
        held = {named[name]: element for name, element in before["elements"].items()}
        before = {**before, "order": [named.get(name, name) for name in before.get("order", list(named))]}
        said = {str(element.get("text") or "") for element in drawn.values()}
        keeps_names = self._are_mostly_drawn(held, drawn)
        only_in_file = [
            name for name in before.get("order", list(held))
            if name in held and name not in drawn and self._is_kept(str(held[name].get("text") or ""), said, keeps_names)
        ]
        moved = [] if self._layout_kept else [name for name in held if name in drawn and any(held[name].get(side) != drawn[name].get(side) for side in _PLACE if side in held[name])]
        if not only_in_file and not moved:
            return Reshaped(rendered, [], [])
        for name in moved:
            drawn[name].update({side: held[name][side] for side in _PLACE if side in held[name]})
        drawn.update({name: held[name] for name in only_in_file})
        after["order"] = [*after.get("order", []), *only_in_file]
        kept = [f"{name} '{held[name].get('text', '')}'" for name in only_in_file]
        return Reshaped(json.dumps(after), kept, self._placed_new(held, drawn) if kept else [])

    def _placed_new(self, held: dict, drawn: dict) -> list[str]:
        """Each element the render drew whose words no element of the file says, by its id and words: what may have
        replaced an element kept."""
        before = {str(element.get("text") or "") for element in held.values()}
        return [f"{name} '{element.get('text')}'" for name, element in drawn.items() if element.get("text") and str(element.get("text")) not in before]
