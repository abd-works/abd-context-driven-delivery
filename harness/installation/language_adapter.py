"""Language adapters: typed code for a CDD domain object, deployed beside its skills and MCP operations.

Annotated toolsets are deployed to `<install path>/language-adapters/<language>/`, in the folders their source sits in, so
an application outside Python reaches the same tools the agent calls; a practice's are written into its own web package
instead, `cdd_guidance/practices/<practice>/web/generated/`, beside the presentations each app draws its nodes with. Every MCP call is made on the server, so each
object gets a shared base that holds its state, a server adapter that calls its tools, a browser adapter that posts to
its routes, and the routes that join the two. One connection carries every call."""

from __future__ import annotations

import functools
import inspect
import json
import os
import posixpath
import re
import sys
import types
from collections.abc import Iterable, Mapping
from enum import Enum
from pathlib import Path, PurePosixPath
from typing import Annotated, Any, Literal, NotRequired, Self, Union, get_args, get_origin, get_type_hints

from harness.agent_tools.agent_tools import AgentTool, AgentToolSet, ClassMember, OnSubject, ToolsetMembers
from harness.agent_tools.parameter_schema import TypeHint
from harness.annotations.annotation import annotation_kinds
from harness.annotations.name import Name
from harness.annotations.placed import Placed
from harness.installation.destination import InstallPlace
from harness.installation.data_class import DataClass, SourceFile
from harness.installation.home_path import HomePath
from harness.installation.install_record import InstallRecord
from harness.installation.install_target import InstallTarget
from harness.installation.repository_toolsets import RepositoryToolsets
from harness.installation.web_packages import GENERATED_FOLDER, WEB_PACKAGE

_FOLDER = "language-adapters"
# A tool's TypeScript result that is an object's data, or a list of them, which a browser call checks it was answered.
_DATA_RESULT = re.compile(r"\w+Data(\[\])?(?: \| null)*")
_TYPESCRIPT = "typescript"
_CONNECTION_FILE = "cdd-connection.ts"
_SHARED_FILE = "cdd-shared.ts"
# The base of every page's api, which sends each call to the page's own server and again through a cdd server restart.
_BROWSER_API_FILE = "cdd-browser-api.ts"
# The api every page holds on that base: each call answers its result or throws its failure, a read is sent again through a
# restart, and a newer build of the page's server is told once; the app, build and own reads given through its options.
_PAGE_API_FILE = "cdd-page-api.ts"
_VIEWS_FILE = "cdd-views.tsx"
_NODE_KINDS_FILE = "cdd-node-kinds.tsx"
_FILES_FILE = "cdd-files.tsx"
# The base every view that edits a node of the knowledge graph sends its edits through, written beside the graph's client
# in the install, where the base node lives: the sending drawn at once with its Saving and Saved, and the views of it.
_NODE_EDITS_FOLDER = "harness/graph"
_DRAWN_EDITS_FILE = f"{_NODE_EDITS_FOLDER}/drawn-edits.ts"
_NODE_EDITS_VIEWS_FILE = f"{_NODE_EDITS_FOLDER}/node-edits-views.tsx"
# The base node view every node's generated view is built on, through its practice's generated base view: it reads the
# node, sends each edit, says Saving and Saved, reads the node back and catches what the person entered.
_NODE_VIEW_FILE = f"{_NODE_EDITS_FOLDER}/node-view.tsx"
# The trees of nodes every app reads (NodeTree over ExplorerTrees), with what the tree holds: their reading and when to
# read (TreeReading), the edits missed while no pane shows it (MissedEdits), the panes that show it (TreePanes) and the
# nodes each pane shows open, kept by the session for its page (OpenNodesShown); and
# the one following of the graph's changes per page that tells each tree and view the paths an edit changed, so each
# reads again only those.
_EXPLORER_TREES_FILE = f"{_NODE_EDITS_FOLDER}/explorer-trees.ts"
_NODE_TREE_FILE = f"{_NODE_EDITS_FOLDER}/node-tree.ts"
_TREE_READING_FILE = f"{_NODE_EDITS_FOLDER}/tree-reading.ts"
_MISSED_EDITS_FILE = f"{_NODE_EDITS_FOLDER}/missed-edits.ts"
_TREE_PANES_FILE = f"{_NODE_EDITS_FOLDER}/tree-panes.ts"
_OPEN_NODES_FILE = f"{_NODE_EDITS_FOLDER}/open-nodes.ts"
# Reordering a node among its siblings by dragging it, the same for every tree of nodes (siblingDragHandlers, dropLastZone,
# dropCommitted, insertedBefore); how a page shows the drag is handed in.
_SIBLING_DRAG_FILE = f"{_NODE_EDITS_FOLDER}/sibling-drag.ts"
# The + on a node of a tree: a plus sign that opens, in a line beside it, what can be added under the node (NodeAddView).
_NODE_ADD_VIEW_FILE = f"{_NODE_EDITS_FOLDER}/node-add-view.tsx"
# The kind of each node type with its practice's generated base view and marks, registered once by each app from every
# practice's presentation for it, so every tree and editor draws and edits a node through its practice (NodeGraphViews).
_NODE_GRAPH_VIEWS_FILE = f"{_NODE_EDITS_FOLDER}/node-graph-views.tsx"
# What a tree entry, a node's name and the Node Editor edit a node with, each edit drawn at once and sent through graph.batch
# to its node's own tool, with the failure sink the page gives (NodeEditing, added, renamed, removed, moved).
_NODE_EDITS_FILE = f"{_NODE_EDITS_FOLDER}/node-edits.ts"
# The edits on one entry of a tree, its ✎, ✕, + and drag and drop, through the node's generated edits (NodeGraphView,
# nodeDragging, RefusalView, NameInput), and the look of the one ask before a removal (NodeRemoveView).
_NODE_GRAPH_VIEW_FILE = f"{_NODE_EDITS_FOLDER}/node-graph-view.tsx"
_NODE_REMOVE_VIEW_FILE = f"{_NODE_EDITS_FOLDER}/node-remove-view.tsx"
# A node's name as every pane that draws nodes shows it, renamed in place by a double-click (NodeNameView).
_NODE_NAME_VIEW_FILE = f"{_NODE_EDITS_FOLDER}/node-name-view.tsx"
# Reading the root a page shows whole, such as the Story UI's story map: when it is read, in turn, joined to the page's
# following of the graph, and an edit made elsewhere drawn by the root itself, reading only the part that holds it (useRootReading).
_ROOT_READING_FILE = f"{_NODE_EDITS_FOLDER}/root-reading.ts"
# The edits a page makes on that root, each refused one kept with its failure for its Retry (useRootEdits).
_ROOT_EDITS_FILE = f"{_NODE_EDITS_FOLDER}/root-edits.ts"
# That root as its views hold it, every edit made on it drawn at once and sent through graph.batch, which a practice
# sub-types once with its own kinds (RootShownWhole), and the sending it lends the node views drawn on it (EnteredEdits).
_ROOT_SHOWN_WHOLE_FILE = f"{_NODE_EDITS_FOLDER}/root-shown-whole.ts"
# The nodes of that root as the generated kinds say each is held, each edit drawn on its data at once (RootNodes).
_ROOT_NODES_FILE = f"{_NODE_EDITS_FOLDER}/root-nodes.ts"
_SESSION_GRAPH_READS_FILE = f"{_NODE_EDITS_FOLDER}/session-graph-reads.ts"
_GRAPH_CHANGES_FOLLOWED_FILE = f"{_NODE_EDITS_FOLDER}/graph-changes-followed.ts"
# The nodes a person chose on a page, read, kept, read again and followed where an edit put them, the same for every
# app that shows them (ChosenNodes); the page says only where they show.
_CHOSEN_NODES_FILE = f"{_NODE_EDITS_FOLDER}/chosen-nodes.ts"
# Which rules a node shows, as the guidance panel chose them, and how a rule is titled and shown as failing (ChosenRules).
_NODE_RULES_FILE = f"{_NODE_EDITS_FOLDER}/node-rules.ts"
# What a pane shows of its whole reads of the trees and what it wants them read with (TreeReadsShown, treesWantedWith).
_TREE_READ_SHOWN_FILE = f"{_NODE_EDITS_FOLDER}/tree-read-shown.ts"
# The open session's guidance selection as every page follows it, with the graph filter and rule counts it narrows every
# view of the graph to (SelectionFollowed), written beside the session's generated client.
_SELECTION_FOLLOWED_FILE = "space/session/selection-followed.ts"
_SESSION_CLASS = "Session"
_NODE_VIEW = "NodeView"
# What a page's + calls the sibling a child goes before, as ChildKind.edit takes it, sent as the argument its tool's
# mark names (*Placed*).
_PLACE = "before"
# What a generated node view calls what its base view hands it to send an edit with (NodeEdited), and the prop that sets
# the sending's options.
_EDITED = "edited"
_EDIT_OPTIONS = "editOptions"
# What a page a chat opened does with a failure: shows it and tells that chat, once each, through the chat's client.
_PAGE_FAILURES_FILE = "cdd-page-failures.ts"
# The route of every operation whose call can be made again with the same outcome, which a page sends once more when it
# got no answer, read from the marks on the Python operations so no page keeps a list of its own.
_REPEATABLE_ROUTES_FILE = "cdd-repeatable-routes.ts"
_FIX_SENDING_CLASS = "FixSending"
# How every page follows the windows hub, and the toggle every pane shows for it, written beside the hub's generated client.
_WINDOW_SYNC_FILE = "harness/windows/window-sync.ts"
_WINDOW_SYNC_BAR_FILE = "harness/windows/window-sync-bar.tsx"
_WINDOW_SYNC_BAR_STYLE_FILE = "harness/windows/window-sync-bar.css"
# What a style sheet the install writes says first, since a style sheet takes no // comment.
_STYLE_NOTE = "/* Generated by cdd from {source}. Change the template and install again. */"
_WINDOWS_CLASS = "Windows"
_FAILURE_FIX_CLASS = "FailureFix"
_VIEWS_SUFFIX = "-views"
_TEMPLATES = Path(__file__).resolve().parent / "templates" / _TYPESCRIPT


class BaseComponent:
    """A class or function a template of templates/typescript declares, which the install writes beside the generated
    files and they import by name: its template file, and the name the template declares."""

    TEMPLATES = "harness/installation/templates/typescript"

    def __init__(self, template: str, name: str) -> None:
        self.template = template
        self.name = name

    @property
    def path(self) -> str:
        """The template file that declares it, from the working copy's root."""
        return f"{self.TEMPLATES}/{self.template}"

    @property
    def installed_as(self) -> str:
        """The name a generated or hand-written file imports it by, such as @cdd/cdd-connection."""
        return f"@cdd/{PurePosixPath(self.template).with_suffix('').as_posix()}"


# The base components every generated file is written on: the one list the generator writes its imports from and the
# cdd_tool overlay types the generated nodes' base components from. Every adapter reaches the cdd server through the
# connection; every view draws with the shared views' fields and form, and a view of a class with a data field typed
# SourceFile with the shared source field as well.
ADAPTER_CONNECTION = BaseComponent(_CONNECTION_FILE, "CddConnection")
VIEW_PARTS = tuple(BaseComponent(_VIEWS_FILE, name) for name in ("EditableField", "OperationForm", "ReadOnlyField"))
SOURCE_FIELD = BaseComponent(_FILES_FILE, "SourceField")
_NOTE = "// Generated by cdd from {source}. Change the Python and install again."
# The install has no tsconfig of its own, so each view says which JSX it uses rather than inherit the bundler's default.
_JSX_PRAGMA = "/** @jsxRuntime automatic @jsxImportSource react */"
# The install sits outside any application's package, so without this Node reads its files as CommonJS.
_MANIFEST_FILE = "package.json"
_MANIFEST = '{\n  "private": true,\n  "type": "module"\n}\n'
_OPEN_DATA = "Record<string, unknown>"
_SCHEMA_TYPES = {"string": "string", "integer": "number", "number": "number", "boolean": "boolean", "null": "null"}
_SCALAR_TYPES = {str: "string", int: "number", float: "number", bool: "boolean", type(None): "null"}
# The empty value of each scalar, as a blank of a class's data writes it.
_BLANK_SCALARS = {str: "''", int: "0", float: "0", bool: "false", type(None): "null"}
# The words a generated name may not take: JavaScript's, and those a module, always in strict mode, reserves besides,
# such as package, a Clean Engineering node.
_RESERVED_WORDS = frozenset({"default", "function", "class", "delete", "new", "in", "void", "with", "implements", "interface", "let", "package", "private", "protected", "public", "static", "yield"})
# The state a browser call answers, before the object takes it on.
_ANSWERED_STATE = "answeredState"
# What a held call's client operation takes to let go of the call (an AbortSignal), named apart from every argument.
_SIGNAL = "signal"
_SCHEMA_INPUTS = {"string": "text", "integer": "number", "number": "number", "boolean": "check"}
_HINT_INPUTS = {str: "text", int: "number", float: "number", bool: "check"}
# Carried on a reference field's type, which TypeScript writes as the referenced object's identity fields alone.
_REFERENCE = "reference"
# The operation that answers an object as Python holds it now, such as a ticket's or a practice node's: a view reads an
# object it was handed by name alone through it, and reads the object again after an operation that answers another.
_READ_OPERATION = "show"
# What each operation of a named object is built as for graph.batch (``AdapterMethod.edit_lines``), typed in the shared code.
_BATCH_EDIT = "BatchEdit"
# The operations a page offers beside a node's view, such as the Knowledge Graph's tree: its view draws none of them.
_OFFERED_BESIDE = ("rename", "remove", "moveBefore", "moveUnder")
# Where a node kind's place, the node the graph answered, and its client's arguments hold each field of its identity.
_PLACE_HELD = {"file": ("place.file", "node.file_named_by_tools", "file"), "read_path": ("place.read_path", "node.path", "readPath")}
# The folder every practice's toolsets are written under, whose next folder names the practice.
_PRACTICES = "practices"
# What a practice's generated file names the install's folder by, which each application's bundler and compiler resolve,
# so the file reads the same whichever IDE folder the install wrote and wherever the application sits.
_INSTALL_ALIAS = "@cdd"
_TYPESCRIPT_SUFFIX = re.compile(r"\.tsx?$")
# A relative module a file imports, by from or import(), its quotes kept apart from the path.
_RELATIVE_IMPORT = re.compile(r"((?:from|import\()\s*')(\.{1,2}/[^']+)(')")


class GeneratedPlaces:
    """Where each generated file is written, and how one names another it imports. A file is named by where it sits in
    the install, such as ``space/kanban/ticket.ts`` or ``practices/stories/model/story.ts``. Domain-oriented packaging:
    a domain class's generated files go in the generated folder of the web package beside its Python package, such as
    ``space/kanban/web/generated/ticket.ts``, and a practice's in its own web package, mirroring the folders below the
    practice: ``cdd_guidance/practices/stories/web/generated/model/story.ts``. The install's folder keeps only what every
    package shares (the connection, the shared code and views, the base node views), and every domain class's files when
    there is no checkout to write web packages into, as for an install of another project; a practice not given a
    generated folder there has no file written.

    A file imports another by relative path, but for a file of a web package importing one the install keeps, which it
    names through ``@cdd/``, since the two trees sit apart."""

    def __init__(self, install: Path, generated: Mapping[str, Path], checkout: Path | None = None, domain_files: Iterable[str] = ()) -> None:
        self._install = install
        self._generated = dict(generated)
        self._checkout = checkout
        # The install names of every domain class's own files, which go to its package's web package in checkout.
        self._domain = {PurePosixPath(name).as_posix() for name in domain_files} if checkout is not None else set()

    @property
    def generated_folders(self) -> list[Path]:
        """Each web package's generated folder written: every practice's and every domain package's."""
        domain = {self._domain_folder(name) for name in self._domain}
        return [*self._generated.values(), *sorted(domain)]

    @staticmethod
    def practice_of(name: PurePosixPath | str) -> str:
        """The practice whose file name names, none for a file of the install."""
        parts = PurePosixPath(name).parts
        return parts[1] if len(parts) > 2 and parts[0] == _PRACTICES else ""

    def is_in_web_package(self, name: PurePosixPath | str) -> bool:
        """Whether the file name names is written into a web package rather than the install."""
        return bool(self.practice_of(name)) or PurePosixPath(name).as_posix() in self._domain

    def _domain_folder(self, name: str) -> Path:
        assert self._checkout is not None
        return self._checkout / PurePosixPath(name).parent / WEB_PACKAGE / GENERATED_FOLDER

    def place(self, name: PurePosixPath | str) -> Path | None:
        """Where the file name names is written; none for a practice given no generated folder."""
        posix = PurePosixPath(name).as_posix()
        if posix in self._domain:
            return self._domain_folder(posix) / PurePosixPath(posix).name
        practice = self.practice_of(name)
        if not practice:
            return self._install / Path(name)
        folder = self._generated.get(practice)
        return folder / Path(*PurePosixPath(name).parts[2:]) if folder is not None else None

    def imported(self, by: PurePosixPath | str, name: PurePosixPath | str) -> str:
        """How the file named by imports the file named name, with no suffix: through the install's alias from a web
        package's file to the install's, else by relative path."""
        by_practice, practice = self.practice_of(by), self.practice_of(name)
        stem = _TYPESCRIPT_SUFFIX.sub("", PurePosixPath(name).as_posix())
        if self.is_in_web_package(by) and not self.is_in_web_package(name):
            return f"{_INSTALL_ALIAS}/{stem}"
        if by_practice and by_practice == practice:
            return self._relative(stem, PurePosixPath(by).parent.as_posix())
        written, importing = self.place(name), self.place(by)
        if importing is None:
            # The importing file is written nowhere, as a practice's is in an install of another project, so its import
            # is named between the install's names and never read.
            return self._relative(stem, PurePosixPath(by).parent.as_posix())
        if written is None:
            raise ValueError(f"{by} imports {name}, which this install writes nowhere")
        return self._relative(_TYPESCRIPT_SUFFIX.sub("", written.as_posix()), importing.parent.as_posix())

    def imports_rewritten(self, name: str, text: str) -> str:
        """text, a shared file the install keeps, named name, with each relative import of a domain class's file pointed
        at where that file is written now."""
        folder = PurePosixPath(name).parent

        def pointed(found: re.Match[str]) -> str:
            target = PurePosixPath(posixpath.normpath((folder / found.group(2)).as_posix()))
            known = next((f"{target}{suffix}" for suffix in (".ts", ".tsx") if f"{target}{suffix}" in self._domain), None)
            return f"{found.group(1)}{self.imported(name, known)}{found.group(3)}" if known else found.group(0)

        return _RELATIVE_IMPORT.sub(pointed, text) if self._domain else text

    @staticmethod
    def _relative(stem: str, folder: str) -> str:
        path = os.path.relpath(stem, folder).replace("\\", "/")
        return path if path.startswith(".") else f"./{path}"


class MissingIdentityError(ValueError):
    """A toolset's tools load one object by name, but its annotation does not say which field of its data holds that name."""

    def __init__(self, toolset_name: str) -> None:
        super().__init__(f"{toolset_name} loads one object by name; annotate its class @identity(<field>), one field for each argument of its loader")


class ToolsetNameSharedError(ValueError):
    """Two annotated toolsets of one class name in different modules: the writer finds a toolset by its class name, so one client would replace the other unwritten."""

    def __init__(self, first: type, second: type) -> None:
        self.first, self.second = first, second
        super().__init__(f"two toolsets are both named {first.__name__}: {first.__module__}.{first.__qualname__} and {second.__module__}.{second.__qualname__}; rename one, since a client is written and imported by its class name")


class PublishedSchema:
    """One argument's published JSON Schema, as TypeScript reads it."""

    def __init__(self, schema: Mapping[str, Any]) -> None:
        self._schema = schema

    @property
    def typescript_type(self) -> str:
        if "anyOf" in self._schema:
            return " | ".join(PublishedSchema(option).typescript_type for option in self._schema["anyOf"])
        kind = self._schema.get("type")
        if kind == "array":
            return f"{PublishedSchema(self._schema.get('items', {})).typescript_type}[]"
        if kind == "object" and self._schema.get("properties"):
            required = set(self._schema.get("required", []))
            fields = (f"{name}{'' if name in required else '?'}: {PublishedSchema(field).typescript_type}" for name, field in self._schema["properties"].items())
            return f"{{ {'; '.join(fields)} }}"
        if kind == "object":
            return _OPEN_DATA
        return _SCHEMA_TYPES.get(kind, "unknown")

    @property
    def argument_check(self) -> dict[str, Any]:
        """Only what checking a sent value needs from the schema."""
        kept: dict[str, Any] = {"type": self._schema["type"]} if "type" in self._schema else {}
        if "items" in self._schema:
            kept["items"] = PublishedSchema(self._schema["items"]).argument_check
        if "anyOf" in self._schema:
            kept["anyOf"] = [PublishedSchema(option).argument_check for option in self._schema["anyOf"]]
        return kept

    @property
    def input_kind(self) -> str:
        """The input the argument draws: text, a number, a checkbox, one string per line, or JSON."""
        if "anyOf" in self._schema:
            chosen = [option for option in self._schema["anyOf"] if option.get("type") != "null"]
            return PublishedSchema(chosen[0]).input_kind if len(chosen) == 1 else "json"
        if self._schema.get("type") == "array" and self._schema.get("items", {}).get("type") == "string":
            return "list"
        return _SCHEMA_INPUTS.get(self._schema.get("type"), "json")


class _SentArguments:
    """The named arguments one route reads from a request."""

    def __init__(self, properties: Mapping[str, Any], required: list[str]) -> None:
        self._properties = properties
        self._required = required

    @property
    def read_call(self) -> str:
        """Reads the named arguments from a request, typed and checked against their published schema."""
        shape = "; ".join(
            f"{name}{'' if name in self._required else '?'}: {PublishedSchema(schema).typescript_type}"
            for name, schema in self._properties.items()
        )
        checks = json.dumps({name: PublishedSchema(schema).argument_check for name, schema in self._properties.items()})
        return f"readArguments<{{ {shape} }}>(request, {checks}, {json.dumps(self._required)})"


class _PythonName:
    """A Python name as generated TypeScript spells it, and as a person reads it."""

    def __init__(self, name: str) -> None:
        self._name = name

    @property
    def label(self) -> str:
        """`is_enabled` is "Is enabled"."""
        words = self._name.replace("_", " ")
        return words[:1].upper() + words[1:]

    @property
    def parameter(self) -> str:
        """The TypeScript parameter, kept clear of reserved words."""
        camel = Name(self._name).camel
        return f"{camel}Value" if camel in _RESERVED_WORDS else camel

    @property
    def sent(self) -> str:
        """The argument as an object literal sends it under its Python name."""
        return self._name if self.parameter == self._name else f"{self._name}: {self.parameter}"

    @property
    def private_field(self) -> str:
        """The names an object is addressed by stay private, so a data field of the same name keeps its public getter."""
        return f"  readonly #{Name(self._name).camel}: string"

    @property
    def kept(self) -> str:
        return f"    this.#{Name(self._name).camel} = {Name(self._name).camel}"


class _TypeText:
    """A TypeScript type as written text, such as ``TicketData | null``."""

    def __init__(self, text: str) -> None:
        self._text = text

    @property
    def as_list(self) -> str:
        return f"({self._text})[]" if " | " in self._text else f"{self._text}[]"


class _FieldHint:
    """The type hint of one data field."""

    def __init__(self, hint: TypeHint) -> None:
        self.hint = hint

    @property
    def unwrapped(self) -> TypeHint:
        """The hint without its `NotRequired` or `Annotated` wrapper: TypeScript types the field by what it holds."""
        hint = self.hint
        while get_origin(hint) in (NotRequired, Annotated):
            hint = get_args(hint)[0]
        return hint

    @property
    def is_shape(self) -> bool:
        """A class that annotates properties as its data."""
        return isinstance(self.hint, type) and bool(DataClass.of(self.hint).fields)

    @property
    def is_reference(self) -> bool:
        """A field annotated `@data_field(reference=True)`, which sends its object by identity alone."""
        return _REFERENCE in self._annotations

    @property
    def is_source_file(self) -> bool:
        """A field annotated `Annotated[str, SourceFile]`, which holds a path the file manager reads."""
        return SourceFile in self._annotations

    @property
    def _annotations(self) -> tuple[object, ...]:
        hint = get_args(self.hint)[0] if get_origin(self.hint) is NotRequired else self.hint
        return get_args(hint)[1:] if get_origin(hint) is Annotated else ()


class _DataShape:
    """A class whose annotated properties are its data, typed in TypeScript as `{Class}Data`. The toolset file that
    writes it holds one for each class (``TypeScriptToolset.shape_of``), so its fields are read once; it writes its own
    type and the reference other data sends it by, typing each field as that file types a hint."""

    def __init__(self, shape: type, owner: TypeScriptToolset) -> None:
        self._shape = shape
        self._owner = owner

    @property
    def name(self) -> str:
        """A class's data is named after it, so `Ticket` sends `TicketData`."""
        return f"{self._shape.__name__}Data"

    @functools.cached_property
    def fields(self) -> dict[str, TypeHint]:
        """Each field's type by its name in the data, read once. A field only some kinds of a class have, such as a
        stage's WIP limit on a column, is optional, so one type holds every kind; a class a field sends its objects as
        (``sent_as``) sends its own fields alone, whatever kind each is. The peer toolsets' classes resolve the
        types a module imports only for type checking."""
        fields = {key: self.field_hint(field) for key, field in DataClass.of(self._shape).fields.items()}
        if self._shape in self._owner.sent_as_classes:
            return fields
        for sub in self._subclasses(self._shape):
            for key, field in DataClass.of(sub).fields.items():
                fields.setdefault(key, NotRequired[self.field_hint(field)])
        return fields

    def field_hint(self, field: property) -> TypeHint:
        """field's type: the class its annotation sends it as (``sent_as``), else its return hint."""
        data_class = DataClass.of(self._shape)
        sent_as = data_class.sent_as(field)
        if sent_as is not None:
            self._owner.sent_as_classes.add(sent_as)
            return sent_as
        getter = field.fget
        hint = get_type_hints(getter, globalns=getter.__globals__, localns=dict(self._owner.peer_classes), include_extras=True)["return"]
        return Annotated[hint, _REFERENCE] if data_class.sends_by_identity(field) else hint

    def lines(self) -> list[str]:
        """Its `export type` declaration, one line for each field."""
        return [f"export type {self.name} = {{", *(self._field_line(name, hint) for name, hint in self.fields.items()), "}", ""]

    def blank_lines(self) -> list[str]:
        """`blank{Class}Data()`, its data with every field empty, for a class annotated `@blank_data`: a page that
        draws one of its objects before the server answers spreads it and sets only what it knows. None for any other
        class."""
        if not DataClass.of(self._shape).is_drawn_blank:
            return []
        fields = [f"    {name}: {self._owner.blank_of(hint)}," for name, hint in self.fields.items() if get_origin(hint) is not NotRequired]
        return [f"export function blank{self.name}(): {self.name} {{", "  return {", *fields, "  }", "}", ""]

    @property
    def blank(self) -> str:
        """Its data with every field empty, on one line, as a blank writes a nested shape; an optional field is left
        out."""
        fields = [f"{name}: {self._owner.blank_of(hint)}" for name, hint in self.fields.items() if get_origin(hint) is not NotRequired]
        return f"{{ {', '.join(fields)} }}"

    @property
    def reference(self) -> str:
        """The identity fields alone, such as `{ name: string }` for a column: what a field that names one of its
        objects sends, as `DataClass.reference` sends it."""
        fields = DataClass.of(self._shape).fields
        named = [f"{name}: {self._owner.identity_type(self.field_hint(fields[name]))}" for name in DataClass.of(self._shape).identity]
        return f"{{ {'; '.join(named)} }}"

    def _field_line(self, name: str, hint: TypeHint) -> str:
        if get_origin(hint) is NotRequired:
            return f"  {name}?: {self._owner.hint_type(get_args(hint)[0])}"
        return f"  {name}: {self._owner.hint_type(hint)}"

    def _subclasses(self, cls: type) -> list[type]:
        return [found for sub in cls.__subclasses__() for found in (sub, *self._subclasses(sub))]


class AdapterMethod:
    """The method that calls one MCP tool, as the server adapter, the browser adapter, and the route between them each
    write it."""

    def __init__(self, tool: AgentTool, owner: TypeScriptToolset) -> None:
        self._owner = owner
        self.mcp_name = tool.mcp_name
        self.name = Name(tool.name).camel
        # A class operation is bound to its class; an operation of a toolset with no loader is bound to the toolset.
        # An operation that names no object of a class whose objects are named, such as a session's instructions,
        # acts on no one object, so it is written beside the class operations.
        self.identity = owner.identity_of(tool)
        is_class_operation = inspect.ismethod(tool.callable) and isinstance(tool.callable.__self__, type)
        self.is_static = is_class_operation or (not self.identity and bool(owner.identity_fields))
        schema = tool.input_schema
        self.properties = {name: value for name, value in schema["properties"].items() if name not in self.identity}
        self.required = [name for name in schema.get("required", []) if name in self.properties]
        self.result = owner.result_of(tool)
        self.path_tail = Name(tool.name).kebab
        self.label = _PythonName(tool.name).label
        self.annotated_edits = DataClass.of(type(owner.toolset)).edited_by(tool.callable)
        repeatable = annotation_kinds.repeatable_calls
        # Whether its call can be made again with the same outcome, such as a read, as its Python operation is marked.
        self.is_repeatable = repeatable is not None and repeatable.annotates(tool.callable)
        held = annotation_kinds.held_calls
        # Whether its call is held open until there is news, as its Python operation is marked: a page's client then
        # takes a signal that lets go of the call, sends it with the call, and keeps nothing answered after it.
        self.is_held = held is not None and held.annotates(tool.callable)
        # The argument its tool takes the place of the node it adds by, as the base marks it (*Placed*); none for a tool
        # that adds no node at a place.
        self.placing = Placed.by(tool.callable)

    @property
    def adds_a_node(self) -> bool:
        """Whether its tool adds a node, as every ``new_<type>`` does."""
        return self.mcp_name.rpartition(".")[2].startswith("new_")

    @property
    def asked(self) -> dict[str, Any]:
        """The arguments its form asks a person for: each but the sibling an add goes before, which only a page that
        knows where the child goes gives (``ChildKind.edit``), so a form never asks for a node's path."""
        return {name: value for name, value in self.properties.items() if name != self.placing}

    @property
    def returns_itself(self) -> bool:
        """An instance operation whose tool answers with the object's own data takes on that state."""
        return not self.is_static and self.result == self._owner.data_name

    @property
    def _parameters(self) -> str:
        return ", ".join(
            f"{_PythonName(name).parameter}{'' if name in self.required else '?'}: {PublishedSchema(value).typescript_type}"
            for name, value in self.properties.items()
        )

    @property
    def _arguments(self) -> list[str]:
        return [_PythonName(name).sent for name in self.properties]

    @property
    def _sent_with_identity(self) -> str:
        """The arguments its tool is called with, the object's identity first, as an object literal."""
        held = [f"{name}: this.#{Name(name).camel}" for name in self.identity]
        return f"{{ {', '.join([*held, *self._arguments])} }}" if held or self.properties else "{}"

    def edit_lines(self) -> list[str]:
        """The operation as the edit graph.batch is sent: its tool's published name and its arguments."""
        return ["", f"  {self.name}({self._parameters}): {_BATCH_EDIT} {{", f"    return {{ tool: '{self.mcp_name}', arguments: {self._sent_with_identity} }}", "  }"]

    def adapter_lines(self) -> list[str]:
        arguments = self._sent_with_identity
        if self.is_static:
            parameters = ", ".join(filter(None, ["cdd: CddConnection", self._parameters]))
            return self._method(f"static {self.name}({parameters})", f"cdd.call<{self.result}>('{self.mcp_name}', {arguments})")
        return self._method(f"{self.name}({self._parameters})", f"this.cdd.call<{self.result}>('{self.mcp_name}', {arguments})")

    def client_lines(self) -> list[str]:
        body = f"{{ {', '.join(self._arguments)} }}" if self.properties else "{}"
        if self.is_static:
            parameters = ", ".join(filter(None, ["api: CddApi", self._parameters]))
            return self._posted(f"static {self.name}({parameters})", self._checked(f"api.post<{self.result}>('{self._route_path(None)}', {body})", f"'{self._route_path(None)}'"))
        address = "/".join(f"${{encodeURIComponent(this.#{Name(name).camel})}}" for name in self.identity) or None
        route = f"`{self._route_path(address)}`"
        if not self.is_held:
            return self._posted(f"{self.name}({self._parameters})", self._checked(f"this.api.post<{self.result}>({route}, {body})", route))
        parameters = ", ".join(filter(None, [self._parameters, f"{_SIGNAL}?: AbortSignal"]))
        return self._posted(f"{self.name}({parameters})", self._checked(f"this.api.post<{self.result}>({route}, {body}, {_SIGNAL})", route))

    def _checked(self, call: str, route: str) -> str:
        """call, its answer checked to be the object's data where its tool answers an object's data, or a list where it
        answers a list of them (``dataAnswered``): an answer of another shape, such as a bare 'ok' a route answered,
        fails at the call naming its route, not later in the page as 'not iterable'."""
        shape = _DATA_RESULT.fullmatch(self.result)
        if shape is None:
            return call
        return f"dataAnswered({call}, {route}, '{'list' if shape.group(1) else 'object'}')"

    def _method(self, signature: str, call: str) -> list[str]:
        if self.returns_itself:
            return ["", f"  async {signature}: Promise<this> {{", f"    return this.changed(await {call})", "  }"]
        return ["", f"  {signature}: Promise<{self.result}> {{", f"    return {call}", "  }"]

    def _posted(self, signature: str, call: str) -> list[str]:
        """A browser call answers null once the page has shown its failure, and the object then keeps its state."""
        if self.returns_itself:
            # Named apart from every argument, as a UX control's new_interaction takes one called state.
            kept = f"{_ANSWERED_STATE} && !{_SIGNAL}?.aborted" if self.is_held else _ANSWERED_STATE
            return ["", f"  async {signature}: Promise<this | null> {{", f"    const {_ANSWERED_STATE} = await {call}", f"    return {kept} ? this.changed({_ANSWERED_STATE}) : null", "  }"]
        return ["", f"  {signature}: Promise<{self.result} | null> {{", f"    return {call}", "  }"]

    def route_lines(self) -> list[str]:
        node = self._owner.adapter_name
        sent = ", ".join(f"sent.{name}" for name in self.properties)
        if self.is_static:
            target = f"{node}.{self.name}(cdd{', ' if sent else ''}{sent})"
        elif self.identity:
            target = f"{node}.fromRequest(cdd, request).{self.name}({sent})"
        else:
            target = f"new {node}(cdd).{self.name}({sent})"
        path = self.route
        if not self.properties:
            return [f"  {{ path: '{path}', run: (cdd, request) => {target} }},"]
        read = _SentArguments(self.properties, self.required).read_call
        return ["  {", f"    path: '{path}',", "    run: (cdd, request) => {", f"      const sent = {read}", f"      return {target}", "    },", "  },"]

    @property
    def route(self) -> str:
        """The route its tool is served at, each part of the object's identity a :name."""
        return self._route_path("/".join(f":{name}" for name in self.identity) or None)

    def _route_path(self, address: str | None) -> str:
        return "/".join(["", self._owner.slug, *([address] if address else []), self.path_tail])


class TypeScriptToolset:
    """One annotated toolset, written as one TypeScript file of its generated classes and one of its starting-point views."""

    def __init__(self, toolset: AgentToolSet, folder: Path, peers: dict[str, TypeScriptToolset], places: GeneratedPlaces) -> None:
        self.toolset = toolset
        self._places = places
        self._tools = sorted(toolset.tools_published_to(annotation_kinds.answering_calls), key=lambda tool: tool.mcp_name)
        self._folder = PurePosixPath(folder.as_posix())
        self._peers = peers
        self._shapes: dict[str, type] = {}
        # Each class's data shape, made once, by the class.
        self._data_shapes: dict[type, _DataShape] = {}
        # The classes a field sends what it holds as (``sent_as``): their data is their own fields alone.
        self.sent_as_classes: set[type] = set()
        self._imports: set[tuple[str, str]] = set()
        self.name = type(toolset).__name__
        self.slug = toolset.slug
        self.identity_fields = DataClass.of(type(toolset)).identity
        # The kind of practice node its class declares, once its files are rendered; none for any other class.
        self.node_kind: _NodeKind | None = None
        self.repeatable_routes: list[str] = []
        self.held_routes: list[str] = []

    @property
    def file_path(self) -> PurePosixPath:
        return self._folder / f"{self.slug}.ts"

    @property
    def views_file_path(self) -> PurePosixPath:
        return self._folder / f"{self.slug}{_VIEWS_SUFFIX}.tsx"

    @property
    def adapter_name(self) -> str:
        return f"{self.name}Adapter"

    @property
    def client_name(self) -> str:
        return f"{self.name}ClientGenerated"

    @property
    def data_name(self) -> str:
        return self.shape_of(self._data_shape).name if self._data_shape else f"{self.name}Data"

    @property
    def routes_name(self) -> str:
        """The name of the routes of the class's tools, which a server mounts to serve them."""
        return f"{Name(self.slug).camel}Routes"

    @property
    def _data_shape(self) -> type | None:
        """The toolset's class when it annotates properties as its data."""
        toolset_class = type(self.toolset)
        return toolset_class if DataClass.of(toolset_class).fields else None

    @property
    def peer_classes(self) -> dict[str, type]:
        """Every annotated toolset's class by name, for the types a module imports only for type checking."""
        return {peer.name: type(peer.toolset) for peer in self._peers.values()}

    def render(self) -> dict[PurePosixPath, str]:
        # The operations come first: writing them is what names the imports and nested shapes the files need.
        operations = [AdapterMethod(tool, self) for tool in self._tools]
        identity = self._identity_name()
        if len(identity) != len(self.identity_fields):
            raise MissingIdentityError(self.name)
        adapter = self._adapter_class(operations, identity)
        routes = self._routes(operations)
        client = self._client_class(operations, identity)
        edits = self._edits_class(operations, identity)
        data = self._data_lines()
        base = self._base_class()
        classes = [*self._header(bool(edits)), "", *data, *base, "", *client, "", *edits, *adapter, "", *routes]
        self.node_kind = _NodeKind.of(self, operations, identity)
        self.repeatable_routes = [operation.route for operation in operations if operation.is_repeatable]
        self.held_routes = [operation.route for operation in operations if operation.is_held]
        views = TypeScriptViews(self, operations, self.node_kind).render()
        return {self.file_path: self._joined(classes), self.views_file_path: self._joined(views)}

    def _joined(self, lines: list[str]) -> str:
        return "\n".join(lines).rstrip() + "\n"

    def _header(self, builds_edits: bool) -> list[str]:
        """The connection comes in only as a type, so a browser can load this file and runs nothing of Node."""
        edit = f", type {_BATCH_EDIT}" if builds_edits else ""
        return [
            _NOTE.format(source=f"the @mcp operations of {self.name}"),
            f"import type {{ {ADAPTER_CONNECTION.name} }} from '{self.relative(ADAPTER_CONNECTION.template)}'",
            f"import {{ CddNotReadError, dataAnswered, readArguments{edit}, type CddApi, type CddRequest, type CddRoute }} from '{self.relative(_SHARED_FILE)}'",
            *self._peer_import_lines(),
        ]

    def relative(self, file_name: str) -> str:
        """How this toolset's files import the generated file file_name (*GeneratedPlaces.imported*)."""
        return self._places.imported(self.file_path, file_name)

    def _peer_import_lines(self) -> list[str]:
        grouped: dict[str, list[str]] = {}
        for peer, name in sorted(self._imports):
            grouped.setdefault(peer, []).append(name)
        return [self._import_line(peer, names) for peer, names in grouped.items()]

    def _import_line(self, peer_name: str, names: list[str]) -> str:
        peer = self._peers[peer_name]
        return f"import type {{ {', '.join(names)} }} from '{self.relative(peer.file_path.as_posix())}'"

    def _data_lines(self) -> list[str]:
        # A toolset with no data of its own still states the data its operations answer, such as a repository's commit.
        root = self._data_shape
        lines: list[str] = [f"export type {self.data_name} = {_OPEN_DATA}", ""] if root is None else []
        if root is not None:
            self._shapes[self.shape_of(root).name] = root
        written: set[str] = set()
        while unwritten := [name for name in self._shapes if name not in written]:
            for name in unwritten:
                written.add(name)
                shape = self.shape_of(self._shapes[name])
                lines.extend([*shape.lines(), *shape.blank_lines()])
        return lines

    def shape_of(self, shape: type) -> _DataShape:
        """The data shape of shape, a class whose annotated properties are its data, made once for this file."""
        if shape not in self._data_shapes:
            self._data_shapes[shape] = _DataShape(shape, self)
        return self._data_shapes[shape]

    def hint_type(self, hint: TypeHint) -> str:
        """The TypeScript type of a field's or an answer's hint, as this file writes it: a peer toolset's data by its
        name, imported; a nested data shape written beside this toolset's own."""
        field = _FieldHint(hint)
        if field.is_reference:
            return self._reference_type(field.unwrapped)
        hint = field.unwrapped
        peer = self._peer_named_by(hint)
        if peer is not None:
            return self._peer_data(peer)
        if _FieldHint(hint).is_shape:
            return self._shape_reference(hint)
        return self._held_type(hint)

    def _held_type(self, hint: TypeHint) -> str:
        """The TypeScript type of a hint that is neither a peer's data nor a data shape: a literal, a union, a list, a
        record, an enum, or a scalar."""
        origin = get_origin(hint)
        if origin is Literal:
            return " | ".join(json.dumps(word).replace('"', "'") for word in get_args(hint))
        if origin in (Union, types.UnionType):
            return " | ".join(self.hint_type(option) for option in get_args(hint))
        if origin is list:
            return _TypeText(self.hint_type(get_args(hint)[0])).as_list
        if origin is dict:
            return f"Record<string, {self.hint_type(get_args(hint)[1])}>"
        if isinstance(hint, type) and issubclass(hint, Enum):
            return " | ".join(json.dumps(member.value).replace('"', "'") for member in hint)
        if isinstance(hint, type) and issubclass(hint, str):
            # A string of a kind of its own, such as a board element's id, is sent as the string it is.
            return "string"
        return _SCALAR_TYPES.get(hint, "unknown")

    def blank_of(self, hint: TypeHint) -> str:
        """The empty value of a field's hint, as a blank of its data writes it (``_DataShape.blank_lines``): null where
        it may be null, an empty list, record or string, zero, false, the first of a few named words or of an
        enumeration's values, and a nested shape with each of its own fields empty."""
        field = _FieldHint(hint)
        held = field.unwrapped
        origin = get_origin(held)
        if origin in (Union, types.UnionType):
            options = get_args(held)
            return "null" if type(None) in options else self.blank_of(options[0])
        if origin is list:
            return "[]"
        if origin is dict:
            return "{}"
        if origin is Literal:
            return json.dumps(get_args(held)[0]).replace('"', "'")
        if isinstance(held, type) and issubclass(held, Enum):
            return json.dumps(next(iter(held)).value).replace('"', "'")
        if isinstance(held, type) and issubclass(held, str):
            return "''"
        if isinstance(held, type) and DataClass.of(held).fields:
            return self._blank_shape(held, field.is_reference)
        return _BLANK_SCALARS.get(held, "null")

    def _blank_shape(self, shape: type, is_reference: bool) -> str:
        """A nested shape with every field empty: its identity fields alone for a reference, as it is sent."""
        if not is_reference:
            return self.shape_of(shape).blank
        fields = DataClass.of(shape).fields
        named = [f"{name}: {self.blank_of(self.shape_of(shape).field_hint(fields[name]))}" for name in DataClass.of(shape).identity]
        return f"{{ {', '.join(named)} }}"

    def _reference_type(self, hint: TypeHint) -> str:
        """The identity fields alone of the object a reference field names, such as `{ name: string }` for a column, and
        a list of them for a field that names several, as `DataClass.reference` sends each."""
        if get_origin(hint) in (Union, types.UnionType):
            return " | ".join(self._reference_type(option) for option in get_args(hint))
        if get_origin(hint) is list:
            return _TypeText(self._reference_type(get_args(hint)[0])).as_list
        if hint is type(None):
            return "null"
        return self.shape_of(hint).reference

    def identity_type(self, hint: TypeHint) -> str:
        """An identity field's type: an object with an identity of its own is named by that identity alone, as
        `DataClass.reference` sends it, such as a progress's fidelity as `{ slug: string }`."""
        held = _FieldHint(hint).unwrapped
        if isinstance(held, type) and DataClass.of(held).identity:
            return self._reference_type(held)
        return self.hint_type(hint)

    def _shape_reference(self, shape: type) -> str:
        name = self.shape_of(shape).name
        for peer in self._peers.values():
            if peer._data_shape is shape:
                if peer is not self:
                    self._imports.add((peer.name, name))
                return name
        self._shapes.setdefault(name, shape)
        return name

    def _base_class(self) -> list[str]:
        """The shared base: state and getters, no calls. Nothing uses it directly; code holds one of its subtypes."""
        getters = [line for name, hint in self.data_fields().items() for line in self._getter(name, hint)]
        return [
            f"export class {self.name} {{",
            f"  #state: {self.data_name} | null",
            "  readonly #listeners = new Set<() => void>()",
            "",
            f"  constructor(state: {self.data_name} | null) {{",
            "    this.#state = state",
            "  }",
            "",
            f"  toJSON(): {self.data_name} {{",
            "    return this.#read()",
            "  }",
            "",
            "  // Whether it holds the state Python sent; one built from its name alone holds none until an operation answers.",
            "  get isRead(): boolean {",
            "    return this.#state !== null",
            "  }",
            *getters,
            *self._base_state_changes(),
            "}",
        ]

    def _base_state_changes(self) -> list[str]:
        """The base's members that tell a view its state changed, and the one read every getter goes through."""
        return [
            "",
            "  // A view subscribes here so it draws the state an operation returned; the answer unsubscribes.",
            "  onChanged(listener: () => void): () => void {",
            "    this.#listeners.add(listener)",
            "    return () => {",
            "      this.#listeners.delete(listener)",
            "    }",
            "  }",
            "",
            f"  protected changed(state: {self.data_name}): this {{",
            "    this.#state = state",
            "    for (const listener of this.#listeners) listener()",
            "    return this",
            "  }",
            "",
            "  // A server adapter is built from the name a request carries, before Python has sent its state.",
            f"  #read(): {self.data_name} {{",
            f"    if (!this.#state) throw new CddNotReadError('{self.slug}')",
            "    return this.#state",
            "  }",
        ]

    def data_fields(self) -> dict[str, TypeHint]:
        return self.shape_of(self._data_shape).fields if self._data_shape else {}

    def _getter(self, name: str, hint: TypeHint) -> list[str]:
        optional = get_origin(hint) is NotRequired
        shown = self.hint_type(get_args(hint)[0] if optional else hint)
        return ["", f"  get {Name(name).camel}(): {shown}{' | undefined' if optional else ''} {{", f"    return this.#read().{name}", "  }"]

    def _adapter_class(self, operations: list[AdapterMethod], identity: tuple[str, ...]) -> list[str]:
        held = "".join(f", {Name(name).camel}: string" for name in identity)
        return [
            f"export class {self.adapter_name} extends {self.name} {{",
            *self._private_identity(identity),
            f"  constructor(protected readonly cdd: CddConnection{held}, state: {self.data_name} | null = null) {{",
            "    super(state)",
            *[_PythonName(name).kept for name in identity],
            "  }",
            *self._from_request(identity),
            *[line for operation in operations for line in operation.adapter_lines()],
            "}",
        ]

    def _private_identity(self, identity: tuple[str, ...]) -> list[str]:
        return [_PythonName(name).private_field for name in identity] + ([""] if identity else [])

    def _from_request(self, identity: tuple[str, ...]) -> list[str]:
        """Builds the server adapter for the object a request names, so an application never parses the address."""
        if not identity:
            return []
        read = _SentArguments({name: {"type": "string"} for name in identity}, list(identity)).read_call
        named = ", ".join(f"named.{name}" for name in identity)
        return [
            "",
            f"  static fromRequest(cdd: CddConnection, request: CddRequest): {self.adapter_name} {{",
            f"    const named = {read}",
            f"    return new {self.adapter_name}(cdd, {named})",
            "  }",
        ]

    def _client_class(self, operations: list[AdapterMethod], identity: tuple[str, ...]) -> list[str]:
        held = "".join(f", {Name(name).camel}: string = state?.{self._identity_path(field)} ?? ''" for name, field in zip(identity, self.identity_fields))
        return [
            f"export class {self.client_name} extends {self.name} {{",
            *self._private_identity(identity),
            f"  constructor(readonly api: CddApi, state: {self.data_name} | null = null{held}) {{",
            "    super(state)",
            *[_PythonName(name).kept for name in identity],
            "  }",
            *self._named(identity),
            *self._edits_getter(operations, identity),
            *[line for operation in operations for line in operation.client_lines()],
            "}",
        ]

    @property
    def edits_name(self) -> str:
        return f"{self.name}Edits"

    def _edits_getter(self, operations: list[AdapterMethod], identity: tuple[str, ...]) -> list[str]:
        """The edits of the object the client names, so a page sends graph.batch its operations by the client it holds."""
        if not identity or not any(operation.identity for operation in operations):
            return []
        named = ", ".join(f"this.#{Name(name).camel}" for name in identity)
        return ["", f"  get edits(): {self.edits_name} {{", f"    return new {self.edits_name}({named})", "  }"]

    def _edits_class(self, operations: list[AdapterMethod], identity: tuple[str, ...]) -> list[str]:
        """Each operation of one named object as the edit graph.batch is sent; an object no tool names by its identity
        has none, since graph.batch sends each edit to the object its arguments name."""
        named = [operation for operation in operations if operation.identity]
        if not identity or not named:
            return []
        return [
            f"// Each operation of one {self.name} as the edit graph.batch is sent: its tool's published name and its arguments.",
            f"export class {self.edits_name} {{",
            *self._private_identity(identity),
            f"  constructor({', '.join(f'{Name(name).camel}: string' for name in identity)}) {{",
            *[_PythonName(name).kept for name in identity],
            "  }",
            *[line for operation in named for line in operation.edit_lines()],
            "}",
            "",
        ]

    def _identity_path(self, field: str) -> str:
        """Where the data holds the value of identity field: the field itself, or, for a field holding an object named
        by one field of its own, that field inside it (`ticket?.name`)."""
        held = _FieldHint(self.shape_of(type(self.toolset)).fields.get(field)).unwrapped if self._data_shape else None
        named = DataClass.of(held).identity if isinstance(held, type) else ()
        return f"{field}?.{named[0]}" if len(named) == 1 else field

    def _named(self, identity: tuple[str, ...]) -> list[str]:
        """Page code that knows only an object's name can still act on it, before it has read the object."""
        if not identity:
            return []
        names = [Name(name).camel for name in identity]
        return [
            "",
            f"  static named(api: CddApi, {', '.join(f'{name}: string' for name in names)}): {self.client_name} {{",
            f"    return new {self.client_name}(api, null, {', '.join(names)})",
            "  }",
        ]

    def _routes(self, operations: list[AdapterMethod]) -> list[str]:
        """One route for each tool, so the browser adapter and the server adapter meet at a path neither side writes; and
        each path by its operation's name, so a page that tells one call from another, such as its own reads, names the
        operation and never writes a path by hand."""
        paths = [f"export const {Name(self.slug).camel}Paths = {{", *[f"  {operation.name}: '{operation.route}'," for operation in operations], "} as const", ""]
        return [*paths, f"export const {self.routes_name}: CddRoute[] = [", *[line for operation in operations for line in operation.route_lines()], "]"]

    def _identity_name(self) -> tuple[str, ...]:
        return next(filter(None, map(self.identity_of, self._tools)), ())

    def identity_of(self, tool: AgentTool) -> tuple[str, ...]:
        """The arguments that name the object, its loader's: a loader with none, like the current board's, names none."""
        if not OnSubject.annotates(tool.callable):
            return ()
        load = ToolsetMembers.of(type(self.toolset)).subject_loader.loader
        return tuple(inspect.signature(load).parameters)

    def result_of(self, tool: AgentTool) -> str:
        """The TypeScript type of what tool answers, typed from its return hint the way a data field is typed. An
        operation a base class declares as answering ``Self``, such as every practice node's ``show``, answers the data
        of the object it is called on."""
        hint = self._return_hint(tool.callable)
        return self.data_name if hint is Self else self.hint_type(hint)

    def _return_hint(self, function: ClassMember) -> TypeHint:
        """function's return hint, resolved in its module with the peer toolsets' classes, which a module may import
        only for type checking; a hint that names nothing either knows stays unread and is typed ``unknown``."""
        try:
            return get_type_hints(function, localns=self.peer_classes).get("return", inspect.Signature.empty)
        except (NameError, TypeError):
            return inspect.Signature.empty

    def _peer_named_by(self, hint: TypeHint) -> str | None:
        """The name of the peer toolset whose class hint is, whose data a tool answering it sends; none for any other
        hint."""
        return next((name for name, peer in self._peers.items() if isinstance(hint, type) and type(peer.toolset) is hint), None)

    def _peer_data(self, name: str) -> str:
        peer = self._peers[name]
        if peer is not self:
            self._imports.add((name, peer.data_name))
        return peer.data_name

    @property
    def is_practice_node(self) -> bool:
        """Whether the class is a practice node class, whose nodes the knowledge graph holds: it names the types of graph
        node its tools take (``loaded_types``), as the base node model, *PersistentNode*, gives every one. Such a class
        has the whole chain, its schema, the base node model, its practice's base model, its client and node kind, and a
        view built on its practice's base view over the base node view; any other object has its client and a plain view
        over it alone. This is the one fact that tells the two apart."""
        return callable(getattr(type(self.toolset), "loaded_types", None))


def practice_base_view(practice: str) -> str:
    """What a practice's generated base view is called, such as StoriesNodeViewGenerated."""
    return f"{Name(practice).title_pascal}NodeViewGenerated"


def practice_view_parts(practice: str) -> str:
    """What a practice's own parts of the base node view are called, such as storiesNodeViewParts."""
    return f"{Name(practice).camel}NodeViewParts"


def practice_view_parts_file(practice: str) -> str:
    """The file a practice keeps its own parts of the base node view in, by hand, in its web package, or that the install
    writes beside its base view when it keeps none: stories-node-view-parts.tsx."""
    return f"{Name(practice).kebab}-node-view-parts.tsx"


def practice_base_view_file(practice: str) -> str:
    """Where the install holds a practice's generated base view, beside its kinds."""
    return f"{_PRACTICES}/{practice}/{Name(practice).kebab}-node-view.tsx"


class _NodeKind:
    """What a practice node class declares in Python (``loaded_types``, ``child_kinds``, ``child_labels``,
    ``movable_under``, ``editable_fields``), written beside its views as the *NodeKind* a page draws and edits a node of
    it by, so no page keeps its own list of what a node adds or moves under."""

    def __init__(self, owner: TypeScriptToolset, operations: list[AdapterMethod], identity: tuple[str, ...]) -> None:
        self._owner = owner
        self._kind = type(owner.toolset)
        self._operations = {operation.name: operation for operation in operations}
        self._identity = identity

    @classmethod
    def of(cls, owner: TypeScriptToolset, operations: list[AdapterMethod], identity: tuple[str, ...]) -> _NodeKind | None:
        """The kind of a practice node class (*TypeScriptToolset.is_practice_node*), whatever it edits, a DDD context
        mapping, whose fields alone are edited, as much as an epic; none for any other object, whose view is a plain one.
        A node class its tools do not name by its file and its path is refused (*NodeClassNotNamedByPlace*)."""
        if not owner.is_practice_node:
            return None
        if not identity or identity[0] != "file" or not set(identity) <= set(_PLACE_HELD):
            raise NodeClassNotNamedByPlace(owner.name, identity)
        return cls(owner, operations, identity)

    @property
    def name(self) -> str:
        return f"{Name(self._owner.slug).camel}Kind"

    @property
    def practice(self) -> str:
        """The practice whose folder the class's toolset is written in; none outside a practice."""
        return GeneratedPlaces.practice_of(self._owner.file_path)

    @property
    def base_view(self) -> str:
        """The view the node's view is built on: its practice's generated base view, else the base node view."""
        return practice_base_view(self.practice) if self.practice else _NODE_VIEW

    @property
    def base_view_file(self) -> str:
        """The install's file that holds the view the node's view is built on."""
        return practice_base_view_file(self.practice) if self.practice else _NODE_VIEW_FILE

    def offered(self, shown: list[AdapterMethod]) -> list[str]:
        """The operations of the view a page offers beside it: the base edits and each child's add."""
        beside = {*_OFFERED_BESIDE, *(operation.name for _child, operation, _sent in self._children())}
        return sorted(operation.name for operation in shown if operation.name in beside)

    def lines(self, whole: str) -> list[str]:
        owner = self._owner
        mover = self._operations.get("moveUnder")
        return [
            "",
            f"// The {owner.name} as the Knowledge Graph's tree and the Node Editor draw and edit it, as its Python class declares it.",
            f"export const {self.name}: NodeKind = {{",
            f"  tools: '{owner.slug}',",
            f"  nodeTypes: [{self._quoted(self._kind.loaded_types())}],",
            f"  client: ({', '.join(['api', *(_PLACE_HELD[name][2] for name in self._identity)])}) => {owner.client_name}.named({self._held(2)}),",
            f"  whole: (api, node) => {whole},",
            f"  childKinds: [{', '.join(self._child(child, operation, sent) for child, operation, sent in self._children())}],",
            f"  movableUnder: [{self._quoted(getattr(self._kind, 'movable_under', ()) if mover else ())}],",
            *([f"  moveUnder: (place, parent) => {self._edits()}.moveUnder({self._parent_sent(mover)}),"] if mover else []),
            f"  editableFields: [{self._quoted(getattr(self._kind, 'editable_fields', {}))}],",
            f"  childLists: {self._lists_written()},",
            *([f"  referenceLists: [{self._quoted(self._reference_lists())}],"] if self._reference_lists() else []),
            "}",
        ]

    def _lists_written(self) -> str:
        """The child lists as the kind writes them: ``{ epics: ['Epic', 'SubEpic'] }``, ``{}`` for none."""
        lists = ", ".join(f"{key}: [{self._quoted(types)}]" for key, types in self._child_lists().items())
        return f"{{ {lists} }}" if lists else "{}"

    def _child_lists(self) -> dict[str, tuple[str, ...]]:
        """Each list of the class's data that holds the nodes under it in full, by its key, with the types of graph node
        each holds (the held class's ``loaded_types``), as an epic's ``epics`` holds Epic and SubEpic: a page draws a
        node added or moved in the list its type is held in, and guesses none."""
        return {key: held.loaded_types() for key, held in self._lists_held(by_reference=False).items()}

    def _reference_lists(self) -> list[str]:
        """Each list of the class's data that names nodes held in full elsewhere, by their identity alone, as an
        increment's ``stories``: a node removed is taken out of it, and one renamed or moved is named there anew."""
        return list(self._lists_held(by_reference=True))

    def _lists_held(self, by_reference: bool) -> dict[str, type]:
        """The data's lists of practice nodes, by their key, with the node class each holds, sent in full or by identity."""
        data = DataClass.of(self._kind)
        held: dict[str, type] = {}
        for key, field in data.fields.items():
            if data.sends_by_identity(field) != by_reference:
                continue
            getter = field.fget
            hint = get_type_hints(getter, globalns=getter.__globals__, localns=dict(self._owner.peer_classes)).get("return")
            item = get_args(hint)[0] if get_origin(hint) is list and get_args(hint) else None
            if isinstance(item, type) and callable(getattr(item, "loaded_types", None)):
                held[key] = item
        return held

    def named_client(self) -> str:
        """The client of the node the graph answered, named by its place."""
        return f"{self._owner.client_name}.named(api, {', '.join(_PLACE_HELD[name][1] for name in self._identity)})"

    def _held(self, where: int) -> str:
        return ", ".join(["api", *(_PLACE_HELD[name][where] for name in self._identity)])

    def _edits(self) -> str:
        return f"new {self._owner.edits_name}({', '.join(_PLACE_HELD[name][0] for name in self._identity)})"

    def _children(self) -> list[tuple[str, AdapterMethod, str]]:
        """Each child kind the class declares a person adds by the name they type alone, by its type, with the operation
        that adds it and the arguments it is sent: the name alone to a ``new_<type>`` whose add takes nothing else
        (``child_kinds``), and to a tool written by hand the name as the argument it types and the rest as the class
        gives them (``child_added_by``, *AddedBy*), such as a scenario's Then, ``newStep('then', name)``. A child
        declared there that its tool cannot add stops the install (*ChildNotAddedByItsTool*)."""
        added = [(kind, self._operations.get(Name(f"new_{Name(kind).snake}").camel)) for kind in getattr(self._kind, "child_kinds", {})]
        declared = [(kind, operation, self._named(operation)) for kind, operation in added if operation and operation.required == ["name"]]
        by_hand = [(kind, *self._added_by(kind, by)) for kind, by in getattr(self._kind, "child_added_by", {}).items()]
        return [*declared, *by_hand]

    def _label(self, child: str) -> str:
        """What a person calls a child of type child: its class's ``child_labels`` where the type's own name does not say
        it, as an epic's epics are its Sub-epics, else the type's name as a person reads it."""
        labels = getattr(self._kind, "child_labels", {})
        return labels.get(child) or (child if child in getattr(self._kind, "child_added_by", {}) else _PythonName(Name(child).snake).label)

    def _new_name(self, child: str) -> str:
        """The name a child of type child takes when the person types none: its class's ``child_new_names``, as an
        epic's sub-epic is New SubEpic and a scenario's step New step, else New and the type, as a story's New Scenario,
        so a page names a new node as Python says and keeps no list of its own."""
        return getattr(self._kind, "child_new_names", {}).get(child) or f"New {child}"

    def _named(self, operation: AdapterMethod) -> str:
        """The arguments a ``new_<type>`` whose add takes nothing else but its name is sent: the name typed, and the
        sibling it goes before when it takes one (``before``), any optional one between them sent as undefined, so the
        + adds the child at its place in one edit."""
        sent = ["name" if argument == "name" else _PLACE if argument == operation.placing else "undefined" for argument in operation.properties]
        while sent and sent[-1] == "undefined":
            sent.pop()
        return ", ".join(sent)

    def _added_by(self, child: str, by: Any) -> tuple[AdapterMethod, str]:
        """The tool written by hand that adds child by the name typed (*AddedBy*), with what it is sent; a tool the class
        does not have is refused (*ChildNotAddedByItsTool*), since the + would leave the child out without a word."""
        operation = self._operations.get(Name(by.tool).camel)
        if operation is None:
            raise ChildNotAddedByItsTool(self._owner.name, child, "", by.tool)
        return operation, self._sent(operation, child, by)

    def _sent(self, operation: AdapterMethod, child: str, by: Any) -> str:
        """The arguments a tool written by hand is sent to add child by the name typed (*AddedBy*), in the order it
        takes them: an optional one nothing gives is sent as undefined when one after it is sent, and left off the end.
        A name typed or an argument given that the tool does not take, and an argument it cannot go without that neither
        the name nor by gives, wherever it stands, are refused (*ChildNotAddedByItsTool*)."""
        untaken = [argument for argument in (by.typed, *by.given) if argument not in operation.properties]
        if untaken:
            raise ChildNotAddedByItsTool(self._owner.name, child, untaken[0], by.tool, is_taken=False)
        sent = [self._argument(operation, argument, child, by) for argument in operation.properties]
        while sent and sent[-1] == "undefined":
            sent.pop()
        return ", ".join(sent)

    def _argument(self, operation: AdapterMethod, argument: str, child: str, by: Any) -> str:
        """What argument is sent as to add child: the name typed, what by gives it, else undefined for an optional one."""
        if argument == by.typed:
            return "name"
        if argument == operation.placing:
            return _PLACE
        if argument in by.given:
            return f"'{by.given[argument]}'"
        if argument in operation.required:
            raise ChildNotAddedByItsTool(self._owner.name, child, argument, by.tool)
        return "undefined"

    def _child(self, child: str, operation: AdapterMethod, sent: str) -> str:
        """One kind of child as the + adds it, by its type, what a person calls it and the name it takes when none is
        typed: with the sibling it goes before when its tool takes one."""
        taken = f"place, name, {_PLACE}" if _PLACE in sent.split(", ") else "place, name"
        return f"{{ type: '{child}', label: '{self._label(child)}', newName: '{self._new_name(child)}', edit: ({taken}) => {self._edits()}.{operation.name}({sent}) }}"

    def _parent_sent(self, mover: AdapterMethod) -> str:
        """The parent as the move_under takes it: a path for one that names it by its path, else its place."""
        parent = next(iter(mover.properties.values()), {})
        return "parent.read_path" if parent.get("type") == "string" else "parent"

    def _quoted(self, names: Iterable[str]) -> str:
        return ", ".join(f"'{name}'" for name in names)

    @property
    def builds_edits(self) -> bool:
        """Whether the kind builds any edit with its class's edits for graph.batch: a move under or a child's add; a
        node whose fields alone are edited, as a DDD context mapping, builds none."""
        return "moveUnder" in self._operations or bool(self._children())


class NodeClassNotNamedByPlace(ValueError):
    """A practice node class, one whose nodes the knowledge graph holds, whose tools do not name a node by its file and
    its path: its generated view could not be built on its practice's base view, so the install stops, naming the class,
    rather than write it as a plain object's view."""

    def __init__(self, name: str, identity: tuple[str, ...]) -> None:
        super().__init__(f"{name} is a practice node class, but its tools name a node by {', '.join(identity) or 'nothing'}; annotate its class @identity('file', 'read_path') as the base node model's tools name a node")
        self.name = name
        self.identity = identity


class ChildNotAddedByItsTool(ValueError):
    """A child a practice node class declares in child_added_by (AddedBy) that its tool cannot add by the name a person types: the class has no tool of that name, the name typed or an argument the AddedBy gives is not one the tool takes (is_taken false), or the tool takes an argument it cannot go without that neither the name typed nor the AddedBy gives, wherever it stands among the tool's arguments. The Knowledge Graph's + would leave the child out, or add it short, without a word, so the install stops, naming the kind, the child and the tool or argument (cards 59b066c258c3, 9012fe2f273f)."""

    def __init__(self, kind: str, child: str, missing: str, tool: str, is_taken: bool = True) -> None:
        reason = self._reason(missing, tool, is_taken)
        super().__init__(f"{kind} declares the child {child} in child_added_by, added through {tool}, but {reason}")
        self.kind = kind
        self.child = child
        self.missing = missing
        self.tool = tool

    def _reason(self, missing: str, tool: str, is_taken: bool) -> str:
        if not missing:
            return f"the class has no tool {tool}; name one of its tools in AddedBy"
        if not is_taken:
            return f"{tool} takes no argument {missing}, which its AddedBy names; name in AddedBy only arguments {tool} takes"
        return f"{tool} takes {missing}, which neither the name typed nor its AddedBy gives; give it in AddedBy, as AddedBy('{tool}', '<the argument the name is typed as>', {missing}='...')"


class TypeScriptViews:
    """Starting-point React views of one object: never a finished page, always composed or copied by the application.
    A practice node class's view is built on its practice's base view over the base node view; any other object's is a
    plain view over its client that reads the object itself. Which one is decided by TypeScriptToolset.is_practice_node
    alone, through the node kind it is handed."""

    def __init__(self, owner: TypeScriptToolset, operations: list[AdapterMethod], kind: _NodeKind | None = None) -> None:
        self._owner = owner
        self._operations = operations
        self._kind = kind
        self._fields = owner.data_fields()
        self._reader = next((operation for operation in operations if operation.name == _READ_OPERATION and operation.returns_itself and not operation.properties), None)
        self._edits = {field: edit for field in self._fields if (edit := self._edit_of(field))}
        self._source_files = [field for field, hint in self._fields.items() if _FieldHint(hint).is_source_file]
        # The name the view gives the object it draws, which every field and operation reads through.
        self._variable = _PythonName(owner.slug).parameter

    def render(self) -> list[str]:
        return [*self._header(), "", *self._hook(), "", *self._view(), *self._new_view(), *self._kind_lines()]

    @property
    def _shown(self) -> list[AdapterMethod]:
        """The operations the view draws itself: every one but its read and the edits drawn as editable fields."""
        drawn_elsewhere = [self._reader, *(edit[0] for edit in self._edits.values())]
        return [operation for operation in self._operations if not operation.is_static and operation not in drawn_elsewhere]

    def _kind_lines(self) -> list[str]:
        """The node's kind, drawing its whole view with the operations a page offers beside it left out."""
        if self._kind is None:
            return []
        offered = self._kind.offered(self._shown)
        named = ", ".join(f"'{name}'" for name in offered)
        operations = f" operations={{offeredBeside({named})}}" if offered else ""
        return self._kind.lines(f"<{self._owner.name}ViewGenerated client={{{self._kind.named_client()}}}{operations} />")

    def _header(self) -> list[str]:
        owner = self._owner
        return [
            _NOTE.format(source=f"the @mcp operations of {owner.name}"),
            _JSX_PRAGMA,
            "import { useEffect, useReducer, type ReactNode } from 'react'",
            "",
            f"import type {{ CddApi }} from '{owner.relative(_SHARED_FILE)}'",
            f"import {{ {self._shared_views()} }} from '{owner.relative(_VIEWS_FILE.removesuffix('x'))}'",
            *([f"import {{ {SOURCE_FIELD.name} }} from '{owner.relative(SOURCE_FIELD.template.removesuffix('x'))}'"] if self._source_files else []),
            *self._kind_imports(),
            f"import {{ {owner.client_name}, {f'{owner.edits_name}, ' if self._kind and self._kind.builds_edits else ''}type {owner.name}, type {owner.data_name} }} from './{owner.slug}'",
        ]

    def _shared_views(self) -> str:
        """The parts of the shared views a view draws with; one that reads its object first takes the read and the view
        of its failure too, unless it is a node's, whose base view reads it."""
        reads = self._reader is not None and self._kind is None
        return ", ".join(sorted([*(part.name for part in VIEW_PARTS), *(["ReadFailedView", "useReadFirst"] if reads else [])]))

    def _kind_imports(self) -> list[str]:
        if self._kind is None:
            return []
        owner = self._owner
        offered = "offeredBeside, " if self._kind.offered(self._shown) else ""
        return [
            f"import {{ {offered}type NodeKind }} from '{owner.relative(_NODE_KINDS_FILE.removesuffix('x'))}'",
            f"import type {{ EditOptions }} from '{owner.relative(_NODE_EDITS_VIEWS_FILE.removesuffix('.tsx'))}'",
            f"import {{ {self._kind.base_view} }} from '{owner.relative(self._kind.base_view_file.removesuffix('.tsx'))}'",
        ]

    def _hook(self) -> list[str]:
        name = self._owner.name
        return [
            f"// Draws the {name} again whenever its client takes on the state an operation returned.",
            f"export function use{name}<Client extends {name}>(client: Client): Client {{",
            "  const [, drawAgain] = useReducer((count: number) => count + 1, 0)",
            "  useEffect(() => client.onChanged(drawAgain), [client])",
            "  return client",
            "}",
        ]

    def _view(self) -> list[str]:
        owner = self._owner
        shown = self._shown
        return [
            *self._view_props(shown),
            "// Each field is editable where a domain operation changes it and read-only elsewhere; every other operation is a button or a form.",
            *(self._node_body(shown) if self._kind else self._object_body(shown)),
            "}",
        ]

    def _object_body(self, shown: list[AdapterMethod]) -> list[str]:
        owner = self._owner
        return [
            f"export function {owner.name}ViewGenerated({{ client, fields = {{}}, operations = {{}} }}: {owner.name}ViewProps): ReactNode {{",
            f"  const {self._variable} = use{owner.name}(client)",
            *self._read_first(),
            "  return (",
            f"    <section className=\"cdd-view cdd-{owner.slug}\">",
            *self._parts(shown, "      "),
            "    </section>",
            "  )",
        ]

    def _node_body(self, shown: list[AdapterMethod]) -> list[str]:
        """A node's view is built on its practice's base view, which builds on the base node view: the base reads the
        node first, sends each edit the view hands it with what the person entered, says Saving and Saved and reads the
        node back, so the node's view draws only its own fields and operations."""
        owner = self._owner
        variable = self._variable
        read = f" read={{() => {variable}.{self._reader.name}()}}" if self._reader else ""
        return [
            "// A node's view is built on its practice's base view, which reads the node, sends each edit, says Saving and Saved and catches what the person entered.",
            f"export function {owner.name}ViewGenerated({{ client, fields = {{}}, operations = {{}}, {_EDIT_OPTIONS} }}: {owner.name}ViewProps): ReactNode {{",
            f"  const {variable} = use{owner.name}(client)",
            "  return (",
            f"    <{self._kind.base_view} node={{{variable}}} kind=\"{owner.slug}\"{read} {_EDIT_OPTIONS}={{{_EDIT_OPTIONS}}}>",
            f"      {{({_EDITED}) => (",
            "        <>",
            *self._parts(shown, "          "),
            "        </>",
            "      )}",
            f"    </{self._kind.base_view}>",
            "  )",
        ]

    def _parts(self, shown: list[AdapterMethod], indent: str) -> list[str]:
        return [
            f"{indent}<div className=\"cdd-fields\">",
            *[f"{indent}  {self._field(field, hint)}" for field, hint in self._fields.items()],
            f"{indent}</div>",
            f"{indent}<div className=\"cdd-operations\">",
            *[f"{indent}  {self._operation(operation)}" for operation in shown],
            f"{indent}</div>",
        ]

    def _handler(self, arguments: str, call: str, reads_again: bool, answers: bool) -> str:
        """What a field's save or an operation's run does with the values typed: call, then the object read again when
        reads_again."""
        body = self._read_again(call, answers) if reads_again else call
        return f"async {arguments} => {body}" if reads_again else f"{arguments} => {body}"

    def _node_handler(self, arguments: str, entry: str, call: str, operation: AdapterMethod) -> str:
        """What a node's field save or operation run does: hands its base view what the person entered and the call,
        which the base sends and then reads the node back, unless the call answers the node itself."""
        reads_again = "" if self._reads_again_after(operation) else ", false"
        return f"{arguments} => {_EDITED}.sent({entry}, () => {call}{reads_again})"

    def _read_first(self) -> list[str]:
        """An object its show operation reads is read before it is drawn, when the view was handed it by name alone, and a
        read that fails is drawn with the reason the server gave (useReadFirst, ReadFailedView)."""
        if self._reader is None:
            return []
        variable = self._variable
        what = self._owner.slug.replace('-', ' ')
        return [
            f"  const readFailure = useReadFirst({variable}, () => {variable}.{self._reader.name}())",
            f"  if (readFailure) return <ReadFailedView what=\"{what}\" reason={{readFailure}} />",
            f"  if (!{variable}.isRead) return <p className=\"cdd-view-reading\">Reading the {what}…</p>",
        ]

    def _read_again(self, call: str, answers: bool) -> str:
        """call, then, on an object its show operation reads, the object read again, since call answered something else
        and the object may have changed: the field saved, or a child added. answers says whether the read keeps call's
        answer, for a form that shows it."""
        variable = self._variable
        if answers:
            return f"{{ const answer = await {call}; await {variable}.{self._reader.name}(); return answer }}"
        return f"{{ await {call}; return {variable}.{self._reader.name}() }}"

    def _reads_again_after(self, operation: AdapterMethod) -> bool:
        return self._reader is not None and not operation.returns_itself

    def _view_props(self, shown: list[AdapterMethod]) -> list[str]:
        """The props of the generated view: its client, and the fields and operations a page may draw its own way."""
        owner = self._owner
        return [
            f"export type {owner.name}ViewProps = {{",
            f"  client: {owner.client_name}",
            f"  fields?: Partial<Record<{self._union(Name(field).camel for field in self._fields)}, (object: {owner.client_name}) => ReactNode>>",
            f"  operations?: Partial<Record<{self._union(operation.name for operation in shown)}, (object: {owner.client_name}) => ReactNode>>",
            *([f"  {_EDIT_OPTIONS}?: EditOptions"] if self._kind else []),
            "}",
            "",
        ]

    def _union(self, names: Iterable[str]) -> str:
        quoted = [f"'{name}'" for name in names]
        return " | ".join(quoted) if quoted else "never"

    def _field(self, field: str, hint: TypeHint) -> str:
        variable = self._variable
        getter = Name(field).camel
        if field in self._source_files:
            fallback = self._source(field)
        elif field in self._edits:
            fallback = self._editable(field, hint)
        else:
            fallback = f"<ReadOnlyField label=\"{_PythonName(field).label}\" value={{{self._shown_value(field, hint)}}} />"
        return f"{{fields.{getter} ? fields.{getter}({variable}) : {fallback}}}"

    def _shown_value(self, field: str, hint: TypeHint) -> str:
        """A field as a person reads it: a reference by the one field that names the object it refers to, such as a
        ticket's column by its name."""
        value = f"{self._variable}.{Name(field).camel}"
        listed = self._listed_by(hint)
        if listed:
            return f"{value}{'?' if get_origin(hint) is NotRequired else ''}.map((each) => each.{listed})"
        if not _FieldHint(hint).is_reference:
            return value
        target = _FieldHint(hint).unwrapped
        is_union = get_origin(target) in (Union, types.UnionType)
        options = [option for option in get_args(target) if option is not type(None)] if is_union else [target]
        named = DataClass.of(options[0]).identity if len(options) == 1 else ()
        if len(named) != 1:
            return value
        may_be_none = is_union and type(None) in get_args(target)
        return f"{value}{'?' if may_be_none else ''}.{named[0]}"

    def _listed_by(self, hint: TypeHint) -> str:
        """The field a list of objects is drawn by, so a person reads them: each object's name, or, for objects sent by
        their identity alone, the last field of it, which names one within the rest, as a story's read path within its
        file; none for any other field."""
        held = _FieldHint(hint).unwrapped
        held = _FieldHint(get_args(held)[0]).unwrapped if get_origin(held) is list and get_args(held) else None
        if not isinstance(held, type):
            return ""
        if _FieldHint(hint).is_reference:
            named = DataClass.of(held).identity
            return named[-1] if named else ""
        return "name" if "name" in DataClass.of(held).fields else ""

    def _source(self, field: str) -> str:
        """A file field opens the shared source view at the line, or the range, the same data holds."""
        variable = self._variable
        place = [f" {Name(name).camel}={{{variable}.{Name(name).camel}}}" for name in ("line", "start_line", "end_line") if name in self._fields]
        return f"<SourceField api={{{variable}.api}} label=\"{_PythonName(field).label}\" path={{{variable}.{Name(field).camel}}}{''.join(place)} />"

    def _editable(self, field: str, hint: TypeHint) -> str:
        variable = self._variable
        operation, argument = self._edits[field]
        sent = ", ".join(self._edit_argument(name, value, argument) for name, value in operation.properties.items())
        call = f"{variable}.{operation.name}({sent})"
        if self._kind:
            save = self._node_handler("value", f"{{ field: '{Name(field).camel}', value }}", call, operation)
        else:
            save = self._handler("value", call, self._reads_again_after(operation), answers=False)
        return f"<EditableField label=\"{_PythonName(field).label}\" kind=\"{self._hint_input(hint)}\" value={{{variable}.{Name(field).camel}}} onSave={{{save}}} />"

    def _edit_argument(self, name: str, schema: Mapping[str, Any], argument: str) -> str:
        if name == argument:
            return f"value as {PublishedSchema(schema).typescript_type}"
        return f"{self._variable}.{Name(name).camel}" if name in self._fields else "undefined"

    def _operation(self, operation: AdapterMethod) -> str:
        variable = self._variable
        call = f"{variable}.{operation.name}({self._sent(operation)})"
        if self._kind:
            values = "values" if operation.properties else "values: {}"
            run = self._node_handler(self._values(operation), f"{{ operation: '{operation.name}', {values} }}", call, operation)
        else:
            run = self._handler(self._values(operation), call, self._reads_again_after(operation), answers=True)
        form = self._form(operation, run)
        return f"{{operations.{operation.name} ? operations.{operation.name}({variable}) : {form}}}"

    def _form(self, operation: AdapterMethod, run: str) -> str:
        shows = "" if operation.returns_itself else " showsResult"
        return f"<OperationForm label=\"{operation.label}\" inputs={{{self._inputs(operation)}}}{shows} onRun={{{run}}} />"

    def _values(self, operation: AdapterMethod) -> str:
        return "values" if operation.properties else "()"

    def _sent(self, operation: AdapterMethod) -> str:
        """What its form sends: each value the form asked for, an argument it did not ask for between them sent as
        undefined, and none after the last it asked for."""
        sent = [f"values.{name} as {PublishedSchema(schema).typescript_type}" if name in operation.asked else "undefined" for name, schema in operation.properties.items()]
        while sent and sent[-1] == "undefined":
            sent.pop()
        return ", ".join(sent)

    def _inputs(self, operation: AdapterMethod) -> str:
        inputs = [
            f"{{ name: '{name}', label: '{_PythonName(name).label}', kind: '{PublishedSchema(schema).input_kind}', isRequired: {'true' if name in operation.required else 'false'} }}"
            for name, schema in operation.asked.items()
        ]
        return f"[{', '.join(inputs)}]"

    def _new_view(self) -> list[str]:
        """The class operations that answer with an object of this kind, each as its own form."""
        owner = self._owner
        creators = [operation for operation in self._operations if operation.is_static and operation.result == owner.data_name]
        if not creators:
            return []
        return [
            "",
            f"export type {owner.name}NewViewProps = {{ api: CddApi; onCreated?: (state: {owner.data_name}) => void }}",
            "",
            f"export function {owner.name}NewViewGenerated({{ api, onCreated }}: {owner.name}NewViewProps): ReactNode {{",
            "  return (",
            f"    <section className=\"cdd-view cdd-new-{owner.slug}\">",
            *[f"      {self._creator(operation)}" for operation in creators],
            "    </section>",
            "  )",
            "}",
        ]

    def _creator(self, operation: AdapterMethod) -> str:
        call = f"{self._owner.client_name}.{operation.name}(api{', ' if operation.properties else ''}{self._sent(operation)})"
        return self._form(operation, f"async {self._values(operation)} => {{ const created = await {call}; if (created) onCreated?.(created); return created }}")

    def _edit_of(self, field: str) -> tuple[AdapterMethod, str] | None:
        """The operation that changes a field, and the argument carrying the new value, when it can be saved alone: one
        that answers the object first, else, on an object its show operation reads again, one that answers another and
        says with ``@edits`` that it changes the field. An argument that only shares the field's name says nothing then,
        since ``new_story(name)`` names the story it makes, not the epic."""
        for operation in sorted(self._operations, key=lambda each: not each.returns_itself):
            if operation.is_static or operation is self._reader:
                continue
            if not operation.returns_itself and not (self._reader and field in operation.annotated_edits):
                continue
            argument = self._argument_for(operation, field)
            if argument and all(name == argument or name in self._fields for name in operation.required):
                return operation, argument
        return None

    def _argument_for(self, operation: AdapterMethod, field: str) -> str | None:
        """The argument of operation that carries field's new value: the one of its name, unless operation adds a node,
        whose arguments say what it adds, as a story map's new_epic(name) names the epic; else the one argument of an
        operation annotated ``@edits`` of the field."""
        if field in operation.properties and not operation.adds_a_node:
            return field
        if field in operation.annotated_edits and len(operation.properties) == 1:
            return next(iter(operation.properties))
        return None

    def _hint_input(self, hint: TypeHint) -> str:
        hint = _FieldHint(hint).unwrapped
        if get_origin(hint) in (Union, types.UnionType):
            chosen = [option for option in get_args(hint) if option is not type(None)]
            return self._hint_input(chosen[0]) if len(chosen) == 1 else "json"
        if get_origin(hint) is list and get_args(hint) == (str,):
            return "list"
        return _HINT_INPUTS.get(hint, "json")


class LanguageAdapters(InstallPlace):
    """The language adapters an install writes: it records annotated toolsets during the install walk, then writes them
    together, because their files import each other. It writes no channel of a tool, so it is not an *Installation*."""

    def __init__(self, target: InstallTarget, record: InstallRecord, repository: RepositoryToolsets | None = None, web_packages: Path | None = None) -> None:
        super().__init__(target, record, repository)
        self._recorded: list[AgentToolSet] = []
        self._web_packages = web_packages
        self._places: GeneratedPlaces | None = None

    @classmethod
    def into(cls, target: InstallTarget, repository: RepositoryToolsets | None = None, web_packages: Path | None = None) -> LanguageAdapters:
        """Adapters writing into target that keep their own record of the folder, writing each practice's web package
        under the checkout web_packages, as a spec gives one of its own (*web_packages_root*)."""
        from harness.installation.install_record import InstallRecord

        return cls(target, InstallRecord(target), repository, web_packages)

    @property
    def web_packages_root(self) -> Path | None:
        """The checkout each practice's web package is written into, mirroring the repository: the one given, else the
        repository's own when the install is of it; none for an install of another project, which keeps no practice of
        its own, so no practice's file is written."""
        if self._web_packages is not None:
            return self._web_packages
        return self.repo if self.repo is not None and not self.installs_another_project else None

    def record(self, toolset: AgentToolSet) -> None:
        """Remember toolset when its class is annotated for TypeScript."""
        if _TYPESCRIPT in DataClass.of(type(toolset)).languages:
            self._recorded.append(toolset)

    def write_all(self, whole: bool = False) -> list[Path]:
        """Write every recorded toolset, with the connection and the browser-safe code they share. whole says the
        recorded toolsets are every one the repository adapts, so each other file in the folder, such as a copy a file
        manager left beside one, is removed and the folder holds the adapters alone."""
        if not self._recorded:
            return []
        written = self._write_recorded()
        if whole:
            self._remove_unwritten(set(written))
        return written

    def _remove_unwritten(self, written: set[Path]) -> None:
        places = self._places
        folders = [self.path / _FOLDER / _TYPESCRIPT, *(places.generated_folders if places is not None else [])]
        for folder in folders:
            for path in folder.rglob("*"):
                if path.is_file() and path not in written:
                    path.unlink()

    def _write_recorded(self) -> list[Path]:
        peers = self._typescript_toolsets()
        places = self._places
        named: dict[str, str] = {_CONNECTION_FILE: self._connection(), _SHARED_FILE: self._template(_SHARED_FILE), _BROWSER_API_FILE: self._template(_BROWSER_API_FILE), _PAGE_API_FILE: self._template(_PAGE_API_FILE), _VIEWS_FILE: self._template(_VIEWS_FILE), _MANIFEST_FILE: _MANIFEST}
        for peer in peers.values():
            named.update({path.as_posix(): text for path, text in peer.render().items()})
        for peer in peers.values():
            if DataClass.of(type(peer.toolset)).shares_file_views:
                named[_FILES_FILE] = self._file_views(peer)
        if any(peer.node_kind for peer in peers.values()):
            named[_NODE_KINDS_FILE] = self._template(_NODE_KINDS_FILE)
            named.update({name: self._template(name) for name in (_DRAWN_EDITS_FILE, _NODE_EDITS_VIEWS_FILE, _NODE_VIEW_FILE, _EXPLORER_TREES_FILE, _NODE_TREE_FILE, _TREE_READING_FILE, _MISSED_EDITS_FILE, _TREE_PANES_FILE, _OPEN_NODES_FILE, _SIBLING_DRAG_FILE, _NODE_ADD_VIEW_FILE, _NODE_GRAPH_VIEWS_FILE, _NODE_EDITS_FILE, _NODE_GRAPH_VIEW_FILE, _NODE_REMOVE_VIEW_FILE, _NODE_NAME_VIEW_FILE, _ROOT_READING_FILE, _ROOT_EDITS_FILE, _ROOT_SHOWN_WHOLE_FILE, _ROOT_NODES_FILE, _SESSION_GRAPH_READS_FILE, _GRAPH_CHANGES_FOLLOWED_FILE, _CHOSEN_NODES_FILE, _NODE_RULES_FILE, _TREE_READ_SHOWN_FILE)})
            if _SESSION_CLASS in peers:
                named[_SELECTION_FOLLOWED_FILE] = self._template(_SELECTION_FOLLOWED_FILE)
        named.update(self._practice_kinds(peers))
        for practice, folder in self._practice_folders(peers).items():
            kept = self._kept_view_parts(practice, folder)
            named[practice_base_view_file(practice)] = self._practice_base_view(practice, kept)
            if kept is None:
                named[f"{_PRACTICES}/{practice}/{practice_view_parts_file(practice)}"] = self._practice_view_parts(practice)
        if _FIX_SENDING_CLASS in peers and _FAILURE_FIX_CLASS in peers:
            named[_PAGE_FAILURES_FILE] = self._page_failures(peers[_FIX_SENDING_CLASS], peers[_FAILURE_FIX_CLASS])
        if _WINDOWS_CLASS in peers:
            named[_WINDOW_SYNC_FILE] = self._template(_WINDOW_SYNC_FILE)
            named[_WINDOW_SYNC_BAR_FILE] = self._template(_WINDOW_SYNC_BAR_FILE)
            named[_WINDOW_SYNC_BAR_STYLE_FILE] = self._style_template(_WINDOW_SYNC_BAR_STYLE_FILE)
        named[_REPEATABLE_ROUTES_FILE] = self._repeatable_routes(peers)
        placed = {places.place(name): text if places.is_in_web_package(name) else places.imports_rewritten(name, text) for name, text in named.items()}
        return [self._written(path, text) for path, text in placed.items() if path is not None]

    def _repeatable_routes(self, peers: dict[str, TypeScriptToolset]) -> str:
        """The route of every operation of every toolset written whose call can be made again with the same outcome,
        such as a node's show, which a page sends once more when a cdd server restart left it unanswered, and the route
        of every operation held open until there is news, which a page holds on its one socket (*HeldCallsChannel*)."""
        routes = sorted({route for peer in peers.values() for route in peer.repeatable_routes})
        held = sorted({route for peer in peers.values() for route in peer.held_routes})
        return "\n".join([
            "// Generated by cdd from the @idempotent and @waits_for_news operations of every toolset. Change the Python and install again.",
            "// The route of every operation whose call can be made again with the same outcome, such as a read: a page sends",
            "// one that got no answer once more, as a browser does a GET, since a cdd server restart may have cut it off. A :name",
            "// stands for one part of the path, such as the file a node is in.",
            "export const REPEATABLE_ROUTES: readonly string[] = [",
            *[f"  '{route}'," for route in routes],
            "]",
            "",
            "// The route of every operation held open until there is news, such as the session's graph changes: a page holds",
            "// each on its one socket, so held calls take none of the connections a browser keeps to the page's server.",
            "export const HELD_ROUTES: readonly string[] = [",
            *[f"  '{route}'," for route in held],
            "]",
            "",
        ])

    def _practice_kinds(self, peers: dict[str, TypeScriptToolset]) -> dict[str, str]:
        """Each practice's list of the kinds of its node classes, which a page registers to draw and edit its nodes,
        and of their routes, which a server mounts to serve them, so no practice and no app keeps a hand-written list."""
        by_practice: dict[str, list[TypeScriptToolset]] = {}
        for peer in peers.values():
            if peer.node_kind is not None and peer.node_kind.practice:
                by_practice.setdefault(peer.node_kind.practice, []).append(peer)
        kinds = {f"{_PRACTICES}/{practice}/{Name(practice).kebab}-node-kinds.tsx": self._kinds_of(practice, each) for practice, each in by_practice.items()}
        routes = {f"{_PRACTICES}/{practice}/{Name(practice).kebab}-node-routes.ts": self._routes_of(practice, each) for practice, each in by_practice.items()}
        return {**kinds, **routes}

    def _routes_of(self, practice: str, peers: list[TypeScriptToolset]) -> str:
        """The routes of every node class of practice, which the practice's web package hands a server."""
        name = f"{_PRACTICES}/{practice}/{Name(practice).kebab}-node-routes.ts"
        ordered = sorted(peers, key=lambda peer: peer.slug)
        lines = [
            _NOTE.format(source=f"the node classes of the {practice} practice"),
            f"import type {{ CddRoute }} from '{self._places.imported(name, _SHARED_FILE)}'",
            *[f"import {{ {peer.routes_name} }} from '{self._places.imported(name, peer.file_path)}'" for peer in ordered],
            "",
            f"// The routes of every node class of the {practice.replace('_', ' ')} practice, which a server mounts to serve its nodes.",
            f"export const {practice.upper()}_NODE_ROUTES: CddRoute[] = [{', '.join(f'...{peer.routes_name}' for peer in ordered)}]",
        ]
        return "\n".join(lines) + "\n"

    def _practice_folders(self, peers: dict[str, TypeScriptToolset]) -> dict[str, Path | None]:
        """Each practice one of whose node classes is written, with the folder of its source the practice keeps its web
        package in, the folder of that name holding the node class; none when no such folder holds it."""
        folders: dict[str, Path | None] = {}
        for peer in sorted(peers.values(), key=lambda each: each.node_kind.practice if each.node_kind else ""):
            practice = peer.node_kind.practice if peer.node_kind is not None else ""
            if practice and folders.get(practice) is None:
                source = Path(peer.toolset.install_folder)
                folders[practice] = next((folder for folder in (source, *source.parents) if folder.name == practice), None)
        return dict(sorted(folders.items()))

    def _kept_view_parts(self, practice: str, folder: Path | None) -> Path | None:
        """The parts of the base node view the practice keeps by hand in its web package, the one sub-type of the
        generated base view every app's presentation builds on; none when it keeps none."""
        kept = folder / WEB_PACKAGE / practice_view_parts_file(practice) if folder is not None else None
        return kept if kept is not None and kept.is_file() else None

    def _practice_view_parts(self, practice: str) -> str:
        """The parts of the base node view a practice that keeps none of its own sets: none, so the base node view draws
        the practice's nodes as it draws every node."""
        name = f"{_PRACTICES}/{practice}/{practice_view_parts_file(practice)}"
        lines = [
            _NOTE.format(source=f"the installer, since the {practice} practice keeps no {WEB_PACKAGE}/{practice_view_parts_file(practice)}"),
            f"import type {{ NodeViewParts }} from '{self._places.imported(name, _NODE_VIEW_FILE)}'",
            "",
            f"// What the {practice.replace('_', ' ')} practice draws differently from the base node view: nothing, so its nodes are drawn as every node is.",
            f"export const {practice_view_parts(practice)}: NodeViewParts = {{}}",
        ]
        return "\n".join(lines) + "\n"

    def _practice_base_view(self, practice: str, kept: Path | None) -> str:
        """A practice's generated base view, which every node view of the practice is built on and which builds on the
        base node view, so what every node of one practice shares is drawn once. It sets the parts the practice keeps
        in its web package, kept, which sits above the generated folder, else the ones written beside it."""
        name = practice_base_view_file(practice)
        parts = practice_view_parts_file(practice).removesuffix(".tsx")
        lines = [
            _NOTE.format(source=f"the node classes of the {practice} practice"),
            _JSX_PRAGMA,
            "import type { ReactNode } from 'react'",
            "",
            f"import {{ {_NODE_VIEW}, type PracticeNodeViewProps }} from '{self._places.imported(name, _NODE_VIEW_FILE)}'",
            f"import {{ {practice_view_parts(practice)} }} from '{'..' if kept is not None else '.'}/{parts}'",
            "",
            f"// The base view every node view of the {practice.replace('_', ' ')} practice is built on: the base node view, drawn as the practice's,",
            "// with the parts the practice sets in place of the base's own, which the parts a view hands it replace in turn.",
            f"export function {practice_base_view(practice)}(props: PracticeNodeViewProps): ReactNode {{",
            f"  return <{_NODE_VIEW} {{...props}} parts={{{{ ...{practice_view_parts(practice)}, ...props.parts }}}} practice=\"{practice}\" />",
            "}",
        ]
        return "\n".join(lines) + "\n"

    def _kinds_of(self, practice: str, peers: list[TypeScriptToolset]) -> str:
        name = f"{_PRACTICES}/{practice}/{Name(practice).kebab}-node-kinds.tsx"
        ordered = sorted(peers, key=lambda peer: peer.node_kind.name)
        lines = [
            _NOTE.format(source=f"the node classes of the {practice} practice"),
            f"import type {{ NodeKind }} from '{self._places.imported(name, _NODE_KINDS_FILE)}'",
            *[f"import {{ {peer.node_kind.name} }} from '{self._places.imported(name, peer.views_file_path)}'" for peer in ordered],
            "",
            f"// The kinds of node of the {practice.replace('_', ' ')} practice, which a page registers to draw and edit each of its nodes.",
            f"export const {practice.upper()}_NODE_KINDS: NodeKind[] = [{', '.join(peer.node_kind.name for peer in ordered)}]",
        ]
        return "\n".join(lines) + "\n"

    def _page_failures(self, fix_sending: TypeScriptToolset, failure_fix: TypeScriptToolset) -> str:
        """The shared page failures, importing the fix sending's client and the failure fix's from wherever their
        toolsets were installed."""
        template = self._template(_PAGE_FAILURES_FILE).replace("__FIX_SENDING__", f"./{fix_sending.file_path.with_suffix('').as_posix()}")
        return template.replace("__FAILURE_FIX__", f"./{failure_fix.file_path.with_suffix('').as_posix()}")

    def _file_views(self, file_manager: TypeScriptToolset) -> str:
        """The shared file views, importing the file manager's client from wherever its toolset was installed."""
        path = f"./{file_manager.file_path.with_suffix('').as_posix()}"
        return self._template(_FILES_FILE).replace("__FILE_MANAGER__", path)

    def _connection(self) -> str:
        """The connection starts cdd from this checkout with the Python running this install. Each is named from Node's
        home folder when it lies under the person's, as the cdd runtime under ``~/.cdd`` does, so a project that
        commits the connection reads the same on every machine it is installed on."""
        source_root = self.repo or Path.cwd().resolve()
        text = self._template(_CONNECTION_FILE)
        return text.replace("__SOURCE_ROOT__", HomePath(source_root).typescript).replace("__PYTHON__", HomePath(Path(sys.executable)).typescript)

    def _template(self, file_name: str) -> str:
        note = _NOTE.format(source="the installer")
        return f"{note}\n{(_TEMPLATES / file_name).read_text(encoding='utf-8')}"

    def _style_template(self, file_name: str) -> str:
        """A style sheet the templates hold, written as it is, under a note in a style sheet's own comment."""
        note = _STYLE_NOTE.format(source="the installer")
        return f"{note}\n{(_TEMPLATES / file_name).read_text(encoding='utf-8')}"

    def _refuse_shared_names(self) -> None:
        seen: dict[str, type] = {}
        for toolset in self._recorded:
            kind = type(toolset)
            held = seen.setdefault(kind.__name__, kind)
            if held is not kind:
                raise ToolsetNameSharedError(held, kind)

    def _typescript_toolsets(self) -> dict[str, TypeScriptToolset]:
        self._refuse_shared_names()
        folders = {type(toolset).__name__: self.relative_folder(toolset.install_folder) for toolset in self._recorded}
        self._places = places = GeneratedPlaces(self.path / _FOLDER / _TYPESCRIPT, self._generated_folders(folders), self.web_packages_root, self._domain_files(folders))
        peers: dict[str, TypeScriptToolset] = {}
        for toolset in self._recorded:
            peers[type(toolset).__name__] = TypeScriptToolset(toolset, folders[type(toolset).__name__], peers, places)
        return peers

    def _domain_files(self, folders: Mapping[str, Path]) -> list[str]:
        """The install names of each recorded domain class's own files, its classes and its views, which go to the web
        package beside its Python package: every recorded toolset's but a practice's."""
        named = []
        for toolset in self._recorded:
            folder = PurePosixPath(folders[type(toolset).__name__].as_posix())
            if not GeneratedPlaces.practice_of(folder / "_"):
                named += [(folder / f"{toolset.slug}.ts").as_posix(), (folder / f"{toolset.slug}{_VIEWS_SUFFIX}.tsx").as_posix()]
        return named

    def _generated_folders(self, folders: Mapping[str, Path]) -> dict[str, Path]:
        """Each practice a recorded toolset is written under, with the generated folder of its web package in the
        checkout the web packages are written into; none when there is no such checkout (*web_packages_root*)."""
        root, repo = self.web_packages_root, self.repo
        if root is None or repo is None:
            return {}
        generated: dict[str, Path] = {}
        for toolset in self._recorded:
            practice = GeneratedPlaces.practice_of(PurePosixPath(folders[type(toolset).__name__].as_posix()) / "_")
            if not practice or practice in generated:
                continue
            source = Path(toolset.install_folder).resolve()
            folder = next((each for each in (source, *source.parents) if each.name == practice), None)
            if folder is not None:
                generated[practice] = root / folder.relative_to(repo.resolve()) / WEB_PACKAGE / GENERATED_FOLDER
        return generated

    def _written(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.wrote(path)
        return path
