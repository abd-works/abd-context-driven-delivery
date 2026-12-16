"""The kinds of node of a small library practice, whose schema writes a shelf's recommendations as links and whose
reading room pattern adds the readers who visit it (``patterns/reading_room``): enough of a practice for the one reader
of the schemas' ``written:`` blocks (*WrittenBlocks*) to be proven on, for the tools a kind gets, the coverage of the
schema by node tools, and how the graph keeps each relationship."""

from __future__ import annotations

from pathlib import Path

from harness.agent_tools.agent_tools import agent_toolset
from harness.graph.persistent_node import PersistentNode
from harness.guidance.node_tools import PracticeNodeTools
from harness.guidance.schema import Schema

LIBRARY_FOLDER = Path(__file__).resolve().parent


class Library:
    """The library practice: its own schema, beside this module, and its node tools."""

    key = "library"
    module_dir = LIBRARY_FOLDER
    schema = Schema.load(LIBRARY_FOLDER / "model" / "schema.yaml")
    extends = ""

    def __init__(self) -> None:
        self.node_tools = PracticeNodeTools(self)


@agent_toolset
class Bookshelf(PersistentNode):
    """A shelf of the library, which declares nothing of its links: the library's schema and the reading room pattern's
    name them."""

    _semantic_type_name = "Shelf"
    schema_types = ("shelf",)
    practice_class = Library
