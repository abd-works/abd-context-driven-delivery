"""A folder outside every folder a session works in, holding *win.ini*, which a test reaches through a folder link made
inside the session's folder: the shared example for paths a link leads outside the session's roots."""

from __future__ import annotations

import os
import shutil
from pathlib import Path

from space.session.spec_support.spec_folders import SPEC_FOLDERS


def folder_link(link: Path, target: Path) -> None:
    """Make link a link to the folder target, as a person or a tool makes one: a directory junction on Windows, which
    needs no privilege, as mklink /J makes it, and a symbolic link elsewhere."""
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        link.symlink_to(target, target_is_directory=True)


class OutsideFolder:
    """A folder of the spec run's own, outside every session's folders, holding *win.ini*; close removes it, and every
    link made to it first, so a link never outlives the folder it points to."""

    def __init__(self) -> None:
        self.folder = Path(SPEC_FOLDERS.made("outside-")).resolve()
        (self.folder / "win.ini").write_text("[fonts]\n", encoding="utf-8")
        self._links: list[Path] = []

    def link_from(self, link: Path) -> Path:
        """Make link, a folder inside the session's folder, lead to this folder; answer link."""
        folder_link(link, self.folder)
        self._links.append(link)
        return link

    def close(self) -> None:
        for link in self._links:
            # The link alone is removed, never the folder it leads to: a symbolic link is unlinked, and a Windows
            # junction is removed as an empty folder is.
            if link.is_symlink():
                link.unlink()
            elif link.exists():
                os.rmdir(link)
        shutil.rmtree(self.folder)
