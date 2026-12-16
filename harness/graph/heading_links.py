"""HeadingLinks. A markdown link names a heading by its anchor, the heading's words as GitHub writes them, so a link to
`#late--job` leads nowhere once an edit makes `## Late : Job` read `## Late : Task`, whether the edit renames the node or
only rewords its heading, as setting a class's bases does. Every edit a node tool saves is wrapped here: each heading of
a markdown file the edit wrote whose anchor it changed is found from what the file held before and after, and each link
of every markdown document of the project to that heading, in the same file too, is led to the new anchor, its words
given the node's new name when they were its old name alone. The markdown writer leads them, one way for every practice
(card a8a4d9d9dfb9): links in code files, such as a story test's model header, are code's to write, and a link the graph
holds as an edge is led by its holder's own relink (*LinksToMoved*) before this pass reads it."""

from __future__ import annotations

import posixpath
import re
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, NamedTuple
from urllib.parse import unquote

from harness.graph.file_lines import searched_text
from harness.graph.skipped_folders import WALKS, scanned_files
from harness.markdown.markdown import MarkdownText
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Graph

# A link to a heading: its words, the file it names, none for one in the same document, and the anchor.
_LINK = re.compile(r"\[(?P<words>[^\]]*)\]\((?P<file>[^)#\s]*)#(?P<anchor>[^)\s]+)\)")
_MARKDOWN = ".md"
# Where a heading's name ends: before its stereotypes, its base classes or the file it names.
_NAME_ENDS = re.compile(r" <<| :| \(")


class Reworded(NamedTuple):
    """A heading an edit gave other words: the anchor a link names it by now, and the node's name before and after."""

    anchor: str
    old_name: str
    new_name: str


class HeadingsReworded(NamedTuple):
    """The headings of one markdown file an edit gave other words, by the anchor each had, and every anchor of the file
    once the edit is made."""

    reworded: dict[str, Reworded]
    anchors_now: frozenset[str]


class HeadingLinks:
    """The links of every markdown document under root to a heading an edit of graph gives other words."""

    def __init__(self, graph: Graph, root: Path) -> None:
        self._graph = graph
        self._root = root

    @contextmanager
    def led_on(self) -> Iterator[None]:
        """Run the edit, then lead each link to a heading of a markdown file it wrote whose anchor it changed, and have the
        graph read each file so written again. A heading is paired with itself by its place among the file's headings,
        only when the edit left as many and took the words it had out: a move reorders headings and changes no anchor."""
        texts = self._graph.file_texts
        with texts.noted(is_edit=False) as noted:
            yield
        reworded = {path: headings for path in noted.wrote if path.suffix == _MARKDOWN and (headings := _reworded(noted.before.get(path), noted.wrote[path])) is not None}
        if not reworded:
            return
        written = self._links_led(reworded, list(noted.wrote))
        if written:
            self._graph.reads.refresh([str(path) for path in written], checks=False)

    def _links_led(self, reworded: dict[Path, HeadingsReworded], wrote: list[Path]) -> list[Path]:
        """Write each document linking to a heading reworded names, by its document and old anchor, with the link led
        on; each document written."""
        linking = re.compile(rf"#(?:{'|'.join(sorted({re.escape(anchor) for headings in reworded.values() for anchor in headings.reworded}))})\)")
        texts, written = self._graph.file_texts, []
        for document in self._documents_linking(linking, wrote):
            if document not in wrote and texts.changed_since_kept(document):
                # Changed by another hand since the graph kept it: its links stand where that hand left them.
                texts.forget(document)
            lines = texts.of(document)
            now = [_leading(document, line, reworded, document in wrote) if linking.search(line) else line for line in lines]
            if now != lines:
                texts.write(document, now)
                written.append(document)
        return written

    def _documents_linking(self, linking: re.Pattern[str], wrote: list[Path]) -> list[Path]:
        """Every markdown document under root whose text linking finds, whether a practice reads it or not, and each the
        edit wrote, whose text on disk may not hold its writes yet."""
        with WALKS.walked_once():
            documents = scanned_files(self._root, {_MARKDOWN}, entering_context=True)
        found = [whole_path(path) for path in documents if linking.search(searched_text(path))]
        return list(dict.fromkeys([*(path for path in wrote if path.suffix == _MARKDOWN), *found]))


def _reworded(before: str | None, after: str | None) -> HeadingsReworded | None:
    """Each heading of a markdown file whose anchor its text before gives and after does not, by that old anchor: only
    when the file has as many headings after, and a heading's words are gone from as many places as they left, so a
    heading moved among the others is no reword. A heading whose anchor is numbered among headings of the same words is
    led too when one of those is reworded."""
    if before is None or after is None:
        return None
    was, now = MarkdownText(before), MarkdownText(after)
    titles_was, titles_now = [heading for *_, heading in was.headings()], [heading for *_, heading in now.headings()]
    if len(titles_was) != len(titles_now) or titles_was == titles_now:
        return None
    left, kept = Counter(titles_was), Counter(titles_now)
    places = [at for at, (old, new) in enumerate(zip(titles_was, titles_now)) if old != new and left[old] > kept[old]]
    if not places:
        return None
    reworded_titles = {titles_was[at] for at in places}
    anchors_was, anchors_now = [each.anchor for each in was.sections()], [each.anchor for each in now.sections()]
    led = {at for at, title in enumerate(titles_was) if at in places or (title in reworded_titles and title == titles_now[at])}
    reworded = {anchors_was[at]: Reworded(anchors_now[at], _name(titles_was[at]), _name(titles_now[at])) for at in sorted(led) if anchors_was[at] != anchors_now[at]}
    return HeadingsReworded(reworded, frozenset(anchors_now)) if reworded else None


def _name(heading: str) -> str:
    """The node's name a heading gives: its words up to its stereotypes, its bases or the file it names."""
    return _NAME_ENDS.split(heading, maxsplit=1)[0].strip().strip("`*")


def _leading(document: Path, line: str, reworded: dict[Path, HeadingsReworded], is_written: bool) -> str:
    """line, of document, with each link to a heading reworded names led to it, its words the node's new name when they
    were its old one alone. In a document the edit wrote, a link to an anchor some heading has once the edit is made may
    be one the edit led already, as a bounded context's file leads its links to an aggregate whose heading's number
    another's rename changed, so only a link to an anchor no heading has any more is led there."""
    for found in reversed(list(_LINK.finditer(line))):
        target = whole_path(Path(posixpath.normpath(posixpath.join(document.parent.as_posix(), unquote(found["file"]))))) if found["file"] else document
        headings, anchor = reworded.get(target), unquote(found["anchor"])
        led = headings.reworded.get(anchor) if headings is not None else None
        if led is None or (is_written and anchor in headings.anchors_now):
            continue
        start, end = found.span("anchor")
        line = f"{line[:start]}{led.anchor}{line[end:]}"
        words = found["words"]
        if led.old_name != led.new_name and words.strip("`*") == led.old_name:
            start, end = found.span("words")
            line = f"{line[:start]}{words.replace(led.old_name, led.new_name)}{line[end:]}"
    return line
