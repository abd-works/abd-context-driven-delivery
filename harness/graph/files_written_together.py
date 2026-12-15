"""FilesWrittenTogether, EditPartlyPutBack. The files one edit writes, such as a class's code, each file that names it and
its card: all of them hold the edit, or each is as it was before it (cards f70a15909df9 and e8ba6f4fecb3)."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.file_texts import FileChangedOutside, FilesNoted
from harness.graph.write_failures import EditNotSaved, EditWaitsInChangeLog

if TYPE_CHECKING:
    from harness.graph.graph import Graph


class EditPartlyPutBack(RuntimeError):
    """An edit failed partway, and some of the files it wrote could not be put back as they were: changed by another hand
    since the edit wrote them, or refused by the system. It names each with what it holds now, and what the edit failed
    with."""

    def __init__(self, failure: Exception, files: dict[Path, str]) -> None:
        if isinstance(failure, EditPartlyPutBack):
            failure = failure.failure
        # What an edit that was not saved says of itself, that nothing changed, is not so here.
        said = failure.failure.said if isinstance(failure, EditNotSaved) else str(failure)
        held = "; ".join(f"{path} {holds}" for path, holds in files.items())
        super().__init__(f"{said}; the edit was not made and every other file is as it was before it, but these could not be put back, so look at each: {held}")
        self.failure = failure
        self.files = list(files)


class FilesWrittenTogether:
    """*FilesWrittenTogether* runs an edit that writes several files, and puts each back when it fails partway, having
    the knowledge graph read them again. A file written through the graph's texts is noted as it is written
    (``FileTexts.noted``), so an edit need not say which it writes; files are those it changes by other ways, such as one it
    takes away, or wants refused before any is written when a hand changed one since the graph read it
    (*FileChangedOutside*)."""

    def __init__(self, graph: Graph, files: Iterable[Path] = (), folders: Iterable[Path] = ()) -> None:
        self._graph = graph
        # The folders a read makes nodes of that the edit changes, read again with the files put back.
        self._folders = list(folders)
        self._texts = graph.file_texts
        self._before = {path: self._texts.of(path) for path in dict.fromkeys(files)}
        # The files the edit makes, and the folders it makes for them, which go again when it fails.
        self._made = {path for path in self._before if not path.is_file()}
        self._folders_made = {folder for path in self._made for folder in path.parents if not folder.exists()}

    @contextmanager
    def or_put_back(self, but_for: tuple[type[Exception], ...] = (), is_read_again: bool = True) -> Iterator[None]:
        """Run the edit; when it fails, put back each file it wrote, and take the changes it kept out of the log, an
        edit of several changes having kept the earlier ones, then raise its failure again, or *EditPartlyPutBack* when a
        file could not be put back. A failure of but_for, and an edit that waits in the log (*EditWaitsInChangeLog*), puts
        nothing back. The graph reads the files again but when is_read_again is false, for a write of an edit it keeps."""
        with self._texts.noted() as noted, self._graph.changes.appended_here() as appended:
            try:
                yield
                return
            except (EditWaitsInChangeLog, *but_for):
                raise
            except Exception as failed:
                failure = failed
        for change in reversed(appended):
            if not self._graph.changes.is_withdrawn(change):
                self._graph.changes.withdraw(change)
        left = self._put_back(noted, is_read_again)
        if left:
            raise EditPartlyPutBack(failure, left) from failure
        raise failure

    def _put_back(self, noted: FilesNoted, is_read_again: bool) -> dict[Path, str]:
        """Write what each file held before the edit over what the edit wrote in it; answer those left as they are, each
        with what it holds. A file whose write was refused is read again too, since its nodes may have the edit."""
        named = {each.resolve() for each in self._before}
        written = [path for path in noted.wrote if path not in named]
        left = {path: holds for path in [*self._before, *written] if (holds := self._holds_still(path, noted))}
        for folder in sorted(self._folders_made, key=lambda each: len(each.parts), reverse=True):
            if folder.is_dir() and not any(folder.iterdir()):
                folder.rmdir()
        read_again = [str(path) for path in (*self._before, *(path for path in noted.before if path not in named and self._is_read(path)), *self._folders)]
        if read_again and is_read_again:
            self._graph.reads.refresh(read_again, apart=False, checks=False)
        return left

    def _holds_still(self, path: Path, noted: FilesNoted) -> str:
        """Put back the file at path; what it holds still when it could not be, else empty."""
        try:
            if path.resolve() in noted.wrote:
                self._texts.put_back(path, noted)
            else:
                self._put_back_unnoted(path)
        except FileChangedOutside:
            return "holds what another hand wrote there since the edit wrote it"
        except OSError as refused:
            return f"still holds what the edit wrote: {refused}"
        return ""

    def _is_read(self, path: Path) -> bool:
        """Whether the graph holds the file at path: one opened by names holds only those its calls opened."""
        reads = self._graph.reads
        return not reads.opened_by_names or reads.has_read(path)

    def _put_back_unnoted(self, path: Path) -> None:
        """Have the file at path, one the edit named and changed by another way than the graph's texts, such as one it
        took away, hold what it held before again. One another hand changed since the edit wrote it is never written
        over, since that would lose the person's change."""
        before = self._before[path]
        if self._is_changed_by_another(path, before):
            raise FileChangedOutside(path, before, path.read_text(encoding="utf-8").splitlines(keepends=True))
        if path in self._made:
            path.unlink(missing_ok=True)
        elif not path.is_file() or self._texts.of(path) != before:
            path.parent.mkdir(parents=True, exist_ok=True)
            self._texts.of(path)
            self._texts.write(path, before)

    def _is_changed_by_another(self, path: Path, before: list[str]) -> bool:
        """Whether the file at path holds neither what the edit wrote nor what it held before: a batch's writes are
        held, so its file still holds that while the text kept for it is the edit's."""
        if not path.is_file() or not self._texts.changed_since_kept(path):
            return False
        with open(path, encoding="utf-8", newline="") as file:
            return file.read().splitlines(keepends=True) != before
