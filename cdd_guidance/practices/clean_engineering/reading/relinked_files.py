"""RelinkedFiles. The code files whose links a refresh works out again: each file it read again; each file holding a
node the refresh kept that lost an edge to a node it dropped, since what it reached there is a new node now; and each
code file whose text names what the refresh changed: a class the files read again declare or declared before, or a
member name those files declare a different number of times than before, since a call there may reach a node of that
name now, or another one now that one is gone. A member name the files declare as often as before reaches the same
nodes it did, so a file that only uses the same word for a thing of its own, as a local named ``total`` beside a
``Cart.total``, is not linked again. A whole read links every file. Every other file's edges stay as the graph holds
them, so a refresh of a few files in a graph of the whole repository links a handful of files, not every member the
graph holds (#124)."""

from __future__ import annotations

import re
from collections import Counter
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import GraphReading

# The node types whose names a call or a statement can reach a node of: a class named outright, or a member called or
# read.
_LINKED_TYPES = ("OoadClass", "Operation", "Property")
_CLASS_TYPE = "OoadClass"
# A name as code writes one.
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")


class RelinkedFiles:
    """The files a read links, worked out once for the read."""

    def __init__(self, reading: "GraphReading") -> None:
        in_graph = reading.in_graph
        read_now = in_graph.nodes_read_now()
        self._files: set[str] | None = None
        # The names a file must use to be linked again for what it names, on a refresh.
        self.changed_names: set[str] = set()
        if len(read_now) == len(in_graph.nodes()):
            return
        files = {node.source.file for node in read_now if node.source.file}
        changed = self.changed_names = changed_names(read_now, in_graph.loading.forgotten_names)
        held = {node.source.file for node in in_graph.nodes() if node.type in _LINKED_TYPES and node.source.file}
        text_of = reading.code_index.answers.text_of
        naming = {file for file in held - files if names_any(text_of(file), changed)}
        self._files = files | (in_graph.loading.unlinked_files & held) | naming

    def links(self, file: str | None) -> bool:
        """Whether the read links what the code of file reaches: every file on a whole read."""
        return self._files is None or file in self._files

    @property
    def files(self) -> set[str]:
        """The files the read links; none on a whole read, which links every file."""
        return set(self._files or ())

    @property
    def is_partial(self) -> bool:
        """Whether the read links only some files, as a refresh does, so the nodes it links again keep the edges they
        had until it drops them."""
        return self._files is not None


def changed_names(read_now: list, forgotten: Counter) -> set[str]:
    """The names a refresh changed what a file's code can reach by: every class name read now or dropped, since a file
    naming one may import or annotate the class's new node, and each name declared a different number of times now
    (``names_declared_differently``)."""
    classes = {node.name for node in read_now if node.type == _CLASS_TYPE} | {name for kind, name in forgotten if kind == _CLASS_TYPE}
    return classes | names_declared_differently(read_now, forgotten)


def names_declared_differently(read_now: list, forgotten: Counter) -> set[str]:
    """Each class or member name the nodes read now declare a different number of times than the nodes the refresh
    dropped did: a call there may reach a node of that name now, or another one now that one is gone. A name declared as
    often as before reaches the same nodes it did; a call that reached a node the refresh dropped is in a file that lost
    an edge, and linked again for that."""
    before = Counter({key: count for key, count in forgotten.items() if key[0] in _LINKED_TYPES})
    now = Counter((node.type, node.name) for node in read_now if node.type in _LINKED_TYPES)
    return {name for (kind, name) in before.keys() | now.keys() if before[(kind, name)] != now[(kind, name)]}


def names_any(text: str, names: set[str]) -> bool:
    """Whether text, written as code, uses one of names as a word. Its words are read only when it holds one of names
    at all, since every code file the graph holds is asked on each refresh and most hold none."""
    held = {name for name in names if name in text}
    return bool(held) and not held.isdisjoint(_WORD.findall(text))
