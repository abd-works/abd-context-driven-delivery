"""The code of an aggregate moved with it: a read names an aggregate, and puts it under a bounded context, by the folder
its classes are declared in, so an aggregate renamed or moved in the documents alone was read twice from then on, once
from its heading and once from the folder left behind (card 0993d1ce523d)."""

from __future__ import annotations

import ast
import posixpath
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.model import joined_module_path
from cdd_guidance.practices.clean_engineering.model.class_stereotypes import MODULE_LINE
from cdd_guidance.practices.clean_engineering.model.code_names import unclosed_bracket
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateRuleBroken
from cdd_guidance.practices.stories.model.story_folder_moved import RELATIVE_LINK, SCRIPT_SUFFIXES, links_to_moved_files, relative_imports_moved, relative_links_moved
from harness.annotations.name import Name
from harness.markdown.format import Format
from harness.process.file_swap import take_away

if TYPE_CHECKING:
    from harness.graph.graph import Graph, Node

_PYTHON = ".py"
_MARKDOWN = ".md"
# What Python keeps of the code it ran, which it makes again and no move takes along.
_KEPT_BY_PYTHON = "__pycache__"
# The comment a file of code heads an aggregate's classes with: `# === Ordering | custom · Order ===`.
_HEADED = "==="


class PackageImports:
    """The imports of one Python file as they read once the package a folder holds is moved from old to new, both
    folders by their paths from the project, and the file itself from file to now. An import under another root than the
    project's, such as `src`, is known when both folders stand under that root."""

    def __init__(self, file: str, now: str, old: str, new: str) -> None:
        self._file, self._now = file, now
        shared = [base for base in PurePosixPath(old).parents if base in PurePosixPath(new).parents and (base != PurePosixPath(old).parent or base == PurePosixPath("."))]
        # The package's name before and after the move, under each root it may be imported from.
        self._names = {_dotted(PurePosixPath(old).relative_to(base)): _dotted(PurePosixPath(new).relative_to(base)) for base in shared}

    def rewritten(self, text: str) -> str:
        """text with each import of the package, or of a module in it, naming it where it is now, and each relative
        import of a file that moved still reaching the module it reached; refused when an import names the package by
        its whole dotted name with no `as`, since every line that reads it spells that name."""
        try:
            tree = ast.parse(text)
        except SyntaxError as error:
            raise AggregateRuleBroken("moving the code", f"{self._file} is not valid Python at line {error.lineno}, so its imports cannot follow") from error
        lines = text.splitlines(keepends=True)
        for statement in sorted((each for each in ast.walk(tree) if isinstance(each, (ast.Import, ast.ImportFrom))), key=lambda each: each.lineno, reverse=True):
            if isinstance(statement, ast.Import):
                self._import_rewritten(lines, statement)
            else:
                self._from_rewritten(lines, statement)
        return "".join(lines)

    def _import_rewritten(self, lines: list[str], statement: ast.Import) -> None:
        for alias in statement.names:
            moved = self._moved(alias.name)
            if moved is None:
                continue
            if not alias.asname:
                raise AggregateRuleBroken("moving the code", f"{self._file} line {statement.lineno} imports {alias.name} by its whole name, which its other lines spell out; import the class from it first")
            at = statement.lineno - 1
            lines[at] = re.sub(rf"\b{re.escape(alias.name)}(?=\s+as\b)", moved, lines[at])

    def _from_rewritten(self, lines: list[str], statement: ast.ImportFrom) -> None:
        module, at = self._absolute(statement), statement.lineno - 1
        package = next((alias for alias in statement.names if self._moved(f"{module}.{alias.name}") is not None and self._moved(module) is None), None)
        if package is not None:
            self._package_taken_apart(lines, statement, package, module)
            return
        moved = self._moved(module)
        stays = statement.level and self._file != self._now and moved is not None
        if stays or (moved is None and not (statement.level and self._file != self._now)):
            return
        lines[at] = re.sub(r"(\bfrom\s+)[.\w]+(\s+import\b)", rf"\g<1>{moved or module}\g<2>", lines[at], count=1)

    def _package_taken_apart(self, lines: list[str], statement: ast.ImportFrom, package: ast.alias, module: str) -> None:
        """Write `from ordering import basket, other` as an import of the package where it is now, under the name the
        file reads it by, and one of the other names."""
        indent = lines[statement.lineno - 1][: statement.col_offset]
        ending = "\r\n" if lines[statement.lineno - 1].endswith("\r\n") else "\n"
        holder, _, name = self._moved(f"{module}.{package.name}").rpartition(".")
        bound = package.asname or package.name
        spelled = name if name == bound else f"{name} as {bound}"
        written = [f"{indent}from {holder} import {spelled}{ending}" if holder else f"{indent}import {spelled}{ending}"]
        kept = [f"{alias.name} as {alias.asname}" if alias.asname else alias.name for alias in statement.names if alias is not package]
        if kept:
            written.insert(0, f"{indent}from {module} import {', '.join(kept)}{ending}")
        lines[statement.lineno - 1: statement.end_lineno] = written

    def _moved(self, module: str) -> str | None:
        """What module is imported as after the move; none for one outside the package."""
        for old, new in self._names.items():
            if module == old or module.startswith(f"{old}."):
                return f"{new}{module[len(old):]}"
        return None

    def _absolute(self, statement: ast.ImportFrom) -> str:
        if not statement.level:
            return statement.module or ""
        package = PurePosixPath(self._file).parent.parts
        return ".".join([*package[: len(package) - statement.level + 1], *([statement.module] if statement.module else [])])


class AggregateCode:
    """*AggregateCode* is the code the folder of an aggregate holds, by which a read names the aggregate and finds its
    context: aggregate, a node read from its folder."""

    def __init__(self, aggregate: Node) -> None:
        self.aggregate = aggregate
        self._root = Path(aggregate.practice.reading.in_graph.source_root)

    @classmethod
    def of(cls, aggregate: Node) -> AggregateCode | None:
        """That of aggregate; none for one only a document describes."""
        code = cls(aggregate)
        return code if aggregate.source is not None and code.folder != "." and (code._root / code.folder).is_dir() else None

    @property
    def folder(self) -> str:
        """The folder, by its path from the project."""
        return PurePosixPath(self.aggregate.source.file.replace("\\", "/")).as_posix()

    @property
    def files(self) -> list[str]:
        """Each file of the folder, by its path from the project."""
        found = (path for path in (self._root / self.folder).rglob("*") if path.is_file() and _KEPT_BY_PYTHON not in path.parts)
        return sorted(path.relative_to(self._root).as_posix() for path in found)

    @property
    def code_files(self) -> list[str]:
        return [file for file in self.files if Format.from_extension(PurePosixPath(file).suffix) is not None and Format.from_extension(PurePosixPath(file).suffix).is_code]

    def folder_named(self, name: str) -> str:
        """The folder of this code once its aggregate is called name, as its language names folders: `shopping_cart` in
        Python, `shopping-cart` in TypeScript."""
        in_python = any(PurePosixPath(file).suffix == _PYTHON for file in self.code_files)
        return (PurePosixPath(self.folder).parent / (Name(name).snake if in_python else Name(name).kebab)).as_posix()

    def place_written(self, left: list[str], joined: list[str]) -> None:
        """Write joined in place of left, the labels of the aggregate's contexts and its own name, on each line of its
        code that names the place its classes are kept in; refused when the file's language could not read it then
        (*AggregateRuleBroken*)."""
        texts = self.aggregate.practice.reading.graph.file_texts
        for file in self.code_files:
            lines = texts.of(self._root / file)
            written = [placed_at(line, left, joined) for line in lines]
            if written != lines:
                unread = _unreadable_line(file, "".join(lines), "".join(written))
                if unread:
                    raise AggregateRuleBroken(f"naming its place {joined_module_path(joined)}", unread)
                texts.write(self._root / file, written)


class AggregateFolderMove:
    """*AggregateFolderMove* is the move of an aggregate's code to the folder to, by its path from the project: each file
    of its folder, every import the graph's other files write of them, and every link the graph's documents write to
    them. edit says what it is made for, as a refusal names it."""

    def __init__(self, code: AggregateCode, to: str, edit: str) -> None:
        self._code = code
        self._left = code.folder
        self._to = to
        self._edit = edit
        self._graph: Graph = code.aggregate.practice.reading.graph
        self._root = Path(code.aggregate.practice.reading.in_graph.source_root)

    def checked(self) -> AggregateFolderMove:
        """This move, once nothing refuses it before a line is written (*AggregateRuleBroken*): a folder already there,
        a file that is not text, a language whose imports no move rewrites, an import that cannot follow, or one its language could not read
        where it would lead, such as `from ordering.class.order import Order`."""
        if (self._root / self._to).exists():
            raise AggregateRuleBroken(self._edit, f"its code is in {self._code.folder}, and {self._to} is there already, so it has no folder to go to")
        for file in self._code.code_files:
            if PurePosixPath(file).suffix not in (_PYTHON, *SCRIPT_SUFFIXES):
                raise AggregateRuleBroken(self._edit, f"its code holds {file}, whose imports no move writes yet; move the folder {self._code.folder} by hand first")
        self._written, self._linking = self._files_written(), self._documents_linking()
        for file, text in self._written.items():
            if PurePosixPath(file).suffix == _PYTHON:
                unread = _unreadable_line(file, "", text)
                if unread:
                    raise AggregateRuleBroken(self._edit, unread)
        return self

    @property
    def files(self) -> list[str]:
        """Each file the move writes or takes away, by its path from the project, so an edit that fails puts it back."""
        return [*self._code.files, *self._written, *self._linking]

    @property
    def folders(self) -> list[str]:
        """The folder the code leaves and the one it goes to, by their paths from the project."""
        return [self._left, self._to]

    def made(self) -> list[str]:
        """Make the move; answer each file it wrote or took away."""
        texts, leaving = self._graph.file_texts, self._code.files
        # Worked out again, since the edit the move follows may have written the folder's own files.
        written = {**{self._there(file): file for file in leaving}, **{file: file for file in self._written if not file.startswith(f"{self._to}/")}}
        for now, file in written.items():
            lines = self._text_at(file, now).splitlines(keepends=True)
            (self._root / now).parent.mkdir(parents=True, exist_ok=True)
            texts.write(self._root / now, lines)
        texts.write_held()
        for file in leaving:
            take_away(self._root / file)
        _taken_away_when_empty(self._root / self._left)
        self._links_led_there()
        return [*leaving, *written, *self._linking]

    def _files_written(self) -> dict[str, str]:
        """The text of each file the move writes: those of the folder at their new places, and each other code file
        that imports one of them."""
        written = {self._there(file): self._text_at(file, self._there(file)) for file in self._code.files}
        for file in self._others_naming_it({_PYTHON, *SCRIPT_SUFFIXES}):
            moved = self._text_at(file, file)
            if moved != self._text_of(file):
                written[file] = moved
        return written

    def _text_at(self, file: str, now: str) -> str:
        """What file holds once at now, its imports and its links reaching what they reached."""
        text, old, new = self._text_of(file), self._left, self._to
        folders = (PurePosixPath(file).parent.as_posix(), PurePosixPath(now).parent.as_posix(), old, new)
        suffix = PurePosixPath(file).suffix
        if suffix == _PYTHON:
            return PackageImports(file, now, old, new).rewritten(text)
        if suffix in SCRIPT_SUFFIXES:
            return relative_imports_moved(text, *folders)
        return relative_links_moved(text, *folders)[0] if suffix == _MARKDOWN else text

    def _documents_linking(self) -> list[str]:
        """Each document outside the folder that links a file in it."""
        left = self._left
        return [
            file
            for file in self._others_naming_it({_MARKDOWN})
            if any(posixpath.normpath(posixpath.join(posixpath.dirname(file), link.group("target"))).startswith(f"{left}/") for link in RELATIVE_LINK.finditer(self._text_of(file)))
        ]

    def _links_led_there(self) -> None:
        """Have each document that links a file of the folder link it where it is now."""
        for file in self._linking:
            path = self._root / file
            moved, rewritten = links_to_moved_files(self._text_of(file), path.parent, self._root / self._left, self._root / self._to)
            if rewritten:
                self._graph.file_texts.write(path, moved.splitlines(keepends=True))

    def _others_naming_it(self, suffixes: set[str]) -> list[str]:
        """Each file of suffixes outside the folder, of those a whole read of the project takes, that writes the
        folder's name: a file the graph has not read yet, or holds no node of, imports the moved code too."""
        self._graph.file_texts.write_held()
        named = re.compile(rf"\b{re.escape(PurePosixPath(self._left).name)}\b".encode())
        read = {path if path.is_absolute() else self._root / path for practice in self._graph.practices.opened.values() for path in practice.reading.files_read(self._root)}
        beside = {path.relative_to(self._root).as_posix(): path for path in read if path.suffix in suffixes and path.is_relative_to(self._root) and path.is_file()}
        return sorted(file for file, path in beside.items() if not file.startswith(f"{self._left}/") and named.search(path.read_bytes()))

    def _text_of(self, file: str) -> str:
        try:
            return "".join(self._graph.file_texts.of(self._root / file))
        except UnicodeDecodeError as error:
            raise AggregateRuleBroken(self._edit, f"its code holds {file}, which is not text; move the folder {self._left} by hand first") from error

    def _there(self, file: str) -> str:
        return f"{self._to}{file[len(self._left):]}"


class CodeOfSection:
    """*CodeOfSection* is the code of each aggregate section holds, an aggregate itself or a bounded context, as an edit
    of the document renames or moves section: the lines naming the place its classes are kept in name its new one, and,
    when move is given, the aggregate's folder goes with it."""

    def __init__(self, section: Node, move: AggregateFolderMove | None = None) -> None:
        self._reading = section.practice.reading
        self._move = move
        self._held = [node for node in self._reading.in_graph.nodes("Aggregate") if node is section or node.path.startswith(f"{section.path}/")]
        self._codes = [code for node in self._held if (code := AggregateCode.of(node)) is not None]
        self._left = [self._reading.place_labels(code.aggregate) for code in self._codes]

    @property
    def files(self) -> list[str]:
        """Each file following the edit may write or take away, by its path from the project."""
        return [*(file for code in self._codes for file in code.code_files), *(self._move.files if self._move is not None else [])]

    @property
    def declaring(self) -> list[str]:
        """Each file of code that declares a building block section holds, by its path from the project."""
        edges = self._reading.in_graph.edge_index
        blocks = [block for node in self._held for block in edges.direct_children(node)]
        return sorted({edge.child.source.file.replace("\\", "/") for block in blocks for edge in edges.from_parent("isA", block)})

    @property
    def folders(self) -> list[str]:
        """The folder of each aggregate section holds, and the one a move takes it to: a read makes an aggregate's node
        from its folder, so one read again reads that too."""
        return [*(code.folder for code in self._codes), *(self._move.folders if self._move is not None else [])]

    def followed(self) -> None:
        """Have the code follow the edit the document took, then have the graph read each file this wrote again, with
        the document, as a read of them all joins them."""
        for code, left in zip(self._codes, self._left):
            joined = self._reading.place_labels(code.aggregate)
            if left and joined and left != joined:
                code.place_written(left, joined)
        written = [*dict.fromkeys([*(file for code in self._codes for file in code.code_files), *(self._move.made() if self._move is not None else [])])]
        if self._move is not None:
            # An aggregate's node is read from its folder, so a read of the files alone would keep the one it left.
            written += self._move.folders
        if written:
            graph = self._reading.graph
            graph.file_texts.write_held()
            graph.reads.refresh([str(self._reading.root / file) for file in [*written, *(held.relative for held in self._reading.domain_documents.held)]], apart=False, checks=False)


def placed_at(line: str, left: list[str], joined: list[str]) -> str:
    """line of code with joined in place of left where it names the place its classes are kept in; any other line as it
    is."""
    named = rf"({re.escape(MODULE_LINE)}|{_HEADED})(\s+){re.escape(joined_module_path(left))}(?=\s*(?:$|{_HEADED}|\"\"\"|\*/))"
    return re.sub(named, lambda found: f"{found.group(1)}{found.group(2)}{joined_module_path(joined)}", line)


def _unreadable_line(file: str, before: str, after: str) -> str:
    """What to tell of an edit that would leave file, a code file that reads before, as after, which its language could
    not read: the first line it could not; empty when it can."""
    lines, at = after.splitlines(), 0
    if PurePosixPath(file).suffix == _PYTHON:
        try:
            ast.parse(after)
        except SyntaxError as error:
            at = error.lineno or 1
    elif PurePosixPath(file).suffix in SCRIPT_SUFFIXES and not unclosed_bracket(before.splitlines()):
        at = unclosed_bracket(lines)
    return f"{file} would read `{lines[at - 1].strip()}` at line {at}, which its language cannot read; choose another name" if at else ""


def _dotted(path: PurePosixPath) -> str:
    return ".".join(path.parts)


def _taken_away_when_empty(folder: Path) -> None:
    """Take folder away once no file is left in it but what Python keeps of the code it ran."""
    if folder.is_dir() and not any(path.is_file() and _KEPT_BY_PYTHON not in path.parts for path in folder.rglob("*")):
        shutil.rmtree(folder)
