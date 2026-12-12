"""How a compared fact is written on a node, and the facts each folder of the code keeps about the other folders: the
imports of it that close a cycle and the sibling modules it imports. What of a module's subtree leaves it is
``module_exposure.py``'s."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.reading.compared_reads import FactReads
from cdd_guidance.practices.clean_engineering.measures.read_facts import IMPORTED_MODULES_FACT, IMPORTING_MODULES_FACT, MODULE_IMPORT_LOOPS_FACT, is_under
from cdd_guidance.practices.clean_engineering.reading.import_cycles import ImportCycles

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes
    from harness.graph.saved_graph import FactValue

# The node types a folder of code is read as: a module, which has a module card, or a package, which has none.
FOLDER_TYPES = ("Module", "Package")


def record_fact(node: "Node", key: str, fact: "FactValue") -> None:
    """Record fact on node when it says something, or when the node holds an older answer the fact replaces: a node a
    refresh kept holds the facts of the build before, and a node that never found anything keeps no empty fact, so the
    saved graph stays small. A node that already holds the same answer is left as it is: a refresh records every
    operation's facts again, most of them unchanged, and setting each again noted it as a change to weigh (card
    2f5349326f11)."""
    data = node.data
    if key in data and data[key] == fact:
        return
    if fact or node.has_fact(key):
        node.set_fact(key, fact)


def own_fact(node: "Node", key: str) -> "FactValue":
    """The fact node itself records, or none: what ``record_fact`` left. A node that records no fact of its own would
    otherwise answer the nearest ancestor's (``Node.get_fact``), so a module would report its parent module's finding."""
    return node.get_fact(key) if node.has_fact(key) else None


def parent_folder(path: str) -> str:
    """The folder that holds path, from the source root; empty for a path at the root."""
    return path.rsplit("/", 1)[0] if "/" in path else ""


def folders_of(in_graph: "PracticeNodes") -> list["Node"]:
    """Every folder the practice holds: its modules, then its packages."""
    return [folder for kind in FOLDER_TYPES for folder in in_graph.nodes(kind)]


def imported_folders(folder: "Node") -> list["Node"]:
    """The folders folder depends on: the nodes its ``dependsOn`` edges lead to."""
    return [edge.child for edge in folder.graph.edges.from_parent("dependsOn", folder)]


class ModuleOwners:
    """The module each folder of the code belongs to. A module is a folder that owns a module card; a folder with source
    and no card is a package, which only organizes the inside of the nearest module above it. A package with no module
    above it has nothing to belong to, so it stands as its own unit."""

    def __init__(self, folders: list["Node"]) -> None:
        self._modules = {folder.source.file: folder for folder in folders if folder.type == "Module" and folder.source.file}

    @property
    def modules(self) -> dict[str, "Node"]:
        """Every module, by its path from the source root."""
        return self._modules

    def module_path(self, path: str | None) -> str:
        """The path of the module that holds the folder at path: the nearest module at or above it; empty for none."""
        held = [module for module in self._modules if is_under(path, module)]
        return max(held, key=len, default="")

    def unit_of(self, folder: "Node") -> "Node":
        """The module folder belongs to, or folder itself when no module holds it."""
        return self._modules.get(self.module_path(folder.source.file), folder)


class FolderImportCycles:
    """Each unit's imports that close a cycle of units (``import_cycles``: the unit imported and the cycle's size), in
    name order; every folder keeps it, empty when it closes none.

    A unit is a module, with every file and package inside it (``ModuleOwners``): packages only organize the inside of a
    module, and the module changes and is tested as one unit, so the imports between its files, between it and its
    packages, or between two of its packages, are never a cycle the one-way dependency rule reports; an import from any
    of them into another module is the module's."""

    # What it reads of the graph and writes there, so a refresh runs it again only when what it reads changed.
    reads = FactReads(("import_cycles",), types=frozenset(FOLDER_TYPES), edges=frozenset({"dependsOn"}))

    def __init__(self, in_graph: "PracticeNodes") -> None:
        self._folders = folders_of(in_graph)
        self._owners = ModuleOwners(self._folders)

    def record(self) -> None:
        imports: dict[str, set[str]] = {}
        names: dict[str, str] = {}
        for folder in self._folders:
            unit = self._owners.unit_of(folder)
            names[unit.node_id] = unit.name
            imported_units = {self._owners.unit_of(imported) for imported in imported_folders(folder)}
            imports.setdefault(unit.node_id, set()).update(other.node_id for other in imported_units if other is not unit)
        cycles: dict[str, list[list]] = {folder.node_id: [] for folder in self._folders}
        for importer, imported, size in ImportCycles(imports).imports_in_cycles():
            cycles[importer].append([names[imported], size])
        for folder in self._folders:
            folder.set_fact("import_cycles", cycles[folder.node_id])


class ModuleImports:
    """The imports between modules, which every module measure reads. A module is a folder that owns a module card; a
    folder with source and no card is a package, a part of the nearest module above it, so a module imports what it
    and every package inside it import, counted as the modules that hold the folders imported, never as packages and
    never as itself. Each module keeps the paths of the modules it imports (``imported_modules``), of the modules that
    import it (``importing_modules``), and the modules it imports that close a loop of modules (``module_import_loops``:
    the module imported and the loop's size). A package keeps none of them."""

    # What it reads of the graph and writes there, so a refresh runs it again only when what it reads changed.
    reads = FactReads((IMPORTED_MODULES_FACT, IMPORTING_MODULES_FACT, MODULE_IMPORT_LOOPS_FACT), types=frozenset(FOLDER_TYPES), edges=frozenset({"dependsOn"}))

    def __init__(self, in_graph: "PracticeNodes") -> None:
        self._folders = folders_of(in_graph)
        self._owners = ModuleOwners(self._folders)
        self._modules = self._owners.modules

    def record(self) -> None:
        imports: dict[str, set[str]] = {path: set() for path in self._modules}
        for folder in self._folders:
            importer = self._owners.module_path(folder.source.file)
            for imported in imported_folders(folder):
                owner = self._owners.module_path(imported.source.file)
                if importer and owner and owner != importer:
                    imports[importer].add(owner)
        importing: dict[str, set[str]] = {path: set() for path in self._modules}
        for importer, imported in imports.items():
            for path in imported:
                importing[path].add(importer)
        loops: dict[str, list[list]] = {path: [] for path in self._modules}
        for importer, imported, size in ImportCycles(imports).imports_in_cycles():
            loops[importer].append([self._modules[imported].name, size])
        for path, module in self._modules.items():
            module.set_fact(IMPORTED_MODULES_FACT, sorted(imports[path]))
            module.set_fact(IMPORTING_MODULES_FACT, sorted(importing[path]))
            module.set_fact(MODULE_IMPORT_LOOPS_FACT, loops[path])


class SiblingFanOut:
    """The sibling modules each module imports from (``sibling_modules_imported``): the other modules in the folder that
    holds it, which it or any folder beneath it depends on, by their paths."""

    # What it reads of the graph and writes there, so a refresh runs it again only when what it reads changed.
    reads = FactReads(("sibling_modules_imported",), types=frozenset(FOLDER_TYPES), edges=frozenset({"dependsOn"}))

    def __init__(self, in_graph: "PracticeNodes") -> None:
        self._modules = in_graph.nodes("Module")
        self._folders = folders_of(in_graph)

    def record(self) -> None:
        for module in self._modules:
            siblings = self._siblings(module)
            imported = {sibling for target in self._imports_under(module) for sibling in siblings if is_under(target, sibling)}
            module.set_fact("sibling_modules_imported", sorted(imported))

    def _siblings(self, module: "Node") -> list[str]:
        parent = parent_folder(module.source.file or "")
        return [
            other.source.file
            for other in self._modules
            if other is not module and other.source.file and parent_folder(other.source.file) == parent
        ]

    def _imports_under(self, module: "Node") -> set[str]:
        """Folder paths imported by the module's folder and every folder beneath it."""
        return {
            imported.source.file
            for folder in self._folders
            if is_under(folder.source.file, module.source.file)
            for imported in imported_folders(folder)
            if imported.source.file
        }
