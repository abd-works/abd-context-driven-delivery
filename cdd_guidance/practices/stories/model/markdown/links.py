"""Links a story map and its story files carry.

A story map's epic or story drawn from the knowledge graph links to its entry in ``story-map.md`` and a story to its own
file and to the prototype of each screen it is shown on, each place carried on the part from its node (*NodeLinks*);
a part no node made stays plain text.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import TYPE_CHECKING, Dict, List, Optional, Tuple
from urllib.parse import unquote

from harness.guidance.link_target import LinkTarget
from harness.markdown.markdown import heading_anchor

if TYPE_CHECKING:
    from cdd_guidance.practices.stories.model.story_map import Story, StoryNode

# A markdown link, `[label](target)`.
LINK = re.compile(r"\[([^\]\n]+)\]\(([^)\s]*)\)")
# A link's target that is a web address or another scheme's, such as `https:` or `mailto:`, never a path on disk: a
# scheme is two letters or more, where a drive, `C:`, is one.
_WEB_ADDRESS = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]+:")



def unlink(text: str) -> str:
    """Markdown text with every ``[label](target)`` link reduced to its label."""
    return LINK.sub(lambda match: match.group(1), text)


def links_to_gone_taken_off(heading: str, folder: Path) -> str:
    """heading with each link to a file or folder that is not on disk reduced to its label, each path read from folder,
    the folder of the file heading is in; a link to a web address, or to a heading of the same file, as it is. A link
    that leads nowhere sends whoever follows it to a page that is not there (card c5873405647e)."""
    def kept(link: re.Match) -> str:
        target = unquote(link.group(2).partition("#")[0])
        if not target or _WEB_ADDRESS.match(target):
            return link.group(0)
        return link.group(0) if os.path.exists(folder / target) else link.group(1)

    return LINK.sub(kept, heading)


def linked_at_name(heading: str, name: str, target: str) -> str:
    """heading with its last mention of name, the node it heads, written as a link to target; as it is when target is
    empty or heading does not name it."""
    at = heading.rstrip().rfind(name)
    if not target or not name or at < 0:
        return heading
    return f"{heading[:at]}[{name}]({target}){heading[at + len(name):]}"


def linked_as_read(read: str, heading: str) -> str:
    """heading, written anew for a node whose heading was read, with the link read carried around the node's name, when
    read carried one link: where heading says the same words around it, a renamed story, epic or scenario keeps its
    link, at the heading that names it under its new name (``_anchor_renamed``); else where heading still ends with the
    words the link held (``_linked_where_named``). heading as it is otherwise. A heading of an outline story map and of
    a scenarios file both keep their link this way (card 9d08cfbe8d98)."""
    read = read.strip()
    links = list(LINK.finditer(read))
    if len(links) != 1:
        return heading
    link = links[0]
    ending = heading[len(heading.rstrip("\r\n")):]
    heading = heading.rstrip("\r\n")
    before, after = unlink(read[:link.start()]), unlink(read[link.end():])
    if not heading.startswith(before) or not heading.endswith(after) or len(heading) <= len(before) + len(after):
        return _linked_where_named(heading, link, after) + ending
    name = heading[len(before):len(heading) - len(after)]
    return f"{read[:link.start()]}[{name}]({_anchor_renamed(link.group(2), link.group(1), name)}){read[link.end():]}{ending}"


def _linked_where_named(heading: str, link: re.Match, after: str) -> str:
    """heading with link put back around the words it linked, where heading still ends with them before after, the
    words that followed the link: a story given another actor or another kind keeps its link to its scenarios file,
    since only the words before its name changed, and a scenario made an outline keeps its link; heading as it is when
    those words are gone from its end, as when the name and the words before it both changed."""
    end = len(heading) - len(after)
    if not heading.endswith(after) or not heading[:end].endswith(link.group(1)):
        return heading
    return f"{heading[:end - len(link.group(1))]}{link.group(0)}{heading[end:]}"


def _anchor_renamed(target: str, old: str, new: str) -> str:
    """target, a link a heading named old carried, leading to the heading that names it new: an anchor that names the
    heading by old, such as ``#story-trace-story`` for ``Story: Trace Story``, names it by new, which the rename writes
    on that heading too, so the link does not lead to a heading no longer there (card 13ae4a805e89); the number GitHub
    gives a second heading of one name (``-1``) is kept. Any other target is as it was."""
    file, hash_mark, anchor = target.partition("#")
    words = heading_anchor(old)
    named = re.fullmatch(rf"(?P<head>.*?){re.escape(words)}(?P<number>-\d+)?", anchor) if hash_mark and words else None
    if named is None:
        return target
    return f"{file}#{named.group('head')}{heading_anchor(new)}{named.group('number') or ''}"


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
