"""NamesLeft, NameElsewhere, ImportsLeft, TextOfCode. Where a name a rename took away is still written once the rename is made: every code file, under
any ending, and every markdown document that names the class or its module is searched for the name as a whole word, and
each line neither written nor known to mean another class is told with the answer, so a way of naming a class or a
member that no rename knows is at least looked at. The files that write a member's name as text and never name the class,
such as one that asks for a fact by it, are told together (card e8ba6f4fecb3)."""

from __future__ import annotations

import ast
import io
import re
import tokenize
from functools import cached_property
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Callable, Iterable, Iterator, NamedTuple

from cdd_guidance.practices.source_code import ClassReference, ImportRoots, ScriptImports, configs_not_read, module_name
from harness.graph.skipped_folders import CONTEXT_FOLDER, WALKS, scanned_files

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex

_SCRIPTS = frozenset({".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs"})
# The files that hold code of a class, whether a read of the graph reads them or not.
_CODE = _SCRIPTS | {".py", ".pyi", ".vue", ".svelte", ".astro", ".html", ".ipynb", ".java", ".cs", ".kt", ".go", ".rb", ".php", ".swift"}
# The files of data that may name a class or a member by its text, such as a field of an answer kept in a file; what a
# program locks its packages to is none.
_DATA = frozenset({".json", ".yaml", ".yml", ".toml"})
_LOCKED = re.compile(r"(?:-lock|\.lock)\.\w+$")
_PYTHON = frozenset({".py", ".pyi"})
# The most lines named in one file, and the most files named, so the answer of a common name stays short to read.
_MOST_LINES = 12
_MOST_FILES = 40
_LONGEST_LINE = 120
# The same of the files that never name the class, by whether the name is one no sentence writes by chance.
_MOST_ELSEWHERE = {True: 60, False: 12}
_MOST_LINES_ELSEWHERE = 3
_HEADING = re.compile(r"#+\s+[*`]*(?P<name>[\w$]*)")
_LISTED = r"\s*(?:[-*]\s+)?[+#~-]?\s*(?:\{{\w+\}}\s*)?(?:<<[^>]*>>\s*)?[*`]*{name}[*`]*\s*(?:\(|:|$)"
_DECLARES_TYPE = re.compile(r"\b(?:class|interface|enum|struct|record|type)\s+(?P<name>[\w$]+)[^{};]*\{")
_STATED = re.compile(r"\s*(?:from\b.*\bimport\b|import\b|export\b[^=(]*\bfrom\b)")
_LOCAL = re.compile(r"\b(?:const|let|var|function|def|class|interface|type|enum)\s+$")
_OPENING, _CLOSING = "([{", ")]}"


class Mention(NamedTuple):
    """A line that writes the name, counted from 1: as code does (``is_code``), or as a word of a sentence."""

    line: int
    is_code: bool


class NamesLeft:
    """The lines still naming old, the class called owners[0] or the member of it and of each other of owners, the
    classes that override or inherit it, once a rename is made. Made before the rename, while the code and the cards say
    what they mean by the name: settled are the lines, by file, that name another class's, or that the answer tells
    already."""

    def __init__(self, references: "ClassReferences", old: str, owners: Iterable[str], settled: dict[Path, set[int]], code_index: "CodeIndex | None" = None) -> None:
        self._references = references
        # The classes and members of the code: those read to find the callers, else those the graph holds.
        self._code_index = code_index or references.code_index
        self._old = old
        self._owners = list(dict.fromkeys(owners))
        self._is_class = old == self._owners[0]
        self._settled = settled
        self._own_files = [references.file_at(place.file) for place in references.code_places.values()]
        self._word = re.compile(rf"(?<![\w$]){re.escape(old)}(?![\w$])")
        # A name no sentence writes by chance, such as `_title_words` or `titleWords`.
        self._is_no_word = re.search(r"_|[a-z\d][A-Z]|\d", old) is not None
        self._named = re.compile(rf"(?<![\w$])(?:{'|'.join(map(re.escape, self._owners))})(?![\w$])")
        self._own_names = [PurePosixPath(references.relative(file)) for file in self._own_files]
        # The files that import the class, as the rename of a member found them already; a rename of the class writes
        # each, so those it changed say the same.
        self._meaning = {*self._own_files} if self._is_class else references.files_meaning(self._owners[0], {})
        self._searched = [path for path in self._files() if old in references.text_of(path) and self._word.search(references.text_of(path))]
        # The files that import another class of the name: after the rename no file passes this one on as old any more.
        self._of_another = {path for path in self._searched if references.imports_another(path, old)} if self._is_class else set()
        self._unread_configs = self._configs_unread()

    def settle(self, settled: dict[Path, set[int]]) -> None:
        """Take the lines of settled, by file, for those that name another class's too."""
        for path, lines in settled.items():
            self._settled.setdefault(path, set()).update(lines)

    def told(self, answered: Iterable[str]) -> list[str]:
        """Each file that still writes the name, with its lines and the first of them, `desk/use.py lines 4, 9:
        getattr(line, "total")`, but for the lines answered tells already; then the files where it is a word of a
        sentence alone, and those that never name the class (*NameElsewhere*); and, first, each config no import could be
        followed through."""
        already = self._lines_in(answered)
        found: list[tuple[str, list[int], str]] = []
        worded: list[str] = []
        for path in self._searched:
            if not self._is_class and not self._is_about(path):
                continue
            lines = self._references.document_lines(path)
            if self._is_class and path.suffix in _CODE and "".join(lines).replace("\r\n", "\n") != self._references.text_of(path):
                self._meaning.add(path)
            if self._is_class and not self._is_about(path):
                continue
            relative = self._references.relative(path)
            mentions = [each for each in self._mentions(path, lines) if each.line not in already.get(relative, ())]
            if code := sorted({each.line for each in mentions if each.is_code}):
                found.append((relative, code, lines[code[0] - 1].strip()))
            if words := sorted({each.line for each in mentions} - set(code)):
                worded.append(_lines_named(relative, words))
        elsewhere = NameElsewhere(self._old, self._is_no_word, {file.suffix for file in self._own_files}).told(self._elsewhere, self._references)
        told = [f"{_lines_named(file, lines)}: {text[:_LONGEST_LINE]}" for file, lines, text in found[:_MOST_FILES]]
        if rest := found[_MOST_FILES:]:
            told.append(f"and {sum(len(lines) for _file, lines, _text in rest)} more lines, in {len(rest)} files")
        if worded:
            more = f", and {len(worded) - _MOST_LINES} more files" if len(worded) > _MOST_LINES else ""
            told.append(f'the word "{self._old}" in a sentence: {"; ".join(worded[:_MOST_LINES])}{more}')
        if elsewhere:
            told.append(f'"{self._old}" in files that never name {self._owners[0]}: {elsewhere}')
        return [*self._unread_configs, *told]

    ## the files searched

    def _files(self) -> list[Path]:
        root = self._references.root
        with WALKS.walked_once():
            data = [path for path in scanned_files(root, set(_DATA)) if _LOCKED.search(path.name) is None]
            return [*scanned_files(root, set(_CODE)), *data, *scanned_files(root, {".md"}, entering_context=True)]

    @property
    def _elsewhere(self) -> list[Path]:
        """The files that write a member's name and name neither its class nor its module."""
        return [] if self._is_class else [path for path in self._searched if not self._is_about(path) and self._named.search(self._references.text_of(path)) is None]

    def _is_about(self, path: Path) -> bool:
        """Whether the name, where path writes it, may be the class's: path is the class's own, imports it, or names the
        class or its module, and does not bring in another class of its name instead."""
        if path in self._meaning or path in self._settled:
            return True
        text = self._references.text_of(path)
        if path in self._of_another:
            return False
        if any(each in text for each in self._module_names) and self._module.search(text) is not None:
            return True
        if self._named.search(text) is None:
            return False
        if path.suffix == ".md":
            return not self._is_of_another(path)
        if path.suffix in _DATA:
            return True
        return not any(self._references.brings_in(path, each) for each in self._owners if each in text)

    @cached_property
    def _module_names(self) -> list[str]:
        """The words ``_module`` finds a module by, which a text without any of them names none of."""
        return [path.parent.name if path.stem in ("__init__", "index") else path.stem for path in self._own_names]

    @cached_property
    def _module(self) -> re.Pattern[str]:
        """How a file names a module the class is declared in: by its path, in dots or with strokes, or in an import."""
        named = []
        for path in self._own_names:
            parts = path.parent.parts if path.stem in ("__init__", "index") else path.with_suffix("").parts
            if len(parts) > 1:
                named.append(rf"(?<![\w$]){re.escape(parts[-2])}[./]{re.escape(parts[-1])}(?![\w$])")
            if parts:
                named.append(rf"""(?:from\s+\.+|['"]\.{{1,2}}/){re.escape(parts[-1])}(?![\w$])""")
        return re.compile("|".join(named) or r"(?!)")

    def _is_of_another(self, document: Path) -> bool:
        """Whether a document is of a module that declares another class of the name, and not this one."""
        folder = document.parent.parent if document.parent.name == CONTEXT_FOLDER else document.parent
        if any(file.is_relative_to(folder) for file in self._own_files):
            return False
        files = (node.source.file for node in self._references.classes_named(self._owners[0]) if node.source is not None)
        others = [self._references.file_at(file) for file in files]
        return any(file.is_relative_to(folder) for file in others if file not in self._own_files and file != document)

    def _configs_unread(self) -> list[str]:
        """Each config of a script's project that could not be read, so no import through its aliases was followed."""
        if not any(file.suffix in _SCRIPTS for file in self._own_files):
            return []
        folders = {path.parent: path for path in scanned_files(self._references.root, set(_SCRIPTS))}
        root = self._references.root
        unread = {Path(config).relative_to(root).as_posix() if Path(config).is_relative_to(root) else config: why for path in folders.values() for config, why in configs_not_read(path, self._references.root).items()}
        return [f"{config} could not be read, so no import through its aliases was followed: {why}" for config, why in sorted(unread.items())]

    @staticmethod
    def _lines_in(answered: Iterable[str]) -> dict[str, set[int]]:
        found: dict[str, set[int]] = {}
        for said in answered:
            if named := re.match(r"(?P<file>.+?) line (?P<line>\d+): ", said):
                found.setdefault(named["file"], set()).add(int(named["line"]))
        return found

    ## the lines of one file

    def _mentions(self, path: Path, lines: list[str]) -> Iterator[Mention]:
        if path.suffix == ".md":
            yield from self._in_document(path, lines)
        elif path.suffix in _DATA:
            yield from (_written_at(at, line, found, self._is_no_word) for at, line in enumerate(lines, 1) for found in self._word.finditer(line))
        elif self._is_class and path in self._meaning:
            # Every place such a file names the class is the class's.
            yield from (Mention(at, True) for at, line in enumerate(lines, 1) if self._word.search(line))
        else:
            yield from self._in_code(path, lines)

    def _in_code(self, path: Path, lines: list[str]) -> Iterator[Mention]:
        # A file the rename left with no word of the name, as most that named the class are, is not told apart into
        # code and words: doing so for every file the name was searched in took 0.1 s of the rename of the class with
        # the most arrows (card 80a52d31028f).
        if not any(self._word.search(line) for line in lines):
            return
        text = TextOfCode.of(path.suffix, lines)
        others = [] if self._is_class else text.others_declaring(self._old, self._owners)
        for at, line in enumerate(lines, 1):
            for found in self._word.finditer(line):
                if text.is_code(at, found.start()):
                    if self._names_in_code(text, at, found, others, at in self._settled.get(path, ())):
                        yield Mention(at, True)
                elif not any(at in span for span in others) or self._named.search(line):
                    yield _written_at(at, line, found, self._is_no_word)

    def _names_in_code(self, text: "TextOfCode", at: int, found: re.Match, others: list[range], is_settled: bool) -> bool:
        """Whether a word of code may name the class or the member, and not a local, or another class's member, as the
        line of one is_settled to reach does."""
        line = text.lines[at - 1]
        before, after = line[: found.start()], line[found.end() :]
        if self._is_class:
            return _LOCAL.search(before) is None
        if _STATED.match(line) or _LOCAL.search(before):
            return False
        if before.rstrip().endswith("."):
            return not is_settled
        if any(at in span for span in others) and re.match(r"\s*[?!]?\s*[(:=;]", after) and not before.strip(" \t@#"):
            return False
        return text.is_key(at, found.start(), found.end(), self._is_of_another_call)

    def _is_of_another_call(self, called: str) -> bool:
        """Whether called, what an argument is handed to by name, is a class or an operation of the code that is none
        of owners."""
        if called in self._owners or not called:
            return False
        index = self._code_index
        return index is not None and bool(index.classes_named(called) or index.members_named(called))

    def _in_document(self, path: Path, lines: list[str]) -> Iterator[Mention]:
        is_its_own = any(file.is_relative_to(path.parent.parent) for file in self._own_files) and path.parent.name == CONTEXT_FOLDER
        listed = re.compile(_LISTED.format(name=re.escape(self._old)))
        declaring, others = self._cards_declaring(lines, listed)
        section = 0
        for at, line in enumerate(lines, 1):
            headed = _HEADING.match(line)
            if headed is not None:
                section = at
            if at in self._settled.get(path, ()):
                continue
            for found in self._word.finditer(line):
                mention = _written_at(at, line, found, self._is_no_word)
                if self._is_class:
                    yield Mention(at, True) if is_its_own else mention
                elif section in others:
                    if section not in declaring and self._named.search(line):
                        yield mention
                elif listed.match(line) and section and lines[section - 1].lstrip("# *`").startswith(tuple(self._owners)):
                    yield Mention(at, True)
                else:
                    yield mention

    def _cards_declaring(self, lines: list[str], listed: re.Pattern[str]) -> tuple[set[int], set[int]]:
        """The sections, by the line of their heading, that list a member of the name, and those of them, and of no
        owner, that are another class's."""
        section, name, declaring, others = 0, "", set(), set()
        for at, line in enumerate(lines, 1):
            if headed := _HEADING.match(line):
                section, name = at, headed["name"]
            elif section and line.lstrip()[:1] in ("+", "-", "#", "~") and listed.match(line):
                declaring.add(section)
                if name not in self._owners:
                    others.add(section)
        return declaring, others


class NameElsewhere:
    """The files that write old, a member's name before its rename, and name neither its class nor its module: one that
    asks for a fact, a tool or a field by its text may mean the member, and nothing in the file says so. A name no
    sentence writes by chance (is_no_word) is told wherever such a file writes it but in code of the class's own
    languages, declared the suffixes of the files that declare it, whose calls the rename looked at one by one; any
    other name only where it is a whole text, or the end of one, `"total"`, `"line.total"`."""

    def __init__(self, old: str, is_no_word: bool, declared: set[str]) -> None:
        self._old = old
        self._is_no_word = is_no_word
        self._own = frozenset().union(*({*group, suffix} for suffix in declared for group in (_PYTHON, _SCRIPTS, {suffix}) if suffix in group))
        word = rf"(?<![\w$]){re.escape(old)}(?![\w$])"
        as_text = rf"""(?<=["'`]){re.escape(old)}(?=["'`])|(?<=[\w)\]]\.){re.escape(old)}(?=["'`])"""
        self._written = re.compile(word if is_no_word else as_text)
        self._field = re.compile(rf"^\s*(?:-\s+)?{re.escape(old)}\s*[:=]", re.MULTILINE)

    def told(self, files: Iterable[Path], references: "ClassReferences") -> str:
        """Those of files with their lines, `c/get.py line 2; web/tool.ts line 9`, the first of many; empty for none."""
        most, named, waiting = _MOST_ELSEWHERE[self._is_no_word], [], [path for path in files if self._may_write(path, references.text_of(path))]
        while waiting and len(named) < most:
            path = waiting.pop(0)
            if lines := self._lines_of(path, references.document_lines(path)):
                named.append(_lines_named(references.relative(path), lines, _MOST_LINES_ELSEWHERE))
        return "; ".join([*named, *([f"and {len(waiting)} more files"] if waiting else [])])

    def _may_write(self, path: Path, text: str) -> bool:
        return self._written.search(text) is not None or path.suffix in _DATA and self._field.search(text) is not None

    def _lines_of(self, path: Path, lines: list[str]) -> list[int]:
        """The lines of the file at path that write the name so, but for those of a class there with a member of it."""
        if path.suffix not in _CODE:
            return [at for at, line in enumerate(lines, 1) if self._may_write(path, line)]
        text = TextOfCode.of(path.suffix, lines)
        others = text.others_declaring(self._old, [])
        found = ((at, each) for at, line in enumerate(lines, 1) for each in self._written.finditer(line) if not any(at in span for span in others))
        return sorted({at for at, each in found if path.suffix not in self._own or not text.is_code(at, each.start())})


class ImportsLeft:
    """The lines that still take the class called name from source, the file it was declared in, once it is moved to
    another (``ooad-class.move_to``): an import no search followed to that file, and a path through its module in a string
    or a document, `"shop.ledger.Ledger"`. Made before the move, while an import of source still leads there."""

    def __init__(self, references: "ClassReferences", name: str, source: str) -> None:
        self._references = references
        self._name = name
        self._source = source
        self._module = module_name(source)
        parts = [*PurePosixPath(source).parent.parts, *([] if PurePosixPath(source).stem in ("__init__", "index") else [self._module])]
        paths = "|".join(re.escape(".".join(parts[at:])) for at in range(len(parts))) or r"(?!)"
        self._path = re.compile(rf"(?<![\w$.])(?:{paths})\.{re.escape(name)}(?![\w$])")
        self._importing = [path for path in self._files({*_CODE}) if any(self._is_of_source(each, references.relative(path)) for each in self._made_in(path, references.text_of(path)))]

    def told(self, target: str) -> list[str]:
        """Each file with such lines once the class is in target, and the first of them, `tools/use.py line 3: from ledger
        import Ledger`."""
        found = []
        for path in self._files({*_CODE, ".md"}):
            lines = self._references.document_lines(path)
            named = {at for at, line in enumerate(lines, 1) if self._path.search(line)}
            if path in self._importing:
                named.update(self._still_importing(path, "".join(lines), target))
            if at := sorted(named):
                found.append(f"{_lines_named(self._references.relative(path), at)}: {lines[at[0] - 1].strip()[:_LONGEST_LINE]}")
        return [*found[:_MOST_FILES], *([f"and {len(found) - _MOST_FILES} more files"] if len(found) > _MOST_FILES else [])]

    def _files(self, suffixes: set[str]) -> list[Path]:
        """Each file of the project with one of suffixes that writes both names, as it stood before the move."""
        root = self._references.root
        with WALKS.walked_once():
            files = [*scanned_files(root, suffixes - {".md"}), *(scanned_files(root, {".md"}, entering_context=True) if ".md" in suffixes else [])]
        return [path for path in files if path.is_file() and all(each in self._references.text_of(path) for each in (self._name, self._module))]

    def _made_in(self, path: Path, text: str) -> list[ClassReference]:
        """The imports of the class from a module called as source's that path's text makes."""
        return [each for each in ScriptImports(text).class_references(path, self._references.root) if each.name == self._name and module_name(f"{each.source}.py") == self._module]

    def _still_importing(self, path: Path, text: str, target: str) -> list[int]:
        """The lines on which path, as the move left it, imports the class from such a module other than target's."""
        relative, roots = self._references.relative(path), ImportRoots(self._references.root)
        is_left = any(target not in roots.files_of(each, relative) for each in self._made_in(path, text))
        return ScriptImports(text).lines_importing(self._name, path) if is_left else []

    def _is_of_source(self, reference: ClassReference, importer: str) -> bool:
        """Whether reference leads to the file the class left, or to no file of the project."""
        files = self._references.import_roots.files_of(reference, importer)
        return self._source in files or not any(self._references.file_at(each).is_file() for each in files)


class TextOfCode:
    """The lines of one code file told apart: where a place is code, and where a string or a comment; what brackets a
    name stands in; and the classes the file declares. Read from the text alone, so a file the graph has not read, or
    one no read takes, says the same."""

    def __init__(self, lines: list[str], code: list[str]) -> None:
        self.lines = lines
        # The lines with every string and comment blanked, each character that is left in its place.
        self._code = code

    @classmethod
    def of(cls, suffix: str, lines: list[str]) -> "TextOfCode":
        if suffix in (".py", ".pyi"):
            return PythonText(lines, _python_code(lines))
        if suffix in _SCRIPTS:
            from cdd_guidance.practices.clean_engineering.model.code_names import CodeNames

            return cls(lines, CodeNames(lines, f"script{suffix}", Path()).code.splitlines(keepends=True))
        return cls(lines, lines)

    def is_code(self, at: int, column: int) -> bool:
        return column < len(self._code[at - 1]) and self._code[at - 1][column] == self.lines[at - 1][column]

    def is_key(self, at: int, start: int, end: int, is_of_another: "Callable[[str], bool]") -> bool:
        """Whether the name at that place is the key of an object, a name taken out of one, or an attribute of an
        element, any of which may be a member's; a name alone is a local's."""
        opened, _called = self._opened_before(at, start)
        before, after = self._code[at - 1][:start], self._code[at - 1][end:]
        if re.match(r"=[{\"']", self.lines[at - 1][end:]) and re.search(r"<[\w.]+\b[^<>]*$|^\s*$", before):
            return True
        return opened == "{" and re.match(r"\s*(?:[:,}=]|$)", after) is not None and re.search(r"(?:[{,]|^)\s*$", before) is not None

    def _opened_before(self, at: int, column: int) -> tuple[str, str]:
        """The bracket the place stands in, and the name written before it; none outside every bracket."""
        depth = 0
        for line in range(at, max(0, at - 60), -1):
            text = self._code[line - 1][:column] if line == at else self._code[line - 1]
            for place in range(len(text) - 1, -1, -1):
                if text[place] in _CLOSING:
                    depth += 1
                elif text[place] in _OPENING:
                    if not depth:
                        named = re.search(r"([\w$]+)\s*$", text[:place])
                        return text[place], named.group(1) if named else ""
                    depth -= 1
        return "", ""

    def others_declaring(self, name: str, owners: list[str]) -> list[range]:
        """The lines of each class the file declares, none of owners, that declares a member called name."""
        text = "".join(self._code)
        member = re.compile(rf"(?:^|[;{{])\s*(?:(?!(?:const|let|var|return|case)\b)[\w@]+\s+)*#?{re.escape(name)}\s*[?!]?\s*[(:=;<]", re.MULTILINE)
        found = []
        for declared in _DECLARES_TYPE.finditer(text):
            end = _closed_at(text, declared.end() - 1)
            if declared["name"] not in owners and member.search(text, declared.end() - 1, end):
                found.append(range(text.count("\n", 0, declared.start()) + 1, text.count("\n", 0, end) + 2))
        return found


class PythonText(TextOfCode):
    """The lines of a Python file told apart."""

    def is_key(self, at: int, start: int, end: int, is_of_another: "Callable[[str], bool]") -> bool:
        """Whether the name is that of an argument, `price=3`, handed to what may be the class's."""
        if not re.match(r"\s*=(?!=)", self._code[at - 1][end:]):
            return False
        opened, called = self._opened_before(at, start)
        return opened == "(" and not self._is_signature(at, start) and not is_of_another(called)

    def _is_signature(self, at: int, column: int) -> bool:
        """Whether the place is among the parameters of a `def` or a `lambda`."""
        depth = 0
        for line in range(at, max(0, at - 60), -1):
            text = self._code[line - 1][:column] if line == at else self._code[line - 1]
            for place in range(len(text) - 1, -1, -1):
                depth += (text[place] in _CLOSING) - (text[place] in _OPENING)
                if depth < 0:
                    return re.search(r"\bdef\s+\w+\s*(?:\[[^\]]*\])?\s*$", text[:place]) is not None
        return False

    def others_declaring(self, name: str, owners: list[str]) -> list[range]:
        text = "".join(self._code)
        if not re.search(rf"\bdef\s+{re.escape(name)}\b|(?<![\w$]){re.escape(name)}\s*(?::|=(?!=))", text):
            return []
        try:
            tree = ast.parse("".join(self.lines))
        except SyntaxError:
            return []
        classes = [node for node in _statements_in(tree) if isinstance(node, ast.ClassDef) and node.name not in owners]
        return [range(node.lineno, (node.end_lineno or node.lineno) + 1) for node in classes if any(_declares(each, name) for each in node.body)]


def _statements_in(holder: ast.AST) -> Iterator[ast.stmt]:
    """Each statement of holder's blocks, and of theirs."""
    for block in ("body", "orelse", "finalbody", "handlers"):
        for statement in getattr(holder, block, ()):
            yield statement
            yield from _statements_in(statement)


def _declares(statement: ast.stmt, name: str) -> bool:
    if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return statement.name == name or any(isinstance(node, ast.Attribute) and node.attr == name and isinstance(node.ctx, ast.Store) for node in ast.walk(statement))
    targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target] if isinstance(statement, ast.AnnAssign) else []
    return any(isinstance(target, ast.Name) and target.id == name for target in targets)


def _python_code(lines: list[str]) -> list[str]:
    """lines of Python with each string and comment blanked; the lines as they are when they cannot be read."""
    code = [list(line) for line in lines]
    try:
        for token in tokenize.generate_tokens(io.StringIO("".join(lines)).readline):
            if token.type in (tokenize.STRING, tokenize.COMMENT, tokenize.FSTRING_MIDDLE):
                for at in range(token.start[0], token.end[0] + 1):
                    first = token.start[1] if at == token.start[0] else 0
                    last = token.end[1] if at == token.end[0] else len(code[at - 1])
                    code[at - 1][first:last] = [each if each == "\n" else "\0" for each in code[at - 1][first:last]]
    except (tokenize.TokenError, SyntaxError, IndentationError):
        return lines
    return ["".join(line) for line in code]


def _closed_at(text: str, opened: int) -> int:
    """Where the brace opened at that place closes; the end of text when nothing closes it."""
    depth = 0
    for found in re.finditer(r"[{}]", text[opened:]):
        depth += 1 if found.group() == "{" else -1
        if not depth:
            return opened + found.start()
    return len(text)


def _written_at(at: int, line: str, found: re.Match, is_no_word: bool) -> Mention:
    """The mention found in a string, a comment or a document: as code writes the name, `total()`, `.total`, in
    backticks or in quotes of its own, or as a word."""
    before, after = line[: found.start()], line[found.end() :]
    is_quoted = before[-1:] in ("'", '"', "`", "*", "[") and after[:1] in ("'", '"', "`", "*", "]")
    is_ticked = before.count("`") % 2 == 1 and "`" in after
    is_reached = re.search(r"[\w\])]\.$", before) is not None or before.endswith(("#", "~")) and not before.strip("# ") == ""
    return Mention(at, is_no_word or is_quoted or is_ticked or is_reached or after.startswith("("))


def _lines_named(file: str, lines: list[int], most: int = _MOST_LINES) -> str:
    """lines of file as an answer names them, `README.md line 3`, the first most of them."""
    more = f" and {len(lines) - most} more" if len(lines) > most else ""
    return f"{file} line{'s' if len(lines) > 1 else ''} {', '.join(map(str, lines[:most]))}{more}"
