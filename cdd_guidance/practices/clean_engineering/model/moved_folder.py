"""MovedFolder. What each file of a project says once a folder of it is moved to another place: the imports, the links and
the paths that are certain to mean the folder name it where it is, and each line that still names the old place, or counts
its way out of the folder, is told with its file (card 92a30153e17a)."""

from __future__ import annotations

import posixpath
import re
from collections.abc import Iterator
from functools import cached_property
from pathlib import Path, PurePosixPath

from harness.graph.file_lines import long_path
from harness.graph.skipped_folders import CONTEXT_FOLDER
from harness.markdown.markdown import heading_anchor
from harness.markdown.relative_links import RELATIVE_LINK, relative_links_moved

from cdd_guidance.practices.clean_engineering.model.code_names import unclosed_bracket
from cdd_guidance.practices.clean_engineering.model.module_context_files import CARD_NAME, ModuleMeta
from cdd_guidance.practices.clean_engineering.model.project_texts import is_drawing
from cdd_guidance.practices.clean_engineering.model.python.package_imports import ImportCannotFollow, PackageImports
from cdd_guidance.practices.source_code.import_roots import ImportRoots
from cdd_guidance.practices.source_code.script_imports import LANGUAGE_ADAPTER_ALIAS, SCRIPT_SUFFIXES, imported_files, relative_imports_moved
from cdd_guidance.practices.source_code.script_paths import aliased, path_aliases

_PYTHON, _MARKDOWN = ".py", ".md"
# An import by the dots from the file's own package, which a move may have to write by its whole name.
_RELATIVE_IMPORT = re.compile(r"(?m)^[ \t]*from[ \t]+\.")
# The files that set a Python project up, whose strings name its packages and its folders.
_PYTHON_SETTINGS = ("pyproject.toml", "setup.cfg", "pytest.ini", "tox.ini", "mypy.ini")
# The files that set a TypeScript or JavaScript project up, whose strings name files by paths from their own folder.
_SCRIPT_SETTINGS = re.compile(r"(?:ts|js)config[\w.-]*\.json|package\.json")
_PYTHON_IMPORT = re.compile(r"(?m)^[ \t]*(?:from[ \t]+[.\w]+[ \t]+import[ \t]*(?:\([^)]*\)|[^\n]*)|import[ \t]+[^\n]*)")
# A module a script names by anything but a relative path: `from '@/ledger/page'`.
_SCRIPT_NAMED = re.compile(r"""(?P<lead>\bfrom\s+|\brequire\(\s*|\bimport\s*\(\s*|\bimport\s+)(?P<quote>["'])(?P<target>[^."'\n][^"'\n]*)(?P=quote)""")
# A whole string that names a Python module, and what is in it after a colon: `"shop.ledger.book:Book"`.
_MODULE_STRING = re.compile(r"""(?P<lead>\bimport_module\(\s*)?(?P<quote>["'])(?P<name>[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)(?P<rest>:[\w.]*)?(?P=quote)""")
_STRING = re.compile(r"""(?P<quote>["'])(?P<text>[^"'\n]+)(?P=quote)""")
# The folders a Python file counts up from itself: `Path(__file__).resolve().parents[2]`.
_PYTHON_CLIMB = re.compile(r"(?P<lead>\bPath\(__file__\)(?:\.(?:resolve|absolute)\(\))?)(?P<up>(?:\.parent\b(?!s)|\.parents\[\s*\d+\s*\])+)")
_PARENTS = re.compile(r"\.parents\[\s*(\d+)\s*\]|\.parent\b(?!s)")
# A path a script counts from its own folder: `resolve(__dirname, '../..')`, `new URL('../x', import.meta.url)`.
_SCRIPT_CLIMB = re.compile(
    r"""(?P<lead>\b__dirname\s*,\s*|\bURL\(\s*(?=["'][^"'\n]*["']\s*,\s*import\.meta\.url))(?P<quote>["'])(?P<target>\.{1,2}(?:/[^"'\n]*)?)(?P=quote)"""
)
_COUNTS_UP = re.compile(r"\b__file__\b|\b__dirname\b|\bimport\.meta\b|\.parents\[")
_UPWARD = re.compile(r"""(?:\.\./)+[\w@./-]*|["']\.\.["']""")
_FOLDER_UP = re.compile(r"""\.\.(?=/|["'])""")
_MODULE_OF_DOCUMENT = re.compile(r"^\*\*Module:\*\*", re.IGNORECASE)
_HEADING = re.compile(r"^#{1,6}[ \t]")
# A card's own heading, the folder's path or a name of its own: `# shop/ledger`.
_TITLE = re.compile(r"^(?P<lead>#[ \t]+`?)(?P<holder>[^\n`]*/)?(?P<name>[^\n/`]+?)(?P<end>`?[ \t]*\r?\n?)$")
_ANCHOR_HERE = re.compile(r"\]\((?P<target>)(?P<anchor>#[^)\s]+)\)")
# A path's parts as a text may join them: with either slash, doubled in a string, or written for an address.
_JOINED = r"(?:/|\\{1,2}|%2F|%5C)"
_PARTS_AS_STRINGS = r"[\"']\s*[,/]\s*[\"']"


class MovedFolder:
    """The folder of the project at root that moves from left to to, both by their paths from the project."""

    def __init__(self, root: Path, left: str, to: str) -> None:
        self.root, self.left, self.to = root, left, to
        name = PurePosixPath(left).name
        self._named = re.compile(rf"\b{re.escape(name)}\b")
        self._dotted_left, self._dotted_to = left.replace("/", "."), to.replace("/", ".")
        # The folders whose names the code leaves out of its imports (``roots_found``).
        self.roots: tuple[str, ...] = ()
        # The same for each Python file that names the folder, by its path: two files may read two folders of one name.
        self._roots_of: dict[str, tuple[str, ...]] = {}
        # What the move calls the folder; empty when it keeps its name.
        self._new_name = new if (new := PurePosixPath(to).name) != name else ""
        # What a link names each heading by that the move gives other words, by its document where it is now, old to new.
        self._anchors: dict[str, dict[str, str]] = {}

    def there(self, file: str) -> str:
        """Where file is once the folder is moved: itself for one outside it."""
        return f"{self.to}{file[len(self.left):]}" if self.holds(file) else file

    def holds(self, path: str) -> bool:
        """Whether path is the folder where it was, or something in it."""
        return path == self.left or path.startswith(f"{self.left}/")

    ## the folders imports leave out

    def roots_found(self, texts: dict[str, str]) -> None:
        """Keep, for each Python file of texts, the folders it imports this one's modules from that its imports leave out,
        `src` for `from shop.ledger import book` of `src/shop/ledger` (*ImportRoots*, as a class's move finds them)."""
        roots = ImportRoots(self.root)
        for file, text in texts.items():
            if file.endswith(_PYTHON) and (self.holds(file) or self._named.search(text)):
                read_from = {roots.root_of(module, file) for module, name in self._modules_imported(text) if self._is_in_it(roots.root_of(module, file), module, name)}
                own = roots.own_root_of(file) if self.holds(file) or _RELATIVE_IMPORT.search(text) else ""
                self._roots_of[file] = tuple(each.rstrip("/") for each in sorted({*read_from, own}) if each)
        # The folder the modules of this one's files are read from, though no file of the project reads one.
        own = roots.own_root_of(f"{self.left}/__init__{_PYTHON}").rstrip("/")
        self.roots = tuple(dict.fromkeys([*(each for found in self._roots_of.values() for each in found if self.left.startswith(f"{each}/")), *([own] if own else [])]))

    def _is_in_it(self, root: str, module: str, name: str) -> bool:
        """Whether module, read from root, or what is called name in it, is the folder or in it."""
        return any(self.holds(f"{root}{each}") for each in (module, f"{module}/{name}"))

    def imports_in_doubt(self, file: str, text: str) -> list[str]:
        """Each module text, the Python file at file, imports that may be in the folder, since another folder of the
        project holds one of that name too (*ImportRoots*), so nothing says which of the two it reads."""
        if not self._named.search(text):
            return []
        roots, above = ImportRoots(self.root), ["", *(f"{each.as_posix()}/" for each in PurePosixPath(self.left).parents if each.name)]
        found = dict.fromkeys(module for module, name in self._modules_imported(text) if roots.is_in_two(module, file) and any(self._is_in_it(each, module, name) for each in above))
        return [module.replace("/", ".") for module in found]

    def _modules_imported(self, text: str) -> Iterator[tuple[str, str]]:
        """Each module an import of text names by no relative path, as a path, with each name a `from` takes of it."""
        for statement in _PYTHON_IMPORT.findall(text):
            words = re.findall(r"[.\w]+", statement)
            if words[0] == "from" and len(words) > 3 and not words[1].startswith("."):
                yield from ((words[1].replace(".", "/"), name) for name in words[3:])
            elif words[0] == "import":
                yield from ((name.replace(".", "/"), "") for name in words[1:])

    def _is_module(self, dotted: str) -> bool:
        """Whether the folder holds the module dotted names in it, or the one that holds what its last part names."""
        place = self.root / self.left
        for part in dotted.split("."):
            if long_path(place / f"{part}{_PYTHON}").is_file():
                return True
            place = place / part
            if not long_path(place).is_dir():
                return False
        return True

    ## what a file says after the move

    def rewritten(self, file: str, text: str) -> str:
        """What file, whose text is text, says once the folder is moved; refused when an import cannot follow
        (*ImportCannotFollow*)."""
        now, suffix, name = self.there(file), PurePosixPath(file).suffix.lower(), PurePosixPath(file).name
        folders = (posixpath.dirname(file), posixpath.dirname(now), self.left, self.to)
        if suffix == _PYTHON:
            text = self._module_strings_rewritten(self.imports_rewritten(file, now, text), in_code=True)
            return self._climbs_rewritten(file, now, text) if file != now else text
        if suffix in SCRIPT_SUFFIXES:
            text = _SCRIPT_NAMED.sub(lambda found: self._named_import(found, file, now), relative_imports_moved(text, *folders))
            return _SCRIPT_CLIMB.sub(lambda found: self._script_climb(found, file, now), text)
        if suffix == _MARKDOWN:
            return self._card_rewritten(file, relative_links_moved(text, *folders)[0])
        if name in _PYTHON_SETTINGS:
            return _STRING.sub(self._path_string, self._module_strings_rewritten(text, in_code=False))
        if _SCRIPT_SETTINGS.fullmatch(name):
            return _STRING.sub(lambda found: self._setting(found, file, now), text)
        return text

    def imports_rewritten(self, file: str, now: str, text: str) -> str:
        """text with its imports naming the folder's modules where they are; a file that names none of them, and did not
        move with a relative import, is not read, so one that Python cannot read stands in no move's way."""
        imports = _PYTHON_IMPORT.findall(text)
        is_read = any(self._named.search(each) for each in imports) or (file != now and any(re.match(r"\s*from\s+\.", each) for each in imports))
        is_spelled_out = any(re.match(r"\s*import\s", each) for each in imports) and re.search(rf"\.{self._named.pattern[2:]}", text)
        if not is_read and not is_spelled_out:
            return text
        mark = "﻿" if text.startswith("﻿") else ""
        return mark + PackageImports(file, now, self.left, self.to, self._roots_of.get(file, ())).rewritten(text[len(mark):])

    def _module_strings_rewritten(self, text: str, in_code: bool) -> str:
        """text with each whole string that names a module in the folder naming it where it is."""
        names = {self._dotted_left: self._dotted_to}
        for root in self.roots:
            if self.to.startswith(f"{root}/"):
                names[self._dotted_left[len(root) + 1:]] = self._dotted_to[len(root) + 1:]

        def named_there(found: re.Match) -> str:
            name, quote = found["name"], found["quote"]
            for old, new in names.items():
                is_whole = name == old and ("." in old or found["lead"] is not None)
                if is_whole or (name.startswith(f"{old}.") and self._is_module(name[len(old) + 1:])):
                    return f"{found['lead'] or ''}{quote}{new}{name[len(old):]}{found['rest'] or ''}{quote}"
            return found.group(0)

        return _MODULE_STRING.sub(named_there, text)

    def _path_string(self, found: re.Match) -> str:
        """A whole string that is the path of the folder, or of something in it, from the project's root."""
        path = found["text"]
        if not self.holds(path.rstrip("/")) or not long_path(self.root / path.partition("*")[0]).exists():
            return found.group(0)
        return f"{found['quote']}{self.there(path)}{found['quote']}"

    def _setting(self, found: re.Match, file: str, now: str) -> str:
        """A whole string of a script project's settings that is a path from the settings' folder: it leads where it led,
        written as it was when it still does."""
        lead = next((each for each in ("file:", "link:") if found["text"].startswith(each)), "")
        path = found["text"][len(lead):]
        if not re.fullmatch(r"[\w@.*/-]+", path) or ("/" not in path and path != ".."):
            return found.group(0)
        fixed = path.partition("*")[0].rstrip("/")
        if not fixed:
            return found.group(0)
        reached = posixpath.normpath(posixpath.join(posixpath.dirname(file), fixed))
        if not self.holds(reached) and (file == now or not path.startswith("..")):
            return found.group(0)
        moved = self._led(fixed, file, now)
        if moved == fixed:
            return found.group(0)
        moved = moved if moved.startswith(".") or not path.startswith(".") else f"./{moved}"
        return f"{found['quote']}{lead}{moved}{path[len(fixed):]}{found['quote']}"

    def _led(self, target: str, file: str, now: str) -> str:
        """target, a path from file's folder, as it leads from where file is now to where it led, itself when it does."""
        reached = self.there(posixpath.normpath(posixpath.join(posixpath.dirname(file), target)))
        if posixpath.normpath(posixpath.join(posixpath.dirname(now), target)) == reached:
            return target
        return posixpath.relpath(reached, posixpath.dirname(now) or ".")

    def _named_import(self, found: re.Match, file: str, now: str) -> str:
        """An import of a script that names a file of the project by a path alias, or a Python module by the language
        adapters' alias, naming the same one after the move: by the alias it has, by another the file has there, else by
        its relative path."""
        target = found["target"]
        if target.startswith(LANGUAGE_ADAPTER_ALIAS):
            old, new = (f"{LANGUAGE_ADAPTER_ALIAS}{folder.replace('_', '-')}" for folder in (self.left, self.to))
            is_in_it = target.startswith(f"{old}/") and any(long_path(self.root / self.left / each).is_file() for each in imported_files(target[len(old) + 1:].replace("-", "_")))
            return f"{found['lead']}{found['quote']}{new}{target[len(old):]}{found['quote']}" if is_in_it else found.group(0)
        meant = self._meant(target, path_aliases(self.root / file, self.root))
        if meant is None:
            return found.group(0)
        meant, aliases = self.there(meant), self._aliases_there(file, now)
        if self._meant(target, aliases) == meant:
            return found.group(0)
        named = next((alias.replace("*", meant[len(folder) - 1:], 1) if folder.endswith("*") else alias for alias, folder in aliases.items() if meant == folder or folder.endswith("/*") and meant.startswith(folder[:-1])), None)
        if named is None:
            named = posixpath.relpath(meant, posixpath.dirname(now) or ".")
            named = named if named.startswith(".") else f"./{named}"
        return f"{found['lead']}{found['quote']}{named}{found['quote']}"

    @staticmethod
    def _meant(target: str, aliases: dict[str, str]) -> str | None:
        """The path from the project's root target names by aliases; None by none."""
        meant = aliased(target, aliases) if not target.startswith(".") else None
        return None if meant is None else posixpath.normpath(meant)

    def _aliases_there(self, file: str, now: str) -> dict[str, str]:
        """The path aliases file has where it is now, each leading to its folder where that is now: those of the settings
        that move with it, else of the nearest above its new place."""
        own = next((above for above in PurePosixPath(file).parents if self.holds(above.as_posix()) and long_path(self.root / above / "tsconfig.json").is_file()), None)
        named = path_aliases(self.root / (file if own is not None else now), self.root)
        return {alias: f"{self.there(folder[:-2])}/*" if folder.endswith("/*") else self.there(folder) for alias, folder in named.items()}

    def _climbs_rewritten(self, file: str, now: str, text: str) -> str:
        """text, a Python file that moves, counting as many folders up from itself as reach the folder it reached."""
        parts = file.split("/")

        def counted(found: re.Match) -> str:
            up = sum(int(each[1]) + 1 if each[1] else 1 for each in _PARENTS.finditer(found["up"]))
            reached = "/".join(parts[:-up]) if up < len(parts) else ""
            if reached and self.holds(reached):
                return found.group(0)
            if reached and not now.startswith(f"{reached}/"):
                line = text.count("\n", 0, found.start()) + 1
                raise ImportCannotFollow(f"{file} line {line} counts {up} folders up from itself to {reached}, which is not above {self.to}; name what it reads there from the project's root first")
            there = up + len(now.split("/")) - len(parts)
            if there == up:
                return found.group(0)
            return f"{found['lead']}{f'.parents[{there - 1}]' if there > 2 or '[' in found['up'] else '.parent' * there}"

        return _PYTHON_CLIMB.sub(counted, text)

    def _script_climb(self, found: re.Match, file: str, now: str) -> str:
        """A path a script counts from its own folder, leading where it led."""
        target = found["target"]
        moved = self._led(target, file, now)
        if moved != target:
            moved = (moved if moved.startswith(".") else f"./{moved}") + ("/" if target.endswith("/") else "")
        return f"{found['lead']}{found['quote']}{moved}{found['quote']}"

    def _card_rewritten(self, file: str, text: str) -> str:
        """A document with each heading of a module card that is the folder's path, or that of a module in it, each
        dependency a module card names by it, and the module a model document says it describes, at the new place. The
        folder's own card calls it its new name, when the move gives it one, whatever its heading called it."""
        path, name = re.compile(rf"(?<![\w./\\-]){re.escape(self.left)}(?![\w-]|\.\w)"), PurePosixPath(file).name
        lines = text.splitlines(keepends=True)
        for at, line in enumerate(lines):
            is_card = name == CARD_NAME and (_HEADING.match(line) or ModuleMeta.DEPENDENCIES.match(line.strip()))
            if is_card or _MODULE_OF_DOCUMENT.match(line):
                lines[at] = path.sub(lambda _: self.to, line)
        if self._new_name and file == f"{self.left}/{CONTEXT_FOLDER}/{CARD_NAME}":
            at = next((at for at, line in enumerate(lines) if _TITLE.match(line)), None)
            if at is not None:
                lines[at] = _TITLE.sub(lambda found: f"{found['lead']}{found['holder'] or ''}{self._new_name}{found['end']}", lines[at])
        return "".join(lines)

    ## links to the headings a move gives other words

    def anchors_kept(self, now: str, before: str, after: str) -> None:
        """Keep what a link names each heading of the document at now by that reads otherwise after the move."""
        if not now.endswith(CARD_NAME) or before == after:
            return
        for old, new in zip(before.splitlines(), after.splitlines()):
            if old != new and _HEADING.match(old):
                self._anchors.setdefault(now, {})[heading_anchor(old.lstrip("#").strip())] = heading_anchor(new.lstrip("#").strip())

    def anchors_followed(self, now: str, text: str) -> str:
        """text, the document at now, with each link to such a heading naming it as it reads now."""
        if not self._anchors or not now.endswith(_MARKDOWN):
            return text

        def followed(found: re.Match) -> str:
            document = posixpath.normpath(posixpath.join(posixpath.dirname(now), found["target"])) if found["target"] else now
            anchor = self._anchors.get(document, {}).get(found["anchor"][1:]) if found["anchor"] else None
            return f"]({found['target']}#{anchor})" if anchor is not None else found.group(0)

        return RELATIVE_LINK.sub(followed, _ANCHOR_HERE.sub(followed, text))

    ## what is told, and what would not be read

    def unreadable(self, now: str, before: str, after: str) -> str:
        """Why the file at now could not be read as after, which read as before; empty when it can be."""
        if before == after:
            return ""
        suffix, at = PurePosixPath(now).suffix.lower(), 0
        if suffix == _PYTHON:
            try:
                compile(after.lstrip("﻿"), now, "exec", dont_inherit=True)
            except (SyntaxError, ValueError) as error:
                at = getattr(error, "lineno", None) or 1
        elif suffix in SCRIPT_SUFFIXES and not unclosed_bracket(before.splitlines()):
            at = unclosed_bracket(after.splitlines())
        return f"{now} would read `{after.splitlines()[at - 1].strip()}` at line {at}, which its language cannot read" if at else ""

    def lines_left(self, file: str, text: str) -> list[int]:
        """The line of each place in text, file as it reads after the move, that still names the folder where it was, or
        that counts its way out of the folder and may no longer reach what it did."""
        now, found = self.there(file), set()
        for each in self._old_place.finditer(text):
            if not any(start <= each.start() and each.end() <= end for start, end in self._spans_of_new(text, each)):
                found.add(text.count("\n", 0, each.start()) + 1)
        for each in self._joined_name.finditer(text):
            if not any(start <= each.start("name") < end for start, end in self._spans_of_new(text, each)):
                found.add(text.count("\n", 0, each.start("name")) + 1)
        name = PurePosixPath(self.left).name
        for at, line in enumerate(text.splitlines() if name in text else (), 1):
            for each in self._from_a_folder.finditer(line) if name in line else ():
                target = each["path"].replace("\\", "/")
                was, leads = (posixpath.normpath(posixpath.join(posixpath.dirname(each_file), target)) for each_file in (file, now))
                if was == self.left and leads != self.to:
                    found.add(at)
        if file != now:
            found.update(at for at, line in enumerate(text.splitlines(), 1) if self._counts_out(file, now, line))
        return sorted(found)

    def _counts_out(self, file: str, now: str, line: str) -> bool:
        """Whether line of a file that moved reaches out of the folder by counting folders, to where it did not."""
        is_deeper_or_higher = len(now.split("/")) != len(file.split("/"))
        inside = len(file.split("/")) - len(self.left.split("/"))
        if is_deeper_or_higher and _COUNTS_UP.search(line) and not _PYTHON_CLIMB.search(line) and not _SCRIPT_CLIMB.search(line):
            climbs = sum(int(each[1]) + 1 if each[1] else 1 for each in _PARENTS.finditer(line)) + line.count("dirname(") + len(_FOLDER_UP.findall(line))
            if climbs > inside:
                return True
        for each in _UPWARD.finditer(line):
            target = each.group(0).strip("\"'")
            before, after = (posixpath.normpath(posixpath.join(posixpath.dirname(each_file), target)) for each_file in (file, now))
            # One that reaches something from where the file is now was rewritten, or still leads there.
            if not self.holds(before) and after != before and long_path(self.root / before).exists() and not long_path(self.root / after).exists():
                return True
        return False

    @cached_property
    def _old_place(self) -> re.Pattern[str]:
        """The old place as a text may write it: a path with either slash, also written for an address, its parts as
        strings put together, and the dotted name of its package."""
        return _place(self.left, [self._dotted_left, *(self._dotted_left[len(root) + 1:] for root in self.roots)])

    @cached_property
    def _joined_name(self) -> re.Pattern[str]:
        """The folder's name as code joins it to a path it holds: `HERE / "ledger"`, `join(here, 'ledger')`."""
        return re.compile(rf"""(?:/\s*|\b(?:join|joinpath|resolve)\([^()\n]*?)(?P<quote>["'])(?P<name>{re.escape(PurePosixPath(self.left).name)})(?P=quote)""")

    @cached_property
    def _new_place(self) -> re.Pattern[str]:
        """The new place, as a text may write it."""
        return _place(self.to, [self._dotted_to, *(self._dotted_to[len(root) + 1:] for root in self.roots if self.to.startswith(f"{root}/"))])

    def _spans_of_new(self, text: str, found: re.Match) -> list[tuple[int, int]]:
        """Where the text around found names the new place, which may have the old one within it."""
        around = 2 * len(self.to) + 20
        return [each.span() for each in self._new_place.finditer(text, max(0, found.start() - around), min(len(text), found.end() + around))]

    @cached_property
    def _from_a_folder(self) -> re.Pattern[str]:
        """A path that ends in the folder's name, or goes on through it, as a file beside it writes one."""
        name = re.escape(PurePosixPath(self.left).name)
        return re.compile(rf"(?<![\w.@/\\-])(?P<path>(?:[\w.@-]+[/\\])+{name}|{name}(?=[/\\]))(?![\w-]|\.\w)")


def _place(path: str, dotted: list[str]) -> re.Pattern[str]:
    """Each way a text writes path, a folder's, and each of dotted, the names its package is imported by."""
    parts = [re.escape(part) for part in path.split("/")]
    if len(parts) > 1:
        ways = [rf"(?<![\w-]){_JOINED.join(parts)}(?![\w-]|\.\w)", rf"[\"']{_PARTS_AS_STRINGS.join(parts)}[\"']"]
    else:
        # A folder at the project's root is named by one word, which is the folder only where a path goes on from it.
        ways = [rf"(?<![\w./\\-]){parts[0]}(?=/|\\|%2F|%5C)"]
    for name in dict.fromkeys(dotted):
        ways.append(rf"(?<![\w.-]){re.escape(name)}(?![\w-])" if "." in name else rf"(?<![\w./\\-]){re.escape(name)}(?=\.[a-z_]\w*[:.\"'])")
    return re.compile("|".join(ways))


def path_lines(path: str, file: str, text: str) -> str:
    """Where text, what file holds, names path, a folder or a file of the project, by its path from the project or from
    the file's own folder: `README.md lines 3, 8`; empty when it names it nowhere, or file is a drawing."""
    if is_drawing(file):
        return ""
    found = {text.count("\n", 0, each.start()) + 1 for each in _place(path, []).finditer(text)}
    last = re.escape(PurePosixPath(path).name)
    for each in re.finditer(rf"(?<![\w.@/\\-])(?:[\w.@-]+[/\\])*{last}(?![\w-]|\.\w)", text):
        if posixpath.normpath(posixpath.join(posixpath.dirname(file), each[0].replace("\\", "/"))) == path:
            found.add(text.count("\n", 0, each.start()) + 1)
    return lines_told(file, sorted(found)) if found else ""


def lines_told(file: str, lines: list[int]) -> str:
    """lines of file as an answer names them, `README.md line 3`."""
    return f"{file} line{'s' if len(lines) > 1 else ''} {', '.join(map(str, lines))}"
