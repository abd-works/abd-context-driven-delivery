"""Package. A folder of code that has no module card, as the node tools rename, move and take it away (card 456322f0d755)."""

from __future__ import annotations

from typing import TYPE_CHECKING

from harness.agent_tools import agent_tool, agent_toolset
from harness.graph.edit_write import EditWrite
from harness.graph.graph import Node
from harness.graph.persistent_node import persisted
from harness.installation.data_class import language_adapter
from harness.mcp.mcp_annotations import mcp

from cdd_guidance.practices.clean_engineering.model.folder_node import FolderNode
from cdd_guidance.practices.clean_engineering.model.module_move import ModuleNotMovable
from cdd_guidance.practices.clean_engineering.model.package_files import PackageRemoval

if TYPE_CHECKING:
    from harness.guidance.guidance import PracticeGuidance


@language_adapter(language="typescript")
@agent_toolset
class Package(FolderNode):
    """A folder of code with no module card, in a module or in another package. Its node tools add a package in it
    (``new_package``), give its folder another name (``rename``), move it with everything in it (``move_under``) and take
    it away (``remove``), and no format writes a line of it: a card makes it a module (``module.new_module``). Each names
    it by its folder."""

    _semantic_type_name = "Package"
    fact_tools = {"name": "rename"}

    @classmethod
    def from_graph_node(cls, node: Node, practice: "PracticeGuidance", file: str = "") -> Package:
        """The package standing on node, in its folder, which is no file of any format."""
        package = cls(node.name, 1).standing_on(node)
        package._loaded_from = file or node.source.file
        return package

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """No format writes a line of a package: its tools write its files themselves, and no drawing of modules shows it."""
        return EditWrite.NOTHING

    def keeps_drawn_before(self, operation: str) -> bool:
        """No edit of a package is drawn, so none keeps what a drawing drew before it."""
        return False

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> Package:
        """Take this package away and answer it: the file that opens it, such as its `__init__.py`, is deleted when it
        holds no code, and the folder when that leaves it empty. Every other file of the folder stays, named in
        files_left, and each line that still names the folder is named in mentions_left. Refused before anything is
        written: a package whose folder holds code, and one other code imports (*PackageNotRemovable*)."""
        removal = PackageRemoval(self.persisted_on, self._source_root_read, self._folder).checked()
        removal.made()
        self._files_left, self._mentions_left = removal.files_left, removal.mentions_left
        return self

    def _moved(self, to: str) -> FolderNode:
        """The package once its folder is to; refused while it holds a module, which the drawings show and the cards
        name: with a card of its own it is a module, whose move draws those again."""
        held = sorted(node.source.file for node in self._graph_node.practice.reading.in_graph.nodes("Module") if node.source.file.startswith(f"{self._folder}/"))
        if held:
            raise ModuleNotMovable(self._folder, to, f"it holds {', '.join(held)}, which drawings show; make {self._folder} a module first, with module.new_module on the module it is in, then move that")
        return super()._moved(to)
