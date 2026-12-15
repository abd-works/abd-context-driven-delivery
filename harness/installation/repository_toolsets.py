"""The toolsets one repository defines, found by reading its source, and the import path that loads them."""
from __future__ import annotations

import ast
import importlib
import logging
import os
import re
import sys
from pathlib import Path
from typing import Iterable

from harness.agent_tools.agent_tools import ToolsetReference
from harness.annotations.annotation import annotation_kinds, hosted_only
from harness.annotations.name import Name
from harness.installation.json_file import JsonFileUnreadable

# The decorator that makes a class a toolset whatever its members are annotated with.
_TOOLSET_DECORATOR = "agent_toolset"
# The last name of every decorator a source file could carry, ``@mcp`` and ``@Hook("...")`` alike.
_DECORATOR_NAME = re.compile(r"@\s*(?:\w+\s*\.\s*)*(\w+)")

logger = logging.getLogger(__name__)

# The CDD checkout this code was imported from, the code a hook server or a probe runs, whichever project its call came
# from: the one place that works the checkout out from where the framework sits.
RUNNING_CHECKOUT: Path = Path(__file__).resolve().parents[2]


class ToolsetUnloadable(Exception):
    """A toolset the repository's source defines whose module cannot be imported, or does not define it."""

    def __init__(self, reference: ToolsetReference, cause: Exception) -> None:
        super().__init__(f"{reference}: {type(cause).__name__}: {cause}")
        self.reference = reference
        self.cause = cause


class RepositoryToolsets:
    """*RepositoryToolsets* finds every toolset class in one repository by reading its source, without importing it,
    and puts the folders that load those classes on the import path. The installer, the hook server, and the MCP host
    each read the repository this way, so the three publish the same toolsets.

    A class is a toolset when it carries ``@agent_toolset`` or a member carries a publication annotation (``@skill``,
    ``@mcp``, ``@Hook``, ...). Folders of examples, fixtures, tests, and retired code are skipped, and so are specs.
    """

    _SKIP_DIRS = frozenset(
        {
            "__pycache__",
            ".pycache",
            "examples",
            "_examples",
            "example",
            "fixtures",
            "fixture",
            "tests",
            ".venv",
            "node_modules",
            ".git",
            "retired",
            "_retired",
            ".retired",
        }
    )
    # The folder that holds the guidance CDD ships: its practices, actions, agents, always-on rules and references.
    GUIDANCE_FOLDER = "cdd_guidance"
    # The folders of agent definitions an install publishes: the delivery roles, then the robots the prompt queue starts,
    # kept beside the queue that starts them. The robots' folder is not named agents, since a plugin's agents folder is
    # loaded as that plugin's own agents, and the prompt queue is a plugin.
    AGENT_FOLDERS = ("cdd_guidance/agents", "tools/prompt_queue/robots")
    # The packages under these folders import by their own names (``from validate.validate import ...``). This is the one
    # list of a checkout's import folders: the installer, the hook server, the cdd server's environment (CddHome), and
    # the catalog generator all read it through ``pythonpath``; ``pyproject.toml`` repeats it, since it cannot read code.
    IMPORT_FOLDERS = (
        "tools",
        "cdd_guidance/practices",
        "cdd_guidance/actions",
        "cdd_guidance/patterns",
        "cdd_guidance/builders",
    )
    # Folders of guidance whose Python is not a module of the guidance: the artifact templates a practice writes into a
    # project, such as a story test's runner, which import by names of their own there.
    _NOT_GUIDANCE_MODULES = frozenset({"templates"})
    _SKIP_FILE_NAMES = frozenset({"conftest.py"})
    _SKIP_FILE_SUFFIXES = ("_spec.py", "_test.py")

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root).resolve()
        self.unloadable: list[ToolsetUnloadable] = []

    @property
    def agents_folders(self) -> list[Path]:
        """The folders of agent definitions the repository ships, which an install copies into the IDE's agents folder."""
        return [self.root / folder for folder in self.AGENT_FOLDERS]

    @property
    def standing_rules_folder(self) -> Path:
        """The always-on rules the repository ships, which an install writes into every IDE's rules folder."""
        return self.root / self.GUIDANCE_FOLDER / "rules"

    @property
    def references_folder(self) -> Path:
        """The reference documents the repository ships, which an installed file links to through its own copy."""
        return self.root / self.GUIDANCE_FOLDER / "references"

    def import_path_entries(self) -> list[str]:
        """The repository root, then tools and the guidance packages under ``cdd_guidance``. Never ``harness/``, which
        would shadow the MCP SDK's ``mcp``; the collection walk still reads ``harness/``."""
        entries = [str(self.root)]
        for name in self.IMPORT_FOLDERS:
            folder = self.root / name
            if folder.is_dir():
                entries.append(str(folder))
        return entries

    def pythonpath(self) -> str:
        return os.pathsep.join(self.import_path_entries())

    def pycache_prefix(self) -> str:
        """One bytecode folder for this checkout, which keeps ``__pycache__`` out of the source tree."""
        return str(self.root / ".pycache")

    def use_for_this_process(self) -> None:
        """Import this checkout's modules in the running process, with their bytecode kept in its one folder. A process
        started by path rather than through ``pythonpath()``, such as the IDE's hook command, calls it first."""
        os.environ["PYTHONPYCACHEPREFIX"] = self.pycache_prefix()
        sys.pycache_prefix = self.pycache_prefix()
        self.ensure_import_path()

    def ensure_import_path(self) -> None:
        entries = self.import_path_entries()
        if entries[0] not in sys.path:
            sys.path.insert(0, entries[0])
        for entry in entries[1:]:
            if entry not in sys.path:
                sys.path.insert(0, entry)

    def classes(self) -> list[type]:
        """The class of every toolset the repository defines, each module imported, in folder order. A toolset that
        cannot be loaded is left out and kept in ``unloadable`` with its cause, so each reader decides whether it stops
        or serves the rest; one that cannot be loaded because a file a person keeps cannot be read ends the loading. A module that keeps something the framework declares a seam for, such as the sessions a
        tool call opens, registers it when it is imported, so a process that loads these classes has every
        registration the repository makes."""
        self.unloadable = []
        found: list[type] = []
        for reference in self.references():
            try:
                found.append(reference.toolset_class)
            # A toolset's module is the repository's own code; any failure importing it is that toolset's failure.
            except Exception as error:  # noqa: BLE001
                self.unloadable.append(ToolsetUnloadable(reference, error))
                if isinstance(error, JsonFileUnreadable):
                    # A file a person keeps names itself and how to repair it, and every import after this one fails
                    # behind it, half-imported, so loading stops here rather than report each of those as its own.
                    logger.error("could not load toolset %s: %s", reference, error)
                    break
                logger.exception("could not load toolset %s", reference)
        return found

    @property
    def guidance_modules(self) -> list[str]:
        """The import name of every module of the guidance the repository ships (``cdd_guidance``), in folder order,
        read from its folders without importing it: neither specs, examples nor fixtures, nor the artifact templates a
        practice writes into a project, nor a file whose name no import can name, such as a Claude mod's
        ``class_channel.feature.py``."""
        modules = []
        for py_file in self._collected_files(self.root / self.GUIDANCE_FOLDER):
            folders = set(py_file.relative_to(self.root).parts[:-1])
            if folders & self._NOT_GUIDANCE_MODULES or "." in py_file.stem or py_file.stem == "__main__":
                continue
            modules.append(self._module_name(py_file))
        return modules

    def import_guidance_modules(self) -> list[str]:
        """Import every module of the guidance (``guidance_modules``), as the cdd server does when it starts, so it runs
        one version of each practice's code until its next restart: a module first imported later, after a commit
        changed a class it calls, runs against the class loaded before the commit, as a render met a DesignCanvas
        without the ``launch_in_play`` its new caller called. Answers each module that could not be imported, with why,
        for the server to log; a module a tool needs fails again, by name, when the tool is called."""
        self.ensure_import_path()
        failed = []
        for module in self.guidance_modules:
            try:
                importlib.import_module(module)
            except (ImportError, SyntaxError) as error:
                failed.append(f"{module}: {type(error).__name__}: {error}")
        return failed

    def references(self) -> list[ToolsetReference]:
        """The reference to every toolset class in the repository, each once, in folder order, read from the source
        without importing it. A caller that needs the classes takes ``classes``; one that starts another process, such
        as an MCP host, writes each reference as its ``module:Class`` text."""
        self.ensure_import_path()
        found: dict[str, ToolsetReference] = {}
        for py_file in self._collected_files():
            for reference in self._toolset_refs_in_file(py_file):
                found.setdefault(str(reference), reference)
        return list(found.values())

    def _installing_source(self, py_file: Path) -> ast.Module | None:
        """py_file parsed, when it names a decorator that can make a class installable; none for a file that names none
        or cannot be read or parsed."""
        text = self._text_of(py_file)
        if not self._may_install(text):
            return None
        try:
            return ast.parse(text)
        except SyntaxError:
            return None

    def _text_of(self, py_file: Path) -> str:
        """py_file's text, a byte that is not UTF-8, such as one in a comment saved in another code page, read as a
        replacement character so the file's toolsets are still found; empty for a file gone since the scan listed it."""
        try:
            return py_file.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""

    def _toolset_refs_in_file(self, py_file: Path) -> list[ToolsetReference]:
        tree = self._installing_source(py_file)
        module = self._module_name(py_file) if tree is not None else ""
        if not module:
            return []
        return [
            ToolsetReference(module, node.name)
            for node in tree.body
            if isinstance(node, ast.ClassDef)
            and not self._is_hosted_only(node)
            and self._class_is_installable(node)
        ]

    def _may_install(self, text: str) -> bool:
        """Whether text names a decorator that can make a class installable. Most source files name none, and reading
        their text this way is far quicker than parsing it; a file that does name one is parsed to find its classes."""
        installing = annotation_kinds.installing_names
        return any(name == _TOOLSET_DECORATOR or Name(name).snake in installing for name in set(_DECORATOR_NAME.findall(text)))

    def _collected_files(self, folder: Path | None = None) -> Iterable[Path]:
        """Every Python file under folder, the repository's root when none is named, in folder order, but those
        ``_skipped``."""
        skip = {name.lower() for name in self._SKIP_DIRS}
        for dirpath, dirnames, filenames in os.walk(folder or self.root):
            dirnames[:] = [name for name in sorted(dirnames) if not name.startswith(".") and name.lower() not in skip]
            for name in sorted(filenames):
                path = Path(dirpath) / name
                if name.endswith(".py") and not self._skipped(path):
                    yield path

    def _skipped(self, py_file: Path) -> bool:
        try:
            folders = py_file.resolve().relative_to(self.root).parts[:-1]
        except ValueError:
            folders = py_file.parts[:-1]
        if any(part.startswith(".") or part.lower() in self._SKIP_DIRS for part in folders):
            return True
        name = py_file.name
        if name in self._SKIP_FILE_NAMES or (name.startswith("test_") and name.endswith(".py")):
            return True
        return name.endswith(self._SKIP_FILE_SUFFIXES)

    def _annotation_id(self, node: ast.expr) -> str | None:
        target = node.func if isinstance(node, ast.Call) else node
        if isinstance(target, ast.Name):
            return target.id
        if isinstance(target, ast.Attribute):
            return target.attr
        return None

    def _is_hosted_only(self, class_def: ast.ClassDef) -> bool:
        """Whether the class is annotated ``@hosted_only`` or ``@HostedOnly``: its tools run only through what holds it.
        A decorator is matched by its snake-case name, as the kinds that make a member installable are."""
        return any(Name(self._annotation_id(dec) or "").snake == hosted_only.written_as() for dec in class_def.decorator_list)

    def _class_is_installable(self, class_def: ast.ClassDef) -> bool:
        if any(self._annotation_id(dec) == _TOOLSET_DECORATOR for dec in class_def.decorator_list):
            return True
        # A decorator is matched by its snake-case name, so a kind's class name (``Mcp``) and its alias (``mcp``) both count.
        installing = annotation_kinds.installing_names
        return any(
            Name(self._annotation_id(dec) or "").snake in installing
            for item in class_def.body
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef))
            for dec in item.decorator_list
        )

    def _module_name(self, py_file: Path) -> str | None:
        try:
            rel = py_file.resolve().relative_to(self.root)
        except ValueError:
            return None
        if rel.stem == "__init__":
            parts = list(rel.parts[:-2]) + [rel.parent.name]
        else:
            parts = list(rel.parts[:-1]) + [rel.stem]
        return ".".join(parts)
