"""CodeReadWith. A model node read from code: the block it was written as in its language, and the code above its first
child, kept so a render into the same language writes both back."""

from __future__ import annotations

from typing import Optional

from harness.graph.graph import Graph
from harness.graph.persistent_node import PersistentNode

from cdd_guidance.practices.source_code.code_body import CodeBody, WrittenBlock


class CodeReadWith(PersistentNode):
    """*CodeReadWith* is a model node a practice reads from code: a story map's epic, story, scenario or step read from
    a story test, or a describe block or observation read from a spec. It keeps the block it was written as
    (``written``), how its language spelled it, and the code above its first child (``setup``), so a render into the
    same language writes both back rather than writing them again from the node's name."""

    def __init__(self, name: str, sequential_order: int = 1, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        self.written: Optional[WrittenBlock] = None
        self.setup = CodeBody()
