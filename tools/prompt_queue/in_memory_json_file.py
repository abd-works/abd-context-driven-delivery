"""Spec support for the prompt queue's unit examples: a *JsonFile* that keeps its text in memory, so an example's queue
writes touch no disk. The real file's temporary text, lock file and rename cost a disk round trip each, and a unit example
that makes dozens of them stalls whenever other work loads the disk; the real behaviour is checked in
prompt_queue_heavy_spec.py."""
from __future__ import annotations

import json
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Mapping

from harness.installation.json_file import JsonFile


class InMemoryJsonFile(JsonFile):
    """A *JsonFile* whose text lives in ``STORE``, by path. A path nothing was written to in memory reads from the disk,
    so a file an example made on disk, such as an archive copy, still loads."""

    STORE: dict[str, str] = {}
    _LOCKS: dict[str, threading.RLock] = {}
    # How many times each path's text was put in memory: its version, as a file's identity, time and size are.
    _WRITES: dict[str, int] = {}

    @classmethod
    def forget_all(cls) -> None:
        cls.STORE.clear()
        cls._LOCKS.clear()
        cls._WRITES.clear()

    @classmethod
    def put_text(cls, path: Path, text: str) -> None:
        cls.STORE[str(path)] = text
        cls._WRITES[str(path)] = cls._WRITES.get(str(path), 0) + 1

    @classmethod
    def text_of(cls, path: Path) -> str:
        kept = cls.STORE.get(str(path))
        return kept if kept is not None else Path(path).read_text(encoding="utf-8")

    @classmethod
    def json_of(cls, path: Path) -> Any:
        return json.loads(cls.text_of(path))

    def exists(self) -> bool:
        return str(self.path) in self.STORE or self.path.is_file()

    @property
    def version(self) -> tuple[int, ...] | None:
        if str(self.path) in self.STORE:
            return (self._WRITES.get(str(self.path), 0),)
        return super().version

    def _text(self) -> str:
        kept = self.STORE.get(str(self.path))
        if kept is not None:
            return kept.removeprefix("﻿")
        return super()._text()

    def read(self) -> dict[str, Any]:
        if str(self.path) in self.STORE:
            return self._read_kept()
        return super().read()

    def _read_kept(self) -> dict[str, Any]:
        try:
            data = json.loads(self._text())
        except ValueError as error:
            raise self._unreadable(self.path, error) from error
        if not isinstance(data, dict):
            raise self._unreadable(self.path, TypeError(f"expected an object, found {type(data).__name__}"))
        return data

    def write(self, json_object: Mapping[str, Any]) -> Path:
        text = (json.dumps(dict(json_object), separators=(",", ":")) if self._compact else json.dumps(dict(json_object), indent=2)) + "\n"
        self.put_text(self.path, text)
        return self.path

    @contextmanager
    def held(self) -> Iterator[None]:
        with self._LOCKS.setdefault(str(self.path), threading.RLock()):
            yield
