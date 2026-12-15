"""GraphRebuilt. Why a graph is opened again instead of made current from what it held or saved (CDR 0005 §5): no
saved graph, one that cannot be read or is in another shape, one whose manifest is missing or names other roots,
practices or overlays, a refresh that failed, or more than a quarter of the files changed. A graph opened by names is
opened by names again, reading only the files that hold the names (``GraphReads.open_names``), so the words say the graph
was opened again, never that it was read whole. Opening again is never silent: the reason goes in the progress a caller
sees, in the answer of the load, and in a ``graph`` line of the session's log.
"""

from __future__ import annotations

# More than this share of the files a graph reads changed makes a whole read as cheap as a partial one, and simpler.
REBUILD_SHARE_OF_CHANGED_FILES = 0.25


class GraphRebuilt:
    """The reason a graph is opened again, one line of plain words, such as "the saved graph is in shape 7, not 8"."""

    def __init__(self, reason: str) -> None:
        self.reason = " ".join(reason.split())

    @classmethod
    def from_reasons(cls, reasons: list[str]) -> GraphRebuilt:
        """A rebuild for every one of reasons, such as each way a saved graph's key differs from the graph's now."""
        return cls("; ".join(reasons))

    @classmethod
    def from_failure(cls, failure: BaseException) -> GraphRebuilt:
        """A rebuild because a refresh failed with failure, named by the first line of what it said."""
        said = str(failure).strip().splitlines()
        return cls(f"the last refresh failed: {said[0] if said else type(failure).__name__}")

    @classmethod
    def from_changes(cls, changed: int, files: int) -> GraphRebuilt:
        """A rebuild because changed of the files a graph reads changed, more than a quarter of them."""
        return cls(f"{changed} of the {files} files the graph reads changed, more than a quarter of them")

    @property
    def progress(self) -> str:
        """What a caller sees while the graph is opened again."""
        return f"Opening the graph again: {self.reason}"

    def __eq__(self, other: object) -> bool:
        return isinstance(other, GraphRebuilt) and other.reason == self.reason

    def __hash__(self) -> int:
        return hash(self.reason)

    def __repr__(self) -> str:
        return f"GraphRebuilt({self.reason!r})"
