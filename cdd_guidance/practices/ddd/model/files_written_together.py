"""The files one edit of the domain writes, such as a block's card and the code its class is declared in: all of them hold
the edit, or each is as it was before it (card f70a15909df9)."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.file_texts import FileChangedOutside

if TYPE_CHECKING:
    from harness.graph.graph import Graph


class EditPartlyPutBack(RuntimeError):
    """An edit failed partway, and some of the files it wrote could not be put back as they were: changed by another hand
    since the edit wrote them, or refused by the system. It names them, and what the edit failed with."""

    def __init__(self, failure: Exception, files: list[Path]) -> None:
        super().__init__(f"{failure}; every other file is as it was before the edit, but these were not put back and may hold part of it, so check them by hand: {', '.join(map(str, files))}")
        self.failure = failure
        self.files = files


class FilesWrittenTogether:
    """*FilesWrittenTogether* keeps what each file an edit writes held before it, read before any is written, so one
    changed by hand since the graph read it refuses the edit with nothing written (*FileChangedOutside*); and puts each
    back when the edit fails partway, having the knowledge graph read them again."""

    def __init__(self, graph: Graph, files: list[Path], folders: list[Path] | None = None) -> None:
        self._graph = graph
        # The folders a read makes nodes of that the edit changes, read again with the files put back.
        self._folders = folders or []
        self._texts = graph.file_texts
        self._before = {path: self._texts.of(path) for path in dict.fromkeys(files)}
        # The files the edit makes, and the folders it makes for them, which go again when it fails.
        self._made = {path for path in self._before if not path.is_file()}
        self._folders_made = {folder for path in self._made for folder in path.parents if not folder.exists()}

    @contextmanager
    def or_put_back(self) -> Iterator[None]:
        """Run the edit; when it fails, put back each file it wrote, then raise its failure again, or
        *EditPartlyPutBack* when a file could not be put back."""
        try:
            yield
        except Exception as failure:
            left = self._put_back()
            if left:
                raise EditPartlyPutBack(failure, left) from failure
            raise

    def _put_back(self) -> list[Path]:
        """Write what each file held before the edit over what the edit wrote in it; answer those left as they are."""
        left = [path for path, before in self._before.items() if not self._is_put_back(path, before)]
        for folder in sorted(self._folders_made, key=lambda each: len(each.parts), reverse=True):
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
        self._graph.reads.refresh([str(path) for path in (*self._before, *self._folders)], apart=False, checks=False)
        return left

    def _is_put_back(self, path: Path, before: list[str]) -> bool:
        """Whether the file at path holds before again. One another hand changed since the edit wrote it is never
        written over, since that would lose the person's change."""
        if self._is_changed_by_another(path, before):
            return False
        try:
            if path in self._made:
                path.unlink(missing_ok=True)
            elif not path.is_file() or self._texts.of(path) != before:
                path.parent.mkdir(parents=True, exist_ok=True)
                self._texts.of(path)
                self._texts.write(path, before)
        except (OSError, FileChangedOutside):
            return False
        return True

    def _is_changed_by_another(self, path: Path, before: list[str]) -> bool:
        """Whether the file at path holds neither what the edit wrote nor what it held before: a batch's writes are
        held, so its file still holds that while the text kept for it is the edit's."""
        if not path.is_file() or not self._texts.changed_since_kept(path):
            return False
        with open(path, encoding="utf-8", newline="") as file:
            return file.read().splitlines(keepends=True) != before
