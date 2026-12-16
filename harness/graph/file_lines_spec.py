import os
from pathlib import Path

from unittest.mock import patch

from expects import be_above_or_equal, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph import file_lines
from harness.graph.file_lines import (
    WINDOWS_PATH_LIMIT, BuildReads, FileLines, FileNotUtf8, LongPathsSetting, LongPathsSwitchedOff, PathKind, SearchedTexts, extended_length_form, plain_form, searched_text,
)
from harness.graph.file_texts import FileTexts
from harness.graph.graph import Source
from harness.graph.location import Location
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("the lines a graph build reads of a file") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.file = self.root / "story.ts"
        self.file.write_text("story('one', () => {\n  scenario('a');\n});\n", encoding="utf-8")

    with it("should be the file's lines"):
        expect(FileLines(self.file).lines).to(equal(["story('one', () => {", "  scenario('a');", "});"]))

    with context("that is saved in another code page than UTF-8"):
        with before.each:
            self.file.write_bytes(b"story('caf\xe9 \x97 menu');\n")

        with it("should refuse the read, naming the file"):
            expect(lambda: FileLines(self.file).lines).to(raise_error(FileNotUtf8, contain(str(self.file))))

        with it("should name the byte that is not UTF-8 and where it sits"):
            expect(lambda: FileLines(self.file).lines).to(raise_error(FileNotUtf8, contain("byte 0xe9 at position 10")))

        with it("should be read by a graph build with each such byte replaced, and noted by its name"):
            with BuildReads() as reads:
                expect(FileLines(self.file).lines).to(equal(["story('caf\ufffd \ufffd menu');"]))
            expect([str(each) for each in reads.not_utf8.values()]).to(equal([f"{self.file} is not UTF-8: byte 0xe9 at position 10 starts no UTF-8 character. Save it as UTF-8."]))

    with context("that a save puts another file in the place of, the moment it is opened"):
        with it("should be read as the save left it, though Windows refuses that first open"):
            refused = []

            def opened(path: Path, *_args: object, **_named: object) -> None:
                refused.append(path)
                raise PermissionError(13, "Permission denied", str(path))

            with patch.object(file_lines, "bytes_read", lambda path: None), patch.object(Path, "open", opened):
                lines = FileLines(self.file).lines
            expect((len(refused), lines[0])).to(equal((1, "story('one', () => {")))

    with context("that the file changes under"):
        with before.each:
            self.during = []
            with BuildReads():
                self.during.append(FileLines(self.file).lines)
                self.file.write_text("story('two');\n", encoding="utf-8")
                self.during.append(FileLines(self.file).lines)

        with it("should be read from disk once while the build runs"):
            expect(self.during[1]).to(equal(self.during[0]))

        with it("should be read again by the next build"):
            with BuildReads():
                expect(FileLines(self.file).lines).to(equal(["story('two');"]))

        with it("should be read again outside a build"):
            expect(FileLines(self.file).lines).to(equal(["story('two');"]))

    with context("that a node's source widens to its call's close in"):
        with before.each:
            with BuildReads():
                self.first = Source.from_root(str(self.root), Location("story.ts", 1, 1))
                self.first.widen_to_call_close()
            self.file.write_text("story('one', () => {\n  scenario('a');\n  scenario('b');\n});\n", encoding="utf-8")
            with BuildReads():
                self.second = Source.from_root(str(self.root), Location("story.ts", 1, 1))
                self.second.widen_to_call_close()

        with it("should close where the file closed the call in the build that read it"):
            expect(self.first.end_line).to(equal(3))

        with it("should close where the file closes it now in a later build"):
            expect(self.second.end_line).to(equal(4))


# A folder of a Windows drive and a folder of a network share, each long enough that, with a file in it, its path
# passes the length Windows opens plainly.
_DEEP = "\\".join(["a-folder-name-that-takes-up-room"] * 9)
_ON_DRIVE = f"C:\\work\\{_DEEP}\\story_test.md"
_ON_SHARE = f"\\\\server\\share\\{_DEEP}\\story_test.md"
_EXTENDED = "\\\\?\\"


with description("a path too long for Windows to open plainly") as self:
    with it("should be at least as long as Windows opens plainly"):
        expect(len(_ON_DRIVE)).to(be_above_or_equal(WINDOWS_PATH_LIMIT))

    with context("that is a file on a drive"):
        with it("should be opened by its extended-length form"):
            expect(extended_length_form(_ON_DRIVE)).to(equal(_EXTENDED + _ON_DRIVE))

        with it("should be written with backslashes alone in that form"):
            expect(extended_length_form(_ON_DRIVE.replace("\\", "/"))).to(equal(_EXTENDED + _ON_DRIVE))

        with it("should be named again by its plain form"):
            expect(plain_form(extended_length_form(_ON_DRIVE))).to(equal(_ON_DRIVE))

    with context("that is a file on a network share"):
        with it("should be opened by the extended-length form of a share"):
            expect(extended_length_form(_ON_SHARE)).to(equal(_EXTENDED + "UNC\\" + _ON_SHARE[2:]))

        with it("should be named again by its plain form"):
            expect(plain_form(extended_length_form(_ON_SHARE))).to(equal(_ON_SHARE))

    with context("that is already in its extended-length form"):
        with it("should be left as it is"):
            expect(extended_length_form(_EXTENDED + _ON_DRIVE)).to(equal(_EXTENDED + _ON_DRIVE))

    with context("that is relative"):
        with it("should be left as it is, since only an absolute path has an extended-length form"):
            expect(extended_length_form(f"{_DEEP}\\story_test.md")).to(equal(f"{_DEEP}\\story_test.md"))


with description("a path short enough for Windows to open plainly") as self:
    with it("should be opened as it is"):
        expect(extended_length_form("C:\\work\\story_test.md")).to(equal("C:\\work\\story_test.md"))

    with it("should be opened by its extended-length form when a walk asks for every path in that form"):
        expect(extended_length_form("C:\\work", limit=0)).to(equal(_EXTENDED + "C:\\work"))

    with it("should be named as it is"):
        expect(plain_form("C:\\work\\story_test.md")).to(equal("C:\\work\\story_test.md"))


# The longest path Windows opens plainly while its long paths are switched off, its terminating null included (MAX_PATH).
MAX_PATH = 260
# The command the person runs, as administrator, to switch Windows' long paths on.
_SWITCH_ON = 'Set-ItemProperty -Path "HKLM:\\SYSTEM\\CurrentControlSet\\Control\\FileSystem" -Name LongPathsEnabled -Value 1'


# Card 1007893c108e: CDD reads a file of any path length by its plain path on a machine with Windows' long paths switched
# on (LongPathsEnabled 1); a machine with them off answers that a story test at 262 characters is not there, and a read
# that took that answer read the file as gone (card b32499681082). Each read on such a machine is told how to switch them
# on instead. The setting is faked here: this machine has it on, so its own answer would never be "not there".
with description("a file whose whole path is longer than Windows opens plainly") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.top = Path(SPEC_FOLDERS.made(prefix="long-"))
        self.file = Path(os.path.join(self.top, *["a-folder-deep-in-the-story-tests"] * 8, "show_only_chosen_stages_story.test.md"))

    with after.each:
        self.made.remove()

    with it("should be longer than Windows opens plainly"):
        expect(len(str(self.file))).to(be_above_or_equal(MAX_PATH))

    with context("that Windows answers is not there, on a machine whose long paths are switched off"):
        with before.each:
            self.switched_off = patch.object(file_lines, "LONG_PATHS", LongPathsSetting(lambda: False))
            self.switched_off.start()

        with after.each:
            self.switched_off.stop()

        with it("should refuse the read, naming the file"):
            expect(lambda: FileLines(self.file).lines).to(raise_error(LongPathsSwitchedOff, contain(str(self.file))))

        with it("should give the command that switches them on"):
            expect(lambda: FileLines(self.file).lines).to(raise_error(LongPathsSwitchedOff, contain(_SWITCH_ON)))

        with it("should say Windows reads the setting only once restarted"):
            expect(lambda: FileLines(self.file).lines).to(raise_error(LongPathsSwitchedOff, contain("then restart Windows")))

        with it("should read a missing file whose path is short enough as missing"):
            expect(FileLines(self.top / "story.md").kind).to(equal(PathKind.MISSING))

    with context("that is not there, on a machine whose long paths are switched on"):
        with it("should be read as missing"):
            with patch.object(file_lines, "LONG_PATHS", LongPathsSetting(lambda: True)):
                expect(FileLines(self.file).kind).to(equal(PathKind.MISSING))


# Card 2f5349326f11: a refresh of one file walks the working copy several times, once for each practice and overlay that
# lists its files, and listing every folder of this repository again took a few tenths of a second each time.
with description("a folder the working copy's walk lists") as self:
    with before.each:
        import time

        from harness.graph import file_lines

        self.file_lines = file_lines
        self.top = Path(SPEC_FOLDERS.made(prefix="walked-"))
        (self.top / "shop").mkdir()
        (self.top / "shop" / "cart.py").write_text("class Cart: ...\n", encoding="utf-8")
        (self.top / "build").mkdir()
        (self.top / "build" / "cart.js").write_text("", encoding="utf-8")
        # Each folder was last changed a minute ago, so its listing is kept; one changed in the last moments is listed
        # again until its time settles.
        settled = time.time() - 60
        for folder in (self.top, self.top / "shop", self.top / "build"):
            os.utime(folder, (settled, settled))
        self.listed: list[str] = []
        scandir = os.scandir
        self.scandir = scandir
        # os is one module for the whole process, so shutil.rmtree lists through this too: on Unix it lists a folder by
        # its open descriptor, an int, which is passed through uncounted since the walk lists by path alone.
        file_lines.os.scandir = lambda path=".": (None if isinstance(path, int) else self.listed.append(os.path.basename(path)), scandir(path))[1]

        def walked() -> list[tuple[str, list[str]]]:
            found = []
            for folder, folders, names in file_lines.walk(self.top):
                folders[:] = [name for name in folders if name != "build"]
                found.append((os.path.relpath(folder, self.top), sorted(names)))
            return sorted(found)

        self.walked = walked
        self.first = walked()

    with after.each:
        import shutil

        self.file_lines.os.scandir = self.scandir
        shutil.rmtree(self.top, ignore_errors=True)

    with context("with nothing changed since it was listed"):
        with it("should give each folder's files again without listing any folder again"):
            self.listed.clear()
            expect((self.walked(), self.listed)).to(equal((self.first, [])))

    with context("with a file added to a folder since"):
        with it("should give the file added"):
            (self.top / "shop" / "till.py").write_text("class Till: ...\n", encoding="utf-8")
            expect(self.walked()).to(equal([(".", []), ("shop", ["cart.py", "till.py"])]))

    with context("with a folder added since"):
        with it("should enter the folder added"):
            (self.top / "shop" / "orders").mkdir()
            (self.top / "shop" / "orders" / "order.py").write_text("", encoding="utf-8")
            expect(self.walked()).to(equal([(".", []), ("shop", ["cart.py"]), (os.path.join("shop", "orders"), ["order.py"])]))

    with context("with a folder removed since"):
        with it("should no longer give it"):
            import shutil

            shutil.rmtree(self.top / "shop")
            expect(self.walked()).to(equal([(".", [])]))

    with context("with a folder changed in the last moments"):
        with it("should list it again, since a change in the same tick of the clock leaves its time as it was"):
            (self.top / "shop" / "till.py").write_text("", encoding="utf-8")
            self.walked()
            self.listed.clear()
            self.walked()
            expect(self.listed).to(equal(["shop"]))

    with context("with a folder the walker leaves out"):
        with it("should not enter it"):
            expect(self.first).to(equal([(".", []), ("shop", ["cart.py"])]))


with description("the text of a file that many edits made one after another search") as self:
    with before.each:
        self.file = Path(SPEC_FOLDERS.made()) / "desk.py"
        self.file.write_text("one = 1\n", encoding="utf-8")
        self.read = []
        on_disk = file_lines.bytes_on_disk
        self.disk = patch.object(file_lines, "bytes_on_disk", lambda path: self.read.append(path) or on_disk(path))
        self.disk.start()

    with after.each:
        self.disk.stop()

    with it("should be read from disk once for all of them"):
        with SearchedTexts():
            expect([searched_text(self.file), searched_text(self.file)]).to(equal(["one = 1\n"] * 2))
        expect(self.read).to(equal([self.file]))

    with it("should be read again once one of them wrote the file"):
        texts = FileTexts()
        with SearchedTexts():
            searched_text(self.file)
            texts.of(self.file)
            texts.write(self.file, ["two = 2\n"])
            expect(searched_text(self.file)).to(equal("two = 2\n"))

    with it("should be dropped as they end"):
        with SearchedTexts():
            searched_text(self.file)
        searched_text(self.file)
        expect(self.read).to(equal([self.file] * 2))
