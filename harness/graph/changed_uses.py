"""ChangedUses. Which of the files changed since a graph read them change what a rule finds in the files a check names: those
whose change uses what the named files declare, and those that declare what the named files use. A check reads these again
before it answers, and the rest after it (*WholeCheck*)."""

from __future__ import annotations

import ast
import builtins
import re
from collections import Counter, defaultdict
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, Iterator

from harness.git.git import Git, RepoConnectError
from harness.graph.graph_manifest import GraphManifest
from harness.graph.file_lines import long_path
from harness.process.texts_waiting import text_waiting

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node

_CODE_SUFFIXES = frozenset({".py", ".ts", ".tsx", ".js", ".jsx", ".mjs"})
# The edges that say which class the value a property, a parameter or an operation's answer holds.
_TYPED_BY = frozenset({"hasType", "returns"})
# The edges by which a class takes up every member another declares.
_TAKES_UP = frozenset({"baseClass", "realizes"})
# The edge that says an operation takes a parameter, whose name nothing outside the operation uses.
_TAKES = "hasParameter"
_WORD = re.compile(r"\w+")
# In a language Python cannot parse: a member after the name, or the call, it is asked of.
_MEMBER_OF = re.compile(r"(\w+)(?:\([^()]*\)|\[[^\]]*\])?[!?]?\.(\w+)")
_ASSIGNED_FROM = re.compile(r"\b(?:const|let|var)\s+(\w+)[^=\n]*=\s*([\w.]*\w)")
# What a changed line declares: at the margin, a name others use alone, such as a class; further in, a member, which a
# variable of an operation, given a value and no type, is not.
_DECLARED_ALONE = re.compile(r"^(?:(?:export|default|abstract|async|def|class|function|const|let|var|interface|type)\s+)+(\w+)(?=\s*[(:<={]|\s+(?:extends|implements)\b)|^(\w+)\s*(?::[^=\n]*)?=(?!=)", re.MULTILINE)
_MEMBER_DECLARED = re.compile(r"^\s+(?:(?:static|async|readonly|private|def|class|function|get|set)\s+)+(\w+)|^\s+self\.(\w+)\s*(?::[^=\n]*)?=(?!=)|^\s+(\w+)\??\s*:\s*\w[^\n]*$|^\s+(\w+)\([^\n]*\{$", re.MULTILINE)
_IMPORTING = re.compile(r"^\s*(?:from|import|export)\b.*$", re.MULTILINE)
# The name of what holds the operations of no class in a code file.
_OF_NO_CLASS = "_module"
# The file of a ``.context`` folder that chooses the rules' limits, which every change of concerns the files under it.
_CHOICES = "config.json"
# Stands for every member a class declares.
_EVERY_MEMBER = "*"
_GIT_SECONDS = 30.0
# The names Python gives its own functions and the members of its own objects, which any text uses for no class of the project.
_BUILT_IN_NAMES = frozenset(name for kind in (builtins, dict, list, set, str) for name in dir(kind))
# The commit a checkout is at.
_CHECKED_OUT = "HEAD"

# A member a text asks for, after the name of what it asks: ``held`` of ``whole_check`` in ``self.whole_check.held()``.
Asked = tuple[str, str]


class UsesInText:
    """What one text of a file uses: its words, and for code the members it asks for, each with the name of what it asks,
    followed through the variables of the text that hold it."""

    def __init__(self, text: str, is_code: bool) -> None:
        self.text = text
        self._is_code = is_code

    @cached_property
    def lines(self) -> Counter[str]:
        return Counter(line.rstrip() for line in self.text.splitlines())

    @cached_property
    def words(self) -> set[str]:
        return set(_WORD.findall(self.text))

    @cached_property
    def named_alone(self) -> set[str]:
        """The names it may use, or declare again, of what another file declares at its margin: in Python those it
        imports, and the public ones it asks an import for or declares at its own margin, since a word of a comment or a
        variable of its own names nothing of another file; else every word."""
        if self._python is None:
            return self.words
        aliases = [alias for node in self._parts if isinstance(node, (ast.Import, ast.ImportFrom)) for alias in node.names]
        imported = {alias.name.rsplit(".", 1)[-1] for alias in aliases}
        if "*" in imported:
            return self.words
        known_as = imported | {alias.asname for alias in aliases if alias.asname}
        own = {node.name for node in self._python.body if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_")}
        return imported | own | {member for holder, member in self.asked if holder in known_as and not member.startswith("_")}

    @cached_property
    def _python(self) -> ast.Module | None:
        """Its Python code parsed; none of a document, of another language, or of code that does not parse."""
        try:
            return ast.parse(self.text) if self._is_code else None
        except (SyntaxError, ValueError):
            return None

    @cached_property
    def _parts(self) -> list[ast.AST]:
        return list(ast.walk(self._python)) if self._python is not None else []

    @cached_property
    def declarations(self) -> dict[str, str] | None:
        """What each class, and each operation and member its code declares, is declared as, by its name, a member's after
        its class: how another file may use it. None of a text that is not Python."""
        return None if self._python is None else dict(_declared_in(self._python.body, ""))

    @cached_property
    def asked(self) -> set[Asked]:
        if not self._is_code:
            return set()
        if self._python is not None:
            return set(_AskedInPython(self._parts))
        held = defaultdict(set)
        for variable, value in _ASSIGNED_FROM.findall(self.text):
            held[variable].add(value.rsplit(".", 1)[-1])
        return {(holder, member) for asked, member in _MEMBER_OF.findall(self.text) for holder in {asked, *held[asked]}}


def _declared_in(body: list[ast.stmt], owner: str) -> Iterator[tuple[str, str]]:
    """Each name body declares, after owner, with what it is declared as: a class's bases, an operation's parameters, answer
    and decorators, and for a value its type."""
    for node in body:
        if isinstance(node, ast.ClassDef):
            yield f"{owner}{node.name}", ast.dump(ast.Tuple([*node.bases, *node.decorator_list]))
            yield from _declared_in(node.body, f"{owner}{node.name}.")
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            answer = [node.returns] if node.returns is not None else []
            yield f"{owner}{node.name}", ast.dump(node.args) + ast.dump(ast.Tuple([*answer, *node.decorator_list]))
            if owner and node.name == "__init__":
                for part in ast.walk(node):
                    for target in getattr(part, "targets", [getattr(part, "target", None)]):
                        if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name) and target.value.id == "self":
                            yield f"{owner}{target.attr}", ast.dump(part.annotation) if isinstance(part, ast.AnnAssign) else ""
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            for target in getattr(node, "targets", None) or [node.target]:
                if isinstance(target, ast.Name):
                    yield f"{owner}{target.id}", ast.dump(node.annotation) if isinstance(node, ast.AnnAssign) else ""


class _AskedInPython:
    """Each member a Python module asks for, with every name that may hold what it asks; nodes are the module's, at any
    depth."""

    def __init__(self, nodes: list[ast.AST]) -> None:
        self._nodes = nodes
        # What each variable was given, by the last name of it: ``graph`` for ``held = session.graph``.
        self._given: defaultdict[str, set[str]] = defaultdict(set)
        self._held: dict[str, set[str]] = {}
        for node in self._nodes:
            for target, value in self._assigned_by(node):
                for variable in ast.walk(target):
                    if isinstance(variable, ast.Name):
                        self._given[variable.id] |= self._last_names(value)

    def __iter__(self) -> Iterator[Asked]:
        for node in self._nodes:
            if isinstance(node, ast.Attribute):
                for name in self._last_names(node.value):
                    for holder in self._held_by(name):
                        yield holder, node.attr

    def _held_by(self, name: str) -> set[str]:
        """name, with every name what it holds was given under."""
        if name not in self._held:
            self._held[name] = self._followed(name)
        return self._held[name]

    def _followed(self, name: str) -> set[str]:
        found, left = {name}, [name]
        while left:
            for given in self._given.get(left.pop(), set()) - found:
                found.add(given)
                left.append(given)
        return found

    @staticmethod
    def _assigned_by(node: ast.AST) -> list[tuple[ast.expr, ast.expr]]:
        if isinstance(node, ast.Assign):
            return [(target, node.value) for target in node.targets]
        if isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
            return [(node.target, node.iter)]
        if isinstance(node, ast.withitem) and node.optional_vars is not None:
            return [(node.optional_vars, node.context_expr)]
        return [(node.target, node.value)] if isinstance(node, ast.NamedExpr) else []

    def _last_names(self, value: ast.expr) -> set[str]:
        """The last name of each thing value may be; of a call, what is called and what it is given, as ``sorted(nodes)``
        holds nodes."""
        if isinstance(value, ast.Attribute):
            return {value.attr}
        if isinstance(value, ast.Name):
            return {value.id}
        parts = {
            ast.Call: lambda call: [call.func, *call.args],
            ast.Subscript: lambda part: [part.value],
            ast.Starred: lambda part: [part.value],
            ast.Await: lambda part: [part.value],
            ast.NamedExpr: lambda named: [named.value],
            ast.IfExp: lambda choice: [choice.body, choice.orelse],
            ast.BoolOp: lambda choice: choice.values,
            ast.Tuple: lambda several: several.elts,
            ast.List: lambda several: several.elts,
        }.get(type(value))
        return set().union(*(self._last_names(part) for part in parts(value))) if parts else set()


class HoldersInGraph:
    """The files of the classes whose objects each property, parameter and operation's answer of a graph holds, by its name."""

    def __init__(self, graph: Graph) -> None:
        self._graph = graph

    def files_of(self, holder: str) -> set[str]:
        return self._files.get(holder, set())

    @cached_property
    def _files(self) -> dict[str, set[str]]:
        found: defaultdict[str, set[str]] = defaultdict(set)
        for practice in self._graph.practices.opened.values():
            for kind in _TYPED_BY:
                for edge in practice.reading.in_graph.edge_index.of(kind):
                    found[edge.parent.name.split("(")[0].strip()].add(edge.child.source.file if edge.child.source is not None else "")
        return found


class FileInGraph:
    """One file as it reads now, beside what the graph read of it: the text it had then, when git still tells it, what it
    declares, and the files it is linked to."""

    def __init__(self, graph: Graph, holding: HoldersInGraph, path: Path, name: str, before: str | None) -> None:
        self._holding = holding
        self.name = name
        self.path = path
        self._graph = graph
        self._is_code = path.suffix in _CODE_SUFFIXES
        self.now = UsesInText(_text_now(path), self._is_code)
        self._before = None if before is None else UsesInText(before, self._is_code)

    @property
    def is_known_as_read(self) -> bool:
        """Whether the text the graph read is known, so what changed in it is."""
        return self._before is not None

    @cached_property
    def changed_text(self) -> str:
        """The lines that came or went since the graph read it; every line when nobody knows what it read."""
        before = self._before.lines if self._before is not None else Counter()
        return "\n".join([*(before - self.now.lines), *(self.now.lines - before)])

    @cached_property
    def changed_words(self) -> set[str]:
        return set(_WORD.findall(self.changed_text))

    @cached_property
    def names_alone(self) -> set[str]:
        """The names of other files' it may use now, and those it could as the graph read it."""
        return self.now.named_alone | (self._before.named_alone if self._before is not None else set())

    @cached_property
    def asked_changed(self) -> set[Asked]:
        """The members it asks for now and did not, or did and does not now."""
        return self.now.asked ^ (self._before.asked if self._before is not None else set())

    @cached_property
    def alone_declared_now(self) -> set[str]:
        """The names its changed lines declare that another file uses with nothing before them."""
        return self._declared_by(_DECLARED_ALONE)

    @cached_property
    def members_declared_now(self) -> set[str]:
        """The members its changed lines declare."""
        return self._declared_by(_MEMBER_DECLARED)

    def _declared_by(self, declaring: re.Pattern[str]) -> set[str]:
        return {name for names in declaring.findall(self.changed_text) for name in names if name} if self._is_code else set()

    @cached_property
    def nodes(self) -> list[Node]:
        """The nodes the graph read from it."""
        found = []
        for practice in self._graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            found += [node for file in in_graph.loading.from_root([self.path]) for node in in_graph.naming_lines_of(file)]
        return found

    @cached_property
    def declared(self) -> set[str]:
        """The names of its nodes, an operation's without its parameters."""
        return {node.name.split("(")[0].strip() for node in self.nodes}

    @cached_property
    def phrases(self) -> set[str]:
        """The names of several words among them, as a story has, which a file that names one holds whole."""
        return {name for name in self.declared if len(name.split()) > 1}

    @cached_property
    def named_alone(self) -> set[str]:
        """The names among them another file uses with nothing before them: a class, or an operation of no class."""
        names = {node.name.split("(")[0].strip() for node in self.nodes if not self._is_member(node)} - {_OF_NO_CLASS}
        return names if self._is_code else {name for name in names if not name.islower()}

    @cached_property
    def modules(self) -> set[str]:
        """The modules among them a document describes, each by a word any text may hold: only an import names one."""
        return set() if self._is_code else {name for name in self.declared if name.islower()}

    @cached_property
    def imports_changed(self) -> set[str]:
        """The words of the import lines that came or went."""
        return set(_WORD.findall("\n".join(_IMPORTING.findall(self.changed_text)))) if self._is_code else set()

    @cached_property
    def holders(self) -> set[str]:
        """The names of what holds an object of a class it declares: a property, a parameter, or an operation that answers one."""
        reaching = (edge for node in self.nodes for practice in self._graph.practices.opened.values() for edge in practice.reading.in_graph.edge_index.reaching(node))
        return {edge.parent.name.split("(")[0].strip() for edge in reaching if edge.kind in _TYPED_BY}

    @cached_property
    def holders_shared(self) -> set[str]:
        """Those of ``holders`` that hold an object of another file's class too, or whose name is one of Python's own."""
        own = {node.source.file for node in self.nodes}
        return {name for name in self.holders if name in _BUILT_IN_NAMES or self._holding.files_of(name) - own}

    @cached_property
    def linked(self) -> dict[str, set[Asked]]:
        """What its nodes lead to in each file, by the file's name in the graph's key: each node's name with the class that
        declares it, or with ``*`` where its own class takes up every member it declares."""
        key = self._graph.manifest.file_key
        ends: defaultdict[Path, set[Asked]] = defaultdict(set)
        for practice in self._graph.practices.opened.values():
            in_graph = practice.reading.in_graph
            for node in self.nodes:
                for edge in in_graph.edge_index.leaving(node):
                    end = edge.child
                    if end.source is not None and end.source.file:
                        name = end.name.split("(")[0].strip()
                        ends[Path(in_graph.source_root_path or self._graph.folder, end.source.file)].add((str(end.get_fact("owner") or ""), name))
                        if edge.kind in _TAKES_UP:
                            ends[Path(in_graph.source_root_path or self._graph.folder, end.source.file)].add((name, _EVERY_MEMBER))
        return {key.name_of(file): used for file, used in ends.items()}

    def declares_anew(self, used: set[Asked]) -> bool:
        """Whether a node among used, each a name with the class that declares it, is declared otherwise here than the graph
        read it. Every change of a file whose code nobody reads by its declarations counts as one."""
        now, before = self.now.declarations, self._before.declarations if self._before is not None else None
        if now is None or before is None:
            return True
        changed = {name for name in now.keys() | before.keys() if now.get(name) != before.get(name)}
        return any(
            any(name.startswith(f"{owner}.") for name in changed) if member == _EVERY_MEMBER else (member if owner in ("", _OF_NO_CLASS) else f"{owner}.{member}") in changed
            for owner, member in used
        )

    def uses(self, other: FileInGraph) -> bool:
        """Whether this file uses what other declares in a way the graph may not know: in what changed here, or of what
        other declares only now."""
        return (
            self._names_anew(other.named_alone)
            or bool(self.imports_changed & other.modules)
            or any(phrase in self.changed_text for phrase in other.phrases)
            or other.path.name in self.changed_text
            or bool(self.now.named_alone & other.alone_declared_now)
            or (bool(self.changed_words & (other.declared | other.holders)) and bool((self.changed_words | self.now.words) & other.holders) and self._asks(self.asked_changed, other, other.declared))
            or (bool(self.now.words & other.members_declared_now) and bool(self.now.words & other.holders) and self._asks(self.now.asked, other, other.members_declared_now))
        )

    def _names_anew(self, names: set[str]) -> bool:
        """Whether a changed line holds one of names where it can be another file's."""
        held = self.changed_words & names
        return bool(held) and bool(held & self.names_alone)

    def _asks(self, asked: set[Asked], other: FileInGraph, members: set[str]) -> bool:
        """Whether one of asked asks an object of other for one of members. A name that holds objects of other classes too,
        as ``items`` does, is one of other's where this file names a class of other's or asks an object of its for it."""
        found = {holder for holder, member in asked if member in members and holder in other.holders}
        if not found - other.holders_shared:
            return bool(found) and (bool(self.names_alone & other.named_alone) or any(holder in found and asker in other.holders - other.holders_shared for asker, holder in self.now.asked))
        return True

    @staticmethod
    def _is_member(node: Node) -> bool:
        reaching = node.practice.reading.in_graph.edge_index.reaching(node)
        return any(
            edge.kind == _TAKES or (edge.display != "relationship" and edge.parent.source is not None and edge.parent.source.file == node.source.file and edge.parent.name != _OF_NO_CLASS)
            for edge in reaching
        )


class ChangedUses:
    """The files changed since graph read them, seen from the files a check names: which of them it reads again before it
    answers. What changed in a file is told from the text it had at the commit the graph was read at; of a file whose text
    then nobody knows, as one written and not committed, every line counts as changed, so it is read rather than left."""

    def __init__(self, graph: Graph, named: Iterable[Path]) -> None:
        self._graph = graph
        self._manifest: GraphManifest = graph.manifest
        self._named = [Path(path) for path in named]
        self._holding = HoldersInGraph(graph)

    def bearing_on_named(self, changed: list[str]) -> list[str]:
        """Those of changed, each by its name in the graph's key, that are named, use what a named file declares, or
        declare what one uses."""
        key, project = self._manifest.file_key, self._manifest.project
        names = {key.name_of(path) for path in self._named}
        before = self._as_read(changed)
        named = [FileInGraph(self._graph, self._holding, project / name, name, before.get(name, "" if name not in key.names else None) if name in changed else _text_now(project / name)) for name in sorted(names)]
        found = []
        for name in changed:
            file = FileInGraph(self._graph, self._holding, project / name, name, before.get(name, "" if name not in key.names else None))
            if name in names or any(self._bears_on(file, each) for each in named):
                found.append(name)
        return found

    def _bears_on(self, changed: FileInGraph, named: FileInGraph) -> bool:
        return (
            (changed.name in named.linked and changed.declares_anew(named.linked[changed.name]))
            or changed.uses(named)
            or named.uses(changed)
            or (not changed.is_known_as_read and named.name in changed.linked)
            or ((changed.path.name == _CHOICES or self._came_or_went(changed)) and self._is_document_of(changed, named))
        )

    def _came_or_went(self, changed: FileInGraph) -> bool:
        return changed.name not in self._manifest.file_key.names or not changed.path.is_file()

    @staticmethod
    def _is_document_of(changed: FileInGraph, named: FileInGraph) -> bool:
        """Whether changed is in the ``.context`` folder of the named file's folder, or of one above it, whose
        rules look for it there, as for a module's card."""
        home = changed.path.parent
        return home.name == ".context" and home.parent in named.path.parents

    def _as_read(self, changed: list[str]) -> dict[str, str]:
        """The text of each of changed as the graph read it, where the commit it was read at holds that text, or, for a
        file read before it was committed, the commit the checkout is at now."""
        key, commit = self._manifest.file_key, self._manifest.git_key.commit
        kept = [name for name in changed if name in key.names and not Path(name).is_absolute()]
        if not commit or not kept:
            return {}
        found: dict[str, str] = {}
        for at in (commit, _CHECKED_OUT):
            left = [name for name in kept if name not in found]
            found |= {name: text for name, text in (_texts_at(self._manifest.project, at, left) if left else {}).items() if key.kept_text(name, text)}
        return found


def _text_now(path: Path) -> str:
    """The text of the file at path, or that it waits to be written with; none for one that is gone."""
    waiting = text_waiting(path)
    if waiting is not None:
        return waiting
    return long_path(path).read_text(encoding="utf-8", errors="replace") if long_path(path).is_file() else ""


def _texts_at(project: Path, commit: str, names: list[str]) -> dict[str, str]:
    """The text of each of names, files from project that changed since, at commit: the lines a whole comparison with
    commit leaves and takes out. One git command answers for them all, where asking for each took 4 s for 150 files."""
    try:
        compared = Git(project).run("-c", "core.quotepath=false", "diff", "--no-color", "--no-ext-diff", "--no-renames", "--relative", "--unified=1000000000", commit, "--", *names, timeout=_GIT_SECONDS)
    except (RepoConnectError, UnicodeDecodeError):
        return {}
    texts: dict[str, str] = {}
    for part in re.split(r"^diff --git ", f"\n{compared}", flags=re.MULTILINE)[1:]:
        head, _, body = part.partition("\n@@ ")
        named = re.search(r"^--- a/(.*)$", head, re.MULTILINE)
        if named is not None:
            lines = body.split("\n")[1:]
            texts[named[1].rstrip("\t")] = "".join(f"{line[1:]}\n" for line in lines if line[:1] in (" ", "-"))
    return texts
