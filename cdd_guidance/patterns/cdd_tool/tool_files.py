"""ToolFiles - the files a folder of the code must have read before the CDD tool overlay can hang its tools under it;
AnnotationFiles - those the CDD annotations area must have read before it lists every CDD annotation."""

from __future__ import annotations

import re
from pathlib import Path

from harness.graph.graph import Node
from harness.graph.graph_sources import GraphSources

from cdd_guidance.practices.clean_engineering.reading.folder_facts import FOLDER_TYPES
from cdd_guidance.practices.clean_engineering.reading.folder_files import FolderFiles

# A class annotated bare @agent_toolset, which the overlay types as a domain class (``ToolTyping.is_domain_class``).
_TOOLSET_LINE = re.compile(r"^@agent_toolset\s*$", re.MULTILINE)
_PYTHON = frozenset({".py"})
# The module that declares Annotation, the class every CDD annotation derives from, and a line importing from it.
_ANNOTATION_MODULE = Path("harness/annotations/annotation.py")
_IMPORTS_ANNOTATION = re.compile(r"^(?:from harness\.annotations\.annotation import|import harness\.annotations\.annotation)", re.MULTILINE)
# A module-level line assigning a class, or an instance of it, to a name, as `mcp = Mcp` declares @mcp.
_NAME_ASSIGNED = re.compile(r"^[A-Za-z_]\w*\s*(?::[^=\n]+)?=\s*([A-Z]\w*)\s*(?:\(|$)", re.MULTILINE)


class ToolFiles:
    """The files of one folder of the code, a package or a module, that the overlay reads for it on a graph opened by
    names: the overlay types only classes the graph has read, and opening a folder there reads none of its files, so its
    domain module showed nowhere until a person opened the tool's own class. First the folder's own files whose text
    declares a tool, found by their text alone; once those are read, the files declaring the classes those tools take
    as bases, whose published operations make a tool's shared bases. Only files the graph has not read are named."""

    def __init__(self, folder: Node) -> None:
        self._folder = folder

    def unread(self) -> list[Path]:
        folder = self._folder
        if folder.type not in FOLDER_TYPES or folder.practice is None:
            return []
        reads = folder.graph.reads
        own = FolderFiles(Path(folder.practice.reading.in_graph.source_root) / folder.source.file, _PYTHON).own()
        tools = [file for file in own if _declares_tool(file)]
        unread = [file for file in tools if not reads.has_read(file)]
        return unread or [file for file in self._bases_of(tools) if not reads.has_read(file)]

    def _bases_of(self, tools: list[Path]) -> list[Path]:
        """The files declaring the base classes of every class read from tools."""
        in_graph = self._folder.practice.reading.in_graph
        root = Path(in_graph.source_root)
        named = {file.resolve() for file in tools}
        classes = [node for node in in_graph.nodes("OoadClass") if (root / node.source.file).resolve() in named]
        edges = self._folder.graph.edges
        return list(dict.fromkeys(root / edge.child.source.file for node in classes for edge in edges.from_parent("baseClass", node) if edge.child.source.file))


def _declares_tool(file: Path) -> bool:
    """Whether the text of file declares a class annotated bare @agent_toolset; a file that cannot be read as text
    declares none here, and its read reports it."""
    try:
        return _TOOLSET_LINE.search(file.read_text(encoding="utf-8")) is not None
    except (OSError, UnicodeDecodeError):
        return False


class AnnotationFiles:
    """The files the CDD annotations area reads when it is opened on a graph opened by names: Clean Engineering makes an
    annotation from its declaration only once the file declaring it is read (``AnnotationLinks.declared_as``), and the
    overlay types it a CDD annotation only once its class's bases reach Annotation, so nothing filled the area before a
    tool was read. Found by their text alone: the module declaring Annotation, then each of harness's own files that
    imports from it and assigns to a module-level name a class the file declares. Only files the graph has not read are
    named."""

    def __init__(self, area: Node) -> None:
        self._area = area

    def unread(self) -> list[Path]:
        area = self._area
        if area.practice is None:
            return []
        reads = area.graph.reads
        root = Path(area.practice.reading.in_graph.source_root)
        declaring = root / _ANNOTATION_MODULE
        harness = declaring.parent.parent
        candidates = [file for file in GraphSources(area.graph).files if file.suffix == ".py" and not file.name.endswith("_spec.py") and file.is_relative_to(harness) and not reads.has_read(file)]
        found = [file for file in candidates if file != declaring and _declares_annotation(file)]
        return [*([declaring] if declaring in candidates else []), *found]


def _declares_annotation(file: Path) -> bool:
    """Whether the text of file imports from the module declaring Annotation and assigns to a module-level name a class
    it declares; a file that cannot be read as text declares none here, and its read reports it."""
    try:
        text = file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return False
    if _IMPORTS_ANNOTATION.search(text) is None:
        return False
    return any(re.search(rf"^class {re.escape(name)}\b", text, re.MULTILINE) for name in _NAME_ASSIGNED.findall(text))
