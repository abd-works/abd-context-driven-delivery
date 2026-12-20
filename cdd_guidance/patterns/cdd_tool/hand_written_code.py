"""The hand-written code a CDD tool builds on the code the installer generates, scaffolded by node tools rather than
written by an agent from memory: a client or an adapter that sub-types or wraps a generated one, and a view that draws a
generated view. Each is written from the pattern's template (``templates/typescript/<nodeType>.<ext>``), whose text
carries the rules the agent filling it in follows, into the domain module's ``app/`` folder, beside the Python domain
class the generated class comes from, as the CDD tool pattern's schema places it (``{module}/{file}``).

Each generated class is the resource its tool changes, so the tool is published on it, named as the pattern's schema
names the node type and its ``owns:`` end: ``cdd-generated-client.new_cdd_hand_written_client``. A generated class is
named by its path identity, the install import it is written in and its name (``harness/chat/comments/
CommentsClientGenerated``), and is found in the project's install, so one the install does not hold is refused before
any file is written."""

from __future__ import annotations

from pathlib import Path

from harness.agent_tools.agent_tools import agent_tool, agent_toolset, tool_subject
from harness.annotations.annotation import hosted_only
from harness.annotations.name import Name
from harness.graph.patterned_files import PatternedFiles
from harness.mcp.mcp_annotations import mcp

_TEMPLATES = PatternedFiles(Path(__file__).resolve().parent / "templates")
_LANGUAGE = "typescript"
# Where an install writes the generated TypeScript, under each IDE's install folder.
_ADAPTERS = Path("language-adapters") / "typescript"
_INSTALL_FOLDERS = (".claude", ".cursor", ".github")
# The folder of a domain module that holds its hand-written TypeScript, as space/session/app holds the session's.
_HAND_WRITTEN_FOLDER = "app"
_WAYS = ("extends", "wraps")


class GeneratedClassNotInstalled(LookupError):
    """A generated class the project's install does not hold, refused before any file is written: install first, or
    name the class as its generated file declares it."""

    def __init__(self, node: str, looked_in: list[str]) -> None:
        super().__init__(f"the project's install holds no generated class {node!r}; looked in {', '.join(looked_in) or 'no install folder'}")
        self.node = node


class HandWrittenFileHeld(FileExistsError):
    """A hand-written file the project already holds at the place the new one would go, refused before it is written
    over, since it holds code somebody wrote."""

    def __init__(self, file: str) -> None:
        super().__init__(f"the project already holds {file}; rename the new class, or build on the one there")
        self.file = file


class UnknownWayOfBuildingOn(ValueError):
    """A way of building on a generated client that is neither extends nor wraps."""

    def __init__(self, how: str) -> None:
        super().__init__(f"a hand-written client extends or wraps its generated client, not {how!r}")
        self.how = how


@hosted_only
class GeneratedClass:
    """One class the installer generates from a Python domain class, named by its install import and its name, on one
    project: where its generated file is, and where hand-written code built on it goes."""

    # The generated file a class of this kind is declared in, after the object's name: comments.ts, comments-views.tsx.
    generated_suffix = ".ts"

    def __init__(self, project: Path, node: str) -> None:
        self.project = Path(project)
        self.node = node
        self.adapter_module, _, self.name = node.rpartition("/")
        self.generated_file = self._found()

    @classmethod
    @tool_subject
    def load(cls, node: str, *, project: Path) -> GeneratedClass:
        """The generated class at node, its install import and its name (harness/chat/comments/CommentsClientGenerated),
        in the install of project, the folder the tool call names."""
        return cls(Path(project), node)

    @property
    def domain_module(self) -> str:
        """The folder of the Python domain class it is generated from: the install import without its object."""
        return self.adapter_module.rpartition("/")[0]

    @property
    def install_import(self) -> str:
        """What a hand-written file imports it from, the generated file by its @cdd/ name."""
        return f"@cdd/{self.adapter_module}{self.generated_suffix.removesuffix('.ts').removesuffix('.tsx')}"

    def _found(self) -> Path:
        looked = [folder for folder in _INSTALL_FOLDERS if (self.project / folder / _ADAPTERS).is_dir()]
        for folder in looked:
            file = self.project / folder / _ADAPTERS / f"{self.adapter_module}{self.generated_suffix}"
            if file.is_file() and self._declares(file.read_text(encoding="utf-8")):
                return file
        raise GeneratedClassNotInstalled(self.node, looked)

    def _declares(self, text: str) -> bool:
        return f"export class {self.name} " in text or f"export function {self.name}(" in text

    def _scaffolded(self, node_type: str, name: str, extension: str, values: dict) -> dict:
        """Write node_type's template, filled with values, as the file named after name in the domain module's app
        folder, and answer where it is."""
        relative = f"{self.domain_module}/{_HAND_WRITTEN_FOLDER}/{Name(name).kebab}{extension}"
        place = self.project / relative
        if place.exists():
            raise HandWrittenFileHeld(relative)
        template = _TEMPLATES.template(_LANGUAGE, node_type)
        filled = {"name": name, "generated": self.name, "adapter": self.install_import, **values}
        _TEMPLATES.write(place, _TEMPLATES.filled(template, filled))
        return {"type": node_type, "node": f"{relative}/{name}", "file": relative, "builds_on": self.node, "imports": self.install_import}


@agent_toolset
class CddGeneratedClient(GeneratedClass):
    """A generated client, such as CommentsClientGenerated: it runs in the browser and posts each operation to its
    route."""

    @mcp
    @agent_tool
    def new_cdd_hand_written_client(self, name: str, how: str = "extends") -> dict:
        """Scaffold the hand-written client called name that builds on this generated client, how it says: extends, a
        sub-type, or wraps, a class that holds it and passes calls to it. It is written from the CDD tool pattern's
        template into the domain module's app folder, named after the class, with the pattern's rules in its text, and
        imports this client from the install; fill in only what the generator cannot produce. A name whose file is
        already there, or a way that is neither, is refused before anything is written."""
        if how not in _WAYS:
            raise UnknownWayOfBuildingOn(how)
        values = {"base": self.name} if how == "extends" else {"wrapper": name, "wrapped": self.name}
        return self._scaffolded("cddHandWrittenClient", name, ".ts", values)


@agent_toolset
class CddGeneratedAdapter(GeneratedClass):
    """A generated adapter, such as CommentsAdapter: it runs on an app's server and calls each MCP tool."""

    @mcp
    @agent_tool
    def new_cdd_hand_written_adapter(self, name: str) -> dict:
        """Scaffold the hand-written adapter called name that sub-types this generated adapter, written from the CDD tool
        pattern's template into the domain module's app folder, named after the class, with the pattern's rules in its
        text; fill in only the server logic the generator cannot produce. A name whose file is already there is refused
        before anything is written."""
        return self._scaffolded("cddHandWrittenAdapter", name, ".ts", {})


@agent_toolset
class CddGeneratedView(GeneratedClass):
    """A generated view, such as CommentsViewGenerated: it reads the object, then draws each data field and offers each
    operation."""

    generated_suffix = "-views.tsx"

    @mcp
    @agent_tool
    def new_cdd_hand_written_view(self, name: str) -> dict:
        """Scaffold the hand-written view called name that draws this generated view, written from the CDD tool pattern's
        template into the domain module's app folder as a .tsx file named after the view, with the pattern's rules in its
        text; fill in only the fields and operations it shows and the drawing the generator cannot produce. A name whose
        file is already there is refused before anything is written."""
        props = f"{self.name.removesuffix('ViewGenerated')}ViewProps"
        return self._scaffolded("cddHandWrittenView", name, ".tsx", {"props": props})
