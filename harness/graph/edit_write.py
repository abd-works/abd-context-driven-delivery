"""EditWrite. How one format writes one edit of a node, as the node's kind decides it (``PersistentNode.writes_edit_in``):
the one answer every format's write and the order of the writes read. Each edit the change log keeps is incorporated in
every other format (``PersistentNode.incorporate``) as one of four writes on the node's own lines there: written over (a
rename, a field), taken out (a removal), put in (an addition), or taken out and put in where its new parent places it (a
move); a format that holds no place of the node has nothing to write, and says so."""

from __future__ import annotations

from enum import Enum


class EditWrite(Enum):
    """How a format writes one edit of a node. The file its tools named the node by writes it as the edit is made
    when it is ``OWN_LINES`` or ``RENDERED`` there; any other way is written as every other format is, once the graph
    has taken the edit."""

    # Its own lines in the file its tools named it by, a heading and the lines under it or a code block, as the edit is
    # made.
    OWN_LINES = "own_lines"
    # The node rendered through the format's adapter over its own span there (``PersistentNode._span_rendered``).
    RENDERED = "rendered"
    # Rendered so too, in a code file the graph reads the edit from once it took it from the file its tools named the
    # node by, as a class's code is.
    RENDERED_ONCE_TAKEN = "rendered_once_taken"
    # Its card's heading lines in a markdown file besides its own: a move, a description, a removal.
    CARD = "card"
    # Taken out where the format writes it (*RemovalWritten*).
    REMOVAL = "removal"
    # Its name written where the format writes it.
    RENAMED = "renamed"
    # The drawing drawn again from the graph.
    DRAWN_AGAIN = "drawn_again"
    # Taken out of the drawing that showed it and put in the drawing beside the file its new parent places it in, each
    # drawn again from the graph, a cell a person placed keeping its place where the drawing stays the same
    # (``PersistentNode._drawn_moved``).
    MOVED = "moved"
    # Nothing the format writes changes, as code keeps no order of a model's nodes and no description.
    NOTHING = "nothing"
