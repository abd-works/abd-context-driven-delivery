"""Links a story map and its story files carry.

A story map's epic or story drawn from the knowledge graph links to its entry in ``story-map.md`` and a story to its own
file and to the prototype of each screen it is shown on, each place carried on the part from its node (*NodeLinks*);
a part no node made stays plain text. A domain term in a step links to its heading in a model document.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple

from cdd_guidance.practices.stories.model.node_links import LinkTarget

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Story, StoryNode

_LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]*)\)")



def unlink(text: str) -> str:
    """Markdown text with every ``[label](target)`` link reduced to its label."""
    return _LINK.sub(lambda match: match.group(1), text)


class DomainTermLinks:
    """The link each domain term has in a story's notes, ``++[Cart](domain-model.md#cart-entity)++``, so a step that
    names the term underlined, ``++Cart++``, is written with the same link. A step read from code names its terms
    without links, which the notes of its story keep."""

    _LINKED = re.compile(r"\+\+\[([^\]\n]+)\]\(([^)\n]*)\)\+\+")
    _UNDERLINED = re.compile(r"\+\+([^\[\]+\n]+?)\+\+")

    def __init__(self, notes: str) -> None:
        self._targets = {label.strip(): target for label, target in self._LINKED.findall(notes)}

    def linked(self, line: str) -> str:
        """line with each underlined term the notes link written as that link; every other term as it is."""
        return self._UNDERLINED.sub(self._link_of, line)

    def targets(self) -> Dict[str, str]:
        """Each term the notes link, with the target its link names, as written (``domain-model.md#cart-entity``)."""
        return dict(self._targets)

    def _link_of(self, match: re.Match) -> str:
        target = self._targets.get(match.group(1).strip())
        return f"++[{match.group(1)}]({target})++" if target else match.group(0)


# The prefix the draw.io editor of VS Code and Cursor gives the data it links a cell to a file with.
CODE_LINK = "hedietLinkedDataV1"


class StoryMapLinks:
    """Where each epic and story of a story map drawn in a folder links, written from that folder: the places the part
    carries from its node in the knowledge graph (*NodeLinks*), its ``story-map.md`` entry, a story's own file and the
    prototypes of the screens it is shown on. A part no node made, such as one of a map read from its file, carries
    none, so it is drawn without a link."""

    def __init__(self, folder: Path | str) -> None:
        """The links of a story map drawn in folder, each written as a path from it."""
        self._folder = Path(folder).resolve()

    def entry_for(self, node: "StoryNode") -> str:
        """The node's ``story-map.md#anchor`` link; empty for a node its graph node gives no story map entry."""
        return self.written(node.node_links.entry)

    def story_file(self, story: "Story") -> str:
        """The link to the story's own scenarios file, else to the heading that names it in a file holding others, else
        to its story test in code; empty when no file but the story map writes it."""
        return self.written(story.node_links.file)

    def target(self, node: "StoryNode") -> Optional[LinkTarget]:
        """The place node's link leads: a story's own file, else its story map entry; none when it carries neither."""
        return node.node_links.file or node.node_links.entry

    def story_path(self, story: "Story") -> Optional[Path]:
        """The file that writes the story's scenarios, which its link leads to; none when it carries none."""
        target = story.node_links.file
        return target.path if target is not None else None

    def screen_files(self, story: "Story") -> List[Tuple[str, Path]]:
        """Each screen the story is shown on whose prototype is a file in the folder the graph reads, with that file."""
        return list(story.node_links.screens)

    def written(self, target: Optional[LinkTarget]) -> str:
        """target as a link from the folder, at its heading's anchor when it has one; empty for no target."""
        if target is None:
            return ""
        return self.relative(target.path) + (f"#{target.anchor}" if target.anchor else "")

    def code_link(self, target: Optional[LinkTarget]) -> Dict[str, str]:
        """The cell attributes the draw.io editor of VS Code and Cursor opens target with.

        That editor does not follow a cell's ``link`` to a file in the workspace; with its Code Link on, selecting a
        cell opens the file its ``hedietLinkedDataV1`` attributes name, relative to the diagram file itself, at the
        line they name, counted from 0: the heading target's anchor names, else the file's first line. Empty for no
        target."""
        if target is None:
            return {}
        line = str(target.line - 1 if target.anchor else 0)
        return {
            f"{CODE_LINK}_path": f"../{self.relative(target.path)}",
            f"{CODE_LINK}_start_line_x-num": line, f"{CODE_LINK}_start_col_x-num": "0",
            f"{CODE_LINK}_end_line_x-num": line, f"{CODE_LINK}_end_col_x-num": "0",
        }

    def relative(self, target: Path) -> str:
        """target as a path from the folder the links are written in; as it is when it sits on another drive."""
        try:
            return Path(os.path.relpath(target, self._folder)).as_posix()
        except ValueError:  # another drive on Windows
            return target.as_posix()
