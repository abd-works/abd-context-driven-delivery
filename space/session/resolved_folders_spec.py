"""Folders resolved as named, kept while the name still leads to the same folder on disk."""

import shutil
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from expects import equal, expect
from mamba import after, before, context, description, it

from space.session.resolved_folders import ResolvedFolders
from space.session.spec_support.spec_folders import SPEC_FOLDERS

def counting(calls, real):
    """Path.resolve, each call kept in calls."""

    def resolve(path, *args, **kwargs):
        calls.append(path)
        return real(path, *args, **kwargs)

    return mock.patch.object(Path, "resolve", resolve)


def no_file_numbers():
    """Path.stat answering file number 0 for every folder."""
    return mock.patch.object(Path, "stat", return_value=SimpleNamespace(st_dev=1, st_ino=0))


with description("the resolved folders") as self:
    with before.each:
        self.base = Path(SPEC_FOLDERS.made(prefix="resolved-folders-")).resolve()
        self.resolved = ResolvedFolders()
        self.real_resolve = Path.resolve
        self.calls = []

    with after.each:
        shutil.rmtree(self.base, ignore_errors=True)

    with context("asked twice for a folder that is there"):
        with it("should resolve it once"):
            (self.base / "a").mkdir()
            with counting(self.calls, self.real_resolve):
                self.resolved.of(self.base / "a")
                answer = self.resolved.of(self.base / "a")
            expect((answer, len(self.calls))).to(equal((self.base / "a", 1)))

    with context("asked again for a name whose folder was moved and another made in its place"):
        with it("should resolve it again"):
            (self.base / "a").mkdir()
            self.resolved.of(self.base / "a")
            (self.base / "a").rename(self.base / "b")
            (self.base / "a").mkdir()
            with counting(self.calls, self.real_resolve):
                self.resolved.of(self.base / "a")
            expect(len(self.calls)).to(equal(1))

    with context("asked again for a name that was missing and is now made"):
        with it("should resolve it once it is there, and keep it after"):
            missing = self.base / "late"
            expect(self.resolved.of(missing)).to(equal(missing))
            missing.mkdir()
            with counting(self.calls, self.real_resolve):
                self.resolved.of(missing)
                self.resolved.of(missing)
            expect(len(self.calls)).to(equal(1))

    with context("asked for a folder missing under one that is there"):
        with it("should resolve it by its resolved parent"):
            expect(self.resolved.of(self.base / "gone" / "deeper")).to(equal(self.base / "gone" / "deeper"))

        with it("should collapse a parent name under a missing folder"):
            expect(self.resolved.of(self.base / "gone" / "..")).to(equal(self.base))

    with context("asked for more names than it keeps"):
        with it("should let go of them all and resolve the first again"):
            for name in "abc":
                (self.base / name).mkdir()
            self.resolved._KEPT_NAMES = 2
            for name in "abc":
                self.resolved.of(self.base / name)
            with counting(self.calls, self.real_resolve):
                self.resolved.of(self.base / "a")
            expect(len(self.calls)).to(equal(1))

    with context("on a file system that gives every folder file number 0"):
        with it("should keep nothing and resolve it each time"):
            (self.base / "a").mkdir()
            with no_file_numbers():
                with counting(self.calls, self.real_resolve):
                    self.resolved.of(self.base / "a")
                    self.resolved.of(self.base / "a")
            expect(len(self.calls)).to(equal(2))
