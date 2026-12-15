"""BDD spec for a JSON file its owner reads and writes whole."""

import os
import shutil
from pathlib import Path
from unittest.mock import patch

from expects import be_a, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.json_file import HeldJsonFile, JsonFile, JsonFileBusy, JsonFileUnreadable, KeptJsonFile
from harness.process.answer_reads import ServedAnswers
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.process import file_swap

swap_replace = file_swap._replace


class _OwnersError(JsonFileUnreadable):
    def message(self, path: Path, cause: Exception) -> str:
        return f"{path} needs repair"


with description("a JSON file"):
    with before.each:
        self.path = Path(SPEC_FOLDERS.made(prefix="json-file-")) / "nested" / "settings.json"
        self.file = JsonFile(self.path, _OwnersError)

    with context("that is not there"):
        with it("should read as empty"):
            expect(self.file.read()).to(equal({}))

    with context("that its owner wrote"):
        with before.each:
            self.file.write({"name": "alpha"})

        with it("should read back what was written"):
            expect(self.file.read()).to(equal({"name": "alpha"}))

        with it("should be indented with a closing newline, for a person to read"):
            expect(self.path.read_text(encoding="utf-8")).to(equal('{\n  "name": "alpha"\n}\n'))

        # Several chats' calls write some files at once; each write is swapped in whole, so no reader sees half of one.
        with it("should leave nothing but the file in its folder"):
            expect([path.name for path in self.path.parent.iterdir()]).to(equal(["settings.json"]))

    with context("that its owner writes compact"):
        with it("should be written on one line, for programs to read"):
            JsonFile(self.path, compact=True).write({"name": "alpha", "tags": [1, 2]})
            expect(self.path.read_text(encoding="utf-8")).to(equal('{"name":"alpha","tags":[1,2]}\n'))

    with context("that its owner wrote over"):
        with it("should hold only the last object written"):
            self.file.write({"name": "alpha", "kept": True})
            self.file.write({"name": "beta"})
            expect(self.file.read()).to(equal({"name": "beta"}))

    # A reinstall writes every plugin's manifest again; a file whose text is the same is not touched, so nothing that
    # watches it, such as Claude Code reading a plugin's manifest, has it open while the install swaps it.
    with context("that its owner writes again with the same object"):
        with it("should leave the file as it was"):
            self.file.write({"name": "alpha"})
            written = self.path.stat().st_mtime_ns
            os.utime(self.path, ns=(written - 10**9, written - 10**9))
            self.file.write({"name": "alpha"})
            expect(self.path.stat().st_mtime_ns).to(equal(written - 10**9))

    # Windows refuses the swap while another process reads the file for a moment, as a watcher does after each write.
    with context("that another process holds open for a moment"):
        with it("should still be written"):
            self.file.write({"name": "alpha"})
            swaps = iter([PermissionError(5, "Access is denied")])

            def refused_once(staged, target):
                failure = next(swaps, None)
                if failure is not None:
                    raise failure
                swap_replace(staged, target)

            with patch("harness.process.file_swap._replace", side_effect=refused_once):
                self.file.write({"name": "beta"})
            expect(self.file.read()).to(equal({"name": "beta"}))

    # Windows refuses a read for the moment another process swaps the file in; read as empty, the owner would save
    # its next change over everything the file held.
    with context("that another process is swapping in for a moment"):
        with it("should still be read"):
            self.file.write({"name": "alpha"})
            text = self.path.read_text(encoding="utf-8")
            with patch("harness.installation.json_file.JsonFile._read_letting_swaps", side_effect=[PermissionError(13, "Permission denied"), text]):
                expect(self.file.read()).to(equal({"name": "alpha"}))

    with context("that a person saved with a byte-order mark"):
        with it("should read the object after the mark"):
            self.path.parent.mkdir(parents=True)
            self.path.write_text('{"name": "alpha"}', encoding="utf-8-sig")
            expect(self.file.read()).to(equal({"name": "alpha"}))

    with context("that is cut off half way"):
        with it("should raise its owner's kind of unreadable error"):
            self.path.parent.mkdir(parents=True)
            self.path.write_text('{"name": "al', encoding="utf-8")
            expect(lambda: self.file.read()).to(raise_error(_OwnersError))

    with context("that a caller holds for a change"):
        with before.each:
            self.hold = self.file.held()
            self.hold.__enter__()

        with after.each:
            self.hold.__exit__(None, None, None)

        with it("should refuse another caller's hold once its wait is over, naming the file"):
            with patch("harness.installation.json_file._HOLD_SECONDS", 0):
                expect(lambda: JsonFile(self.path).held().__enter__()).to(raise_error(JsonFileBusy, contain(str(self.path))))

        with it("should still be read and written by its holder"):
            self.file.write({"name": "alpha"})
            expect(self.file.read()).to(equal({"name": "alpha"}))

    with context("that a caller held for a change and let go"):
        with it("should be held by the next caller"):
            first = self.file.held()
            with first:
                self.file.write({"name": "alpha"})
            second = JsonFile(self.path).held()
            with second:
                expect(self.file.read()).to(equal({"name": "alpha"}))

    with context("that holds something other than an object"):
        with before.each:
            self.path.parent.mkdir(parents=True)
            self.path.write_text("[1, 2]", encoding="utf-8")

        with it("should raise its owner's kind of unreadable error"):
            expect(lambda: self.file.read()).to(raise_error(_OwnersError, contain("needs repair")))

        with it("should be an unreadable JSON file"):
            try:
                self.file.read()
            except JsonFileUnreadable as failure:
                expect(failure).to(be_a(_OwnersError))


with description("a JSON file held between reads"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="held-json-"))
        self.path = self.folder / "session.json"
        JsonFile(self.path).write({"stage": "Discovery"})
        self.held = HeldJsonFile(JsonFile(self.path))
        self.held.read()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that another process writes over"):
        with it("should read what the other process wrote"):
            JsonFile(self.path).write({"stage": "Specification", "stage_mark": "done"})
            expect(self.held.read()).to(equal({"stage": "Specification", "stage_mark": "done"}))

    with context("that a reader changes what it was given"):
        with it("should keep what the file holds"):
            self.held.read()["stage"] = "Implementation"
            expect(self.held.read()).to(equal({"stage": "Discovery"}))

    with context("that its owner writes"):
        with it("should read back what was written"):
            self.held.write({"stage": "Implementation"})
            expect(self.held.read()).to(equal({"stage": "Implementation"}))

    with context("that is deleted"):
        with it("should read as empty"):
            self.path.unlink()
            expect(self.held.read()).to(equal({}))


class _Answers:
    """The answers a reader gives, as a session's sessions count them: the one being given, none while it gives none."""

    def __init__(self) -> None:
        self.current: int | None = 1


with description("a JSON file held for the answer its reader gives"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="held-json-"))
        self.path = self.folder / "config.json"
        JsonFile(self.path).write({"practice_folders": {"stories": "docs"}})
        self.answers = _Answers()
        self.held = HeldJsonFile(JsonFile(self.path), self.answers)
        self.held.read()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that another process writes over while one answer is given"):
        with it("should read what the answer first read, checking the file once for it"):
            JsonFile(self.path).write({"practice_folders": {"stories": "elsewhere"}})
            expect(self.held.read()).to(equal({"practice_folders": {"stories": "docs"}}))

        with it("should read what the other process wrote in the next answer"):
            JsonFile(self.path).write({"practice_folders": {"stories": "elsewhere"}})
            self.answers.current = 2
            expect(self.held.read()).to(equal({"practice_folders": {"stories": "elsewhere"}}))

    with context("that another holder of the same file writes while the process gives an answer"):
        with it("should read what that holder wrote, the write beginning a new answer"):
            served = ServedAnswers()
            served.begin()
            held = HeldJsonFile(JsonFile(self.path), served)
            held.read()
            HeldJsonFile(JsonFile(self.path), served).write({"practice_folders": {"stories": "written"}})
            expect(held.read()).to(equal({"practice_folders": {"stories": "written"}}))

    with context("whose reader gives no answer"):
        with it("should check the file on every read"):
            self.answers.current = None
            JsonFile(self.path).write({"practice_folders": {"stories": "elsewhere"}})
            expect(self.held.read()).to(equal({"practice_folders": {"stories": "elsewhere"}}))


# Card d81405192281: every robot polls a chat's prompt queue, and each read of its file parsed it again, holding the
# interpreter and the file while every other call of the cdd server waited.
with description("a JSON file parsed once for every reader in the process"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="kept-json-"))
        self.path = self.folder / "prompt-queue.json"
        JsonFile(self.path).write({"robot": "Bolt"})
        KeptJsonFile(self.path).read()
        reads = JsonFile._read_letting_swaps
        self.reads = []
        self.counting = patch.object(JsonFile, "_read_letting_swaps", autospec=True, side_effect=lambda file, encoding: (self.reads.append(file.path), reads(file, encoding))[1])
        self.counting.start()

    with after.each:
        self.counting.stop()
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that many readers read, unchanged"):
        with it("should read the file once"):
            for _reader in range(6):
                KeptJsonFile(self.path).read()
            expect(self.reads).to(equal([]))

    with context("that another writer writes over at once with as many bytes"):
        with it("should read what the other writer wrote"):
            JsonFile(self.path).write({"robot": "Volt"})
            expect(KeptJsonFile(self.path).read()).to(equal({"robot": "Volt"}))

    with context("that a reader changes what it was given"):
        with it("should keep what the file holds"):
            KeptJsonFile(self.path).read()["robot"] = "Volt"
            expect(KeptJsonFile(self.path).read()).to(equal({"robot": "Bolt"}))

    with context("that its owner writes again with the object it holds"):
        with it("should leave the file as it was without reading it again"):
            version = KeptJsonFile(self.path).version
            KeptJsonFile(self.path).write({"robot": "Bolt"})
            expect((KeptJsonFile(self.path).version, self.reads)).to(equal((version, [])))

    with context("that is deleted"):
        with it("should read as empty"):
            self.path.unlink()
            expect(KeptJsonFile(self.path).read()).to(equal({}))
