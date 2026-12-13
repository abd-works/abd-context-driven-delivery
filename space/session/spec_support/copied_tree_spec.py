"""A folder copied for a spec holds none of the marks the repository's folders carry, so the copy can be removed
(card 4dcc6892e990)."""

import os
import stat
from pathlib import Path

from expects import be_false, be_true, equal, expect
from mamba import after, before, description, it

from space.session.spec_support.copied_tree import copy_tree
from space.session.spec_support.folder_reaper import remove_folder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

READ_ONLY = stat.FILE_ATTRIBUTE_READONLY if hasattr(stat, "FILE_ATTRIBUTE_READONLY") else 0x1


def _read_only(path: Path) -> bool:
    if os.name == "nt":
        return bool(os.stat(path).st_file_attributes & READ_ONLY)
    return not os.access(path, os.W_OK)


with description("a folder copied for a spec") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="copied-tree-"))
        source = self.folder / "source"
        (source / "tools" / ".context").mkdir(parents=True)
        (source / "tools" / ".context" / "tools-model.md").write_text("held", encoding="utf-8")
        (source / "tools" / "left-out.txt").write_text("left out", encoding="utf-8")
        for marked in (source / "tools" / ".context" / "tools-model.md", source / "tools" / ".context", source / "tools"):
            os.chmod(marked, stat.S_IREAD | stat.S_IEXEC)
        self.copy = self.folder / "copy"
        copy_tree(source, self.copy, ignore=lambda _folder, names: [name for name in names if name == "left-out.txt"])

    with after.each:
        for parent, _folders, _files in os.walk(self.folder / "source"):
            os.chmod(parent, stat.S_IRWXU)
        remove_folder(self.folder)

    with it("should hold the files of the source"):
        expect((self.copy / "tools" / ".context" / "tools-model.md").read_text(encoding="utf-8")).to(equal("held"))

    with it("should leave out what the ignore names"):
        expect((self.copy / "tools" / "left-out.txt").exists()).to(be_false)

    with it("should mark no folder of the copy read-only"):
        expect(_read_only(self.copy / "tools" / ".context")).to(be_false)

    with it("should mark no file of the copy read-only"):
        expect(_read_only(self.copy / "tools" / ".context" / "tools-model.md")).to(be_false)

    with it("should be removable whole"):
        expect(remove_folder(self.copy)).to(be_true)
