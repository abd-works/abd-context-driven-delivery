"""Copies a folder of this repository for a spec, without the marks that keep Windows from removing the copy.

The repository's folders carry Windows' read-only mark, and ``shutil.copytree`` copies it onto every folder of the copy,
which Windows then refuses to remove: a spec's project copied from ``tools/`` stayed in %TEMP% with every folder empty
(card 0a8760bcdc2c), and test.ps1 named such folders left (card 56d740538a60). A spec copies through *copy_tree*, so its
copy holds no read-only, hidden or system mark, and removes it with ``remove_folder`` (folder_reaper.py)."""

from __future__ import annotations

import ctypes
import os
import shutil
import stat
import sys
from collections.abc import Callable
from pathlib import Path

_NORMAL_ATTRIBUTES = 0x80

Ignore = Callable[[str, list[str]], set[str] | list[str]]


def copy_tree(source: str | Path, target: str | Path, ignore: Ignore | None = None, dirs_exist_ok: bool = False) -> str | Path:
    """Copy source to target as ``shutil.copytree`` does (its ``ignore`` and ``dirs_exist_ok`` too), and answer target.
    Every file and folder of target is left unmarked, so the copy can be written to and removed."""
    shutil.copytree(source, target, ignore=ignore, copy_function=shutil.copyfile, dirs_exist_ok=dirs_exist_ok)
    for parent, folders, files in os.walk(target):
        for name in [parent, *(os.path.join(parent, each) for each in folders + files)]:
            _unmarked(name)
    return target


def _unmarked(path: str) -> None:
    """Clear every mark Windows keeps on path; elsewhere the owner's read, write and look-up."""
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetFileAttributesW(path, _NORMAL_ATTRIBUTES)
    else:
        os.chmod(path, stat.S_IRWXU)
