"""A Bookshop after one node of it was moved, with what each format says of it and what a fresh read of its files says."""

from __future__ import annotations

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, Shop

_FORMATS = ("drawio", "claude_artifact", "python", "typescript", "javascript")


class Moved:
    """A Bookshop of files, the knowledge graph of which is read, after tool moved the node at path, as file writes it,
    under parent, or before it when tool is a move_before, as parent_file writes that one."""

    def __init__(self, path: str, parent: str, files: dict | None = None, tool: str = "story.move_under", file: str = MAP, parent_file: str = MAP) -> None:
        self.shop = Shop({**FILES, **(files or {})})
        self.shop.said_by_the_graph()
        beside = "other" if tool.endswith("move_before") else "parent"
        self.answer = self.shop.answer(tool, file=file, read_path=path, **{beside: {"file": parent_file, "read_path": parent}})
        self.failed = [failed for format in _FORMATS if (failed := self.shop.graph.changes.failure_of(format))]
        self.said = self.shop.said_by_the_graph()
        self.read_again = Shop.read_again_from(self.shop).said_by_the_graph()

    @property
    def map(self) -> str:
        return self.shop.text(MAP)
