"""MovesTold. A rename or a move of a node gives it, and every node under it, a new path (*LinksToMoved*). A link kept
outside every practice's files, which no node of the knowledge graph holds, such as the `Story:` links of a session's
idea file, is told the new paths by whoever keeps it, set on the graph as it is made, as a session's graph tells its chat
the writes that failed (*WriteFailuresTold*)."""

from __future__ import annotations

from collections.abc import Callable


class MovesTold:
    """Who is told each rename or move of a node: nobody, until a session's graph keeps links of its own."""

    def moved(self, practice: str, moved_to: Callable[[str], str]) -> None:
        """A node of the practice keyed practice was renamed or moved: moved_to answers the path a node at a path is at
        now, the path itself for one the edit left where it was."""
