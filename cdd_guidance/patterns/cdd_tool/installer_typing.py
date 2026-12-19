"""The installer of the CDD tool pattern, typed on the classes Clean Engineering read: ``Installer``, the classes that
generate the TypeScript (``LanguageAdapters``, ``TypeScriptToolset``, ``TypeScriptViews``, ``GeneratedPlaces``), and
every subclass of ``InstallPlace``, ``Installation`` or ``RegisteredChannel``, each a ``cddInstaller`` refining its class.

Each installation names the annotation class it publishes with in its class statements, as ``McpInstallation`` writes
``destination = Mcp``, and Clean Engineering keeps that as a ``dependsOn`` edge reached through the class statements.
An annotation is joined to its class by ``hasType``, so the installer that publishes a tool is found by links alone: the
operation's annotation, its class, and the installation whose class statements name that class."""

from __future__ import annotations

from typing import TYPE_CHECKING, Iterable

from harness.graph.graph import Node

if TYPE_CHECKING:
    from cdd_guidance.patterns.cdd_tool.graph_overlay import ToolTyping

_INSTALLATION = "clean_engineering:OoadClass:harness/installation/"
# The installer's classes by their identity, their file and their name, as the schema's "recognised by" names them.
_NAMED = frozenset(f"{_INSTALLATION}{each}" for each in (
    "installer.py:Installer",
    "language_adapter.py:LanguageAdapters",
    "language_adapter.py:TypeScriptToolset",
    "language_adapter.py:TypeScriptViews",
    "language_adapter.py:GeneratedPlaces",
))
# The bases whose every subclass publishes or installs for the installer; a base itself is typed when it is a subclass of
# another, as Installation is of InstallPlace.
_BASES = frozenset(f"{_INSTALLATION}destination.py:{each}" for each in ("InstallPlace", "Installation", "RegisteredChannel"))
# What Clean Engineering keeps on a dependsOn edge for a class named in another's class statements.
_CLASS_STATEMENTS = "class statements"


class InstallerTyping:
    """The installers of one read, and which of them publishes with each annotation class."""

    def __init__(self, typing: ToolTyping) -> None:
        self._typing = typing
        self._publisher_of: dict[int, Node] = {}
        self._annotations_of: dict[int, list[Node]] | None = None

    def read(self, classes: Iterable[Node]) -> None:
        """Type each of classes that is an installer, with the annotations it reads."""
        for node in classes:
            if self.is_installer(node):
                self._installer(node)

    def is_installer(self, node: Node) -> bool:
        """Whether node is a Python class the schema recognises as the installer's."""
        if node.file_language != "python":
            return False
        return node.node_id in _NAMED or any(self._derives(base, set()) for base in self._typing.edges_to("baseClass", node))

    def publisher(self, annotation: Node) -> Node | None:
        """The installer that publishes with annotation, the Clean Engineering annotation an operation is annotatedWith;
        none when no installer read names its class."""
        for cls in self._typing.edges_to("hasType", annotation):
            if id(cls) in self._publisher_of:
                return self._publisher_of[id(cls)]
        return None

    def _derives(self, cls: Node, seen: set[int]) -> bool:
        if cls.node_id in _BASES:
            return True
        seen.add(id(cls))
        return any(self._derives(base, seen) for base in self._typing.edges_to("baseClass", cls) if id(base) not in seen)

    def _installer(self, read: Node) -> None:
        installer = self._typing.typed("CddInstaller", read, {})
        for edge in self._typing.graph.edges.from_parent("dependsOn", read):
            annotations = self._annotations_of_class(edge.child)
            for annotation in annotations:
                self._typing.link("reads", installer, self._typing.cdd_annotation(annotation))
            if annotations and _CLASS_STATEMENTS in ((edge.facts or {}).get("through") or []):
                self._publisher_of[id(edge.child)] = installer

    def _annotations_of_class(self, cls: Node) -> list[Node]:
        """The CDD annotations Clean Engineering joined to cls by hasType, gathered once for the read."""
        if self._annotations_of is None:
            self._annotations_of = {}
            for annotation in self._typing.nodes.nodes("Annotation"):
                if not self._typing.is_cdd_annotation(annotation):
                    continue
                for each in self._typing.edges_to("hasType", annotation):
                    self._annotations_of.setdefault(id(each), []).append(annotation)
        return self._annotations_of.get(id(cls), [])
