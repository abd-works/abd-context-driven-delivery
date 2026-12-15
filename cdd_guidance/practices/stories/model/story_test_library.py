"""StoryTestLibrary. The project's own ``story-test.ts`` or ``story-test.js``, whose ``story`` and ``scenario`` its story
tests are written with, and the path a story test made new imports it by."""

from __future__ import annotations

import posixpath
import re
from pathlib import Path
from typing import Iterator

from harness.graph.skipped_folders import scanned_files

from cdd_guidance.practices.stories.model.story_map_files import STORY_TESTS_FOLDER

_NAME = "story-test"
# The import of the library in a story test, its module and how that ends: `from "../../story-test.js"`.
LIBRARY_IMPORT = re.compile(r"\bfrom\s*(?P<q>['\"])(?P<module>(?:[^'\"]*/)?story-test)(?P<ending>\.\w+)?(?P=q)")
_SCRIPTS = (".ts", ".js", ".mts", ".mjs", ".tsx", ".jsx")
# The files a project says in what an import that is no path, such as `stories/story-test`, stands for.
_ALIASES_IN = ("tsconfig*.json", "jsconfig*.json", "vite*.config.*", "jest.config.*", "package.json")


class StoryTestLibrary:
    """*StoryTestLibrary* is the library the story tests with extension run through in the project at root."""

    def __init__(self, root: Path, extension: str) -> None:
        self._root, self._extension = root, extension

    def imported_from(self, folder: str) -> str:
        """What a story test made in folder, named from the root, imports the library by: as the story test nearest to
        it does, else by the path to the project's library, and to the one its ``story_tests`` is to hold when the
        project has none yet."""
        for file, found in self._imports_near(folder):
            module, ending = found.group("module"), found.group("ending") or ""
            if not module.startswith("."):
                if self._is_alias(module, file):
                    return f"{module}{ending}"
                continue
            library = posixpath.normpath(posixpath.join(posixpath.dirname(file), module))
            if any((self._root / f"{library}{script}").is_file() for script in _SCRIPTS):
                return f"{_path_between(folder, library)}{ending}"
        return f"{_path_between(folder, self._library_near(folder))}{'' if self._extension == '.ts' else self._extension}"

    def _imports_near(self, folder: str) -> Iterator[tuple[str, re.Match]]:
        """Each story test with the extension that imports the library, the nearest to folder first, and its import."""
        endings = (f"_story.test{self._extension}", f".story.shared{self._extension}")
        files = [path.relative_to(self._root).as_posix() for path in scanned_files(self._root, {self._extension}) if path.name.endswith(endings)]
        for file in sorted(files, key=lambda file: (_steps_between(folder, posixpath.dirname(file)), file)):
            found = LIBRARY_IMPORT.search((self._root / file).read_text(encoding="utf-8", errors="replace"))
            if found is not None:
                yield file, found

    def _is_alias(self, module: str, file: str) -> bool:
        """Whether the project says what module, which is no path, stands for, in a file beside file or above it."""
        first = module.partition("/")[0]
        folders = [self._root / parent for parent in Path(file).parents]
        texts = [found.read_text(encoding="utf-8", errors="replace") for folder in folders for name in _ALIASES_IN for found in folder.glob(name)]
        return any("baseUrl" in text or re.search(rf"['\"^/]{re.escape(first)}[/'\"$]", text) for text in texts)

    def _library_near(self, folder: str) -> str:
        """The library nearest to folder, named from the root without its extension."""
        held = [path.relative_to(self._root).with_suffix("").as_posix() for path in scanned_files(self._root, {self._extension}) if path.name == f"{_NAME}{self._extension}"]
        if held:
            return min(held, key=lambda library: (_steps_between(folder, posixpath.dirname(library)), library))
        parts = folder.split("/")
        return "/".join([*parts[: parts.index(STORY_TESTS_FOLDER) + 1], _NAME])


def _path_between(folder: str, file: str) -> str:
    path = posixpath.relpath(file, folder)
    return path if path.startswith(".") else f"./{path}"


def _steps_between(folder: str, other: str) -> int:
    """How many folders lie between folder and other, up and down."""
    path = posixpath.relpath(other or ".", folder or ".")
    return 0 if path == "." else path.count("/") + 1
