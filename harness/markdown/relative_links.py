"""The relative links of a markdown document, which lead from the document's own folder: once the document, or a file it
links, is in another folder, each is written anew to lead where it led."""

from __future__ import annotations

import posixpath
import re

# A markdown link's target written relative to the file: not an anchor in the file, an address, or a path from the root.
RELATIVE_LINK = re.compile(r"\]\((?P<target>(?![#/]|[A-Za-z][A-Za-z0-9+.-]*:)[^)\s#]+)(?P<anchor>#[^)\s]*)?\)")


def relative_links_moved(text: str, old_folder: str, new_folder: str, old_base: str, new_base: str) -> tuple[str, dict[str, str]]:
    """text, markdown written in old_folder, as written in new_folder, both folders by their
    paths from one above them: each relative link reaches from new_folder what it reached from old_folder, a target under
    old_base, a folder a move takes to new_base, reached at its new place, and one that leads there as it is written left
    so; with each target rewritten, old to new."""
    rewritten: dict[str, str] = {}

    def reached_from_there(link: re.Match) -> str:
        target = link.group("target")
        reached = posixpath.normpath(posixpath.join(old_folder, target))
        if reached == old_base or reached.startswith(f"{old_base}/"):
            reached = new_base + reached[len(old_base):]
        if posixpath.normpath(posixpath.join(new_folder, target)) == posixpath.normpath(reached):
            return link.group(0)
        moved = posixpath.relpath(reached, new_folder)
        if moved != target:
            rewritten[target] = moved
        return f"]({moved}{link.group('anchor') or ''})"

    return RELATIVE_LINK.sub(reached_from_there, text), rewritten
