"""A file's size and time, its bytes, and its whole path, asked while this thread keeps the interpreter: each is what the
plain way answers, and none where only the plain way can say."""

import hashlib
import os
import sys
from pathlib import Path
from unittest.mock import patch

from expects import be_none, equal, expect
from mamba import before, context, description, it

from harness.process import file_calls
from harness.process.file_calls import bytes_read, final_path, hashed_into, stated
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_IS_WINDOWS = sys.platform == "win32"


def _both(path: Path) -> list[object]:
    """What ``os.stat`` says of the file at path, and what it holds, read the plain way."""
    plain = os.stat(path)
    return [(plain.st_size, plain.st_mtime_ns), path.read_bytes()]


with description("a file asked about while this thread keeps the interpreter") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made()).resolve()
        self.files = [self.folder / name for name in ("cart.py", "empty.py", "Überblick — Bücher.md")]
        for file, held in zip(self.files, (b"class Cart: ...\r\n\x00\xff", b"", "Bücher".encode())):
            file.write_bytes(held)

    if _IS_WINDOWS:
        with it("should have the size, time and bytes the plain way gives"):
            expect([[tuple(stated(file)), bytes_read(file)] for file in self.files]).to(equal([_both(file) for file in self.files]))

        with it("should have the whole path the plain way gives, its folders' parts taken out"):
            expect([final_path(self.folder / "orders" / ".." / file.name) for file in self.files]).to(equal([f"\\\\?\\{file}" for file in self.files]))

        with it("should be left for a save to rename and take away while it is read"):
            with patch.object(file_calls._KERNEL, "read", lambda *asked: os.remove(self.files[0]) or 0):
                said = bytes_read(self.files[0])
            expect([said, self.files[0].exists()]).to(equal([None, False]))
            self.files[0].write_bytes(b"class Cart: ...\r\n\x00\xff")

    with it("should be hashed as hashlib hashes its bytes whole, however many they are"):
        held = bytes(range(256)) * 40
        digest = hashlib.blake2b()
        hashed_into(digest, held)
        expect(digest.hexdigest()).to(equal(hashlib.blake2b(held).hexdigest()))

    with it("should be left to the plain way when it is not there"):
        missing = self.folder / "till.py"
        expect([stated(missing), bytes_read(missing), final_path(missing)]).to(equal([None, None, None]))

    with it("should be left to the plain way when it is a folder"):
        expect([stated(self.folder), bytes_read(self.folder)]).to(equal([None, None]))

    with context("bigger than the other threads may be held for"):
        with it("should be left to the plain way"):
            with patch.object(file_calls, "MOST_BYTES", 5):
                expect(bytes_read(self.files[0])).to(be_none)

    with context("on another system than Windows"):
        with it("should be left to the plain way"):
            with patch.object(file_calls, "_KERNEL", None):
                expect([stated(self.files[0]), bytes_read(self.files[0]), final_path(self.files[0])]).to(equal([None, None, None]))
