"""A session's record: its session.json read into typed fields, an older file upgraded as it is read, and the fields an
owner outside the session keeps there changed by that owner alone."""
import json
import os
import threading
from unittest.mock import patch

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.json_file import JsonFile, JsonFileUnreadable
from harness.process.file_swap import FileSwap
from space.session import Sessions
from space.session.session_record import RecordChanges, SessionFieldOwnedError, SessionRecordMissingError
from space.session.spec_support.throwaway_project import ThrowawayProject

# Seed: a session.json as a server before the typed record wrote it: a practice's on-switch and formats under
# ``practices``, its roots and file names apart under ``outputs``, and the checkout's folder it never read; and a root a
# person chose for a practice and roots for a fidelity, as a session kept them before the repository's config named
# where each practice writes.
_OLD_SHAPE = {
    "name": "refund-order",
    "title": "Refund an order",
    "stage": "Specification",
    "stage_mark": "done",
    "repo_path": "C:/somewhere",
    "practices": {"stories": {"enabled": False, "root": "docs/stories", "formats": {"story_map": "drawio", "scenarios": ["markdown", "python"]}}},
    "outputs": {"stories": {"root": "docs/stories", "scenarios": {"roots": ["story_tests/refund", "story_tests/returns"]}, "story_map": {"root": ".context", "markdown": "refund-map.md"}}},
}


with description("a session's record") as self:
    with before.each:
        self.project = ThrowawayProject()
        folder = self.project.root / ".sessions" / "refund-order"
        folder.mkdir(parents=True)
        self.file = folder / "session.json"
        self.file.write_text(json.dumps(_OLD_SHAPE), encoding="utf-8")
        self.session = Sessions(self.project.root).named("refund-order")

    with after.each:
        self.project.close()

    with context("kept in the shape an older server wrote"):
        with it("should read the practice as turned off"):
            expect(self.session.record.fields.practice("stories").enabled).to(equal(False))

        with it("should read a format kept as one word as a list of one"):
            expect(self.session.record.fields.practice("stories").fidelity("story_map").formats).to(equal(["drawio"]))

        with it("should read the file name chosen for a format"):
            expect(self.session.record.fields.practice("stories").fidelity("story_map").file_names).to(equal({"markdown": "refund-map.md"}))

        with context("that is saved again"):
            with before.each:
                self.session.record.update(lambda fields: setattr(fields, "title", "Refund an order in full"), "title")
                self.saved = json.loads(self.file.read_text(encoding="utf-8"))

            with it("should keep each practice's state in one entry, with no root for the practice or its fidelities"):
                expect(self.saved["practices"]["stories"]).to(equal({
                    "enabled": False,
                    "fidelities": {
                        "story_map": {"formats": ["drawio"], "file_names": {"markdown": "refund-map.md"}},
                        "scenarios": {"formats": ["markdown", "python"]},
                    },
                }))

            with it("should keep no outputs and no repository path"):
                expect([key in self.saved for key in ("outputs", "repo_path")]).to(equal([False, False]))

            with it("should keep the board's stage and mark where they were"):
                expect((self.saved["stage"], self.saved["stage_mark"])).to(equal(("Specification", "done")))

    # CDR 0006 (card 28183cbcaed7): a Claude Whiteboard board and a Claude Design canvas are both one format,
    # claude_artifact, and the canvas group went with them.
    # Card 19c7d566207b: the master format a person made is the master of every fidelity, kept once in session.json.
    with context("whose guidance selection has no master format, as an older server wrote it"):
        with it("should read no master format"):
            expect(self.session.record.fields.guidance.master_format).to(equal(""))

    with context("whose guidance selection has the diagram made the master"):
        with before.each:
            self.session.record.update(lambda fields: setattr(fields.guidance, "master_format", "diagram"), "guidance master diagram made")

        with it("should read it back from session.json"):
            expect(Sessions(self.project.root).named("refund-order").record.fields.guidance.master_format).to(equal("diagram"))

    # Card 19c7d566207b: each fidelity keeps the master its formats were last drawn from, so a master changed since
    # is seen when the session is aligned again.
    with context("whose fidelity no master has drawn yet"):
        with it("should read that it was drawn from no master"):
            expect(self.session.record.fields.practice("stories").fidelity("story_map").drawn_from).to(equal(""))

    with context("whose fidelity was last drawn from the diagram"):
        with before.each:
            self.session.record.update(lambda fields: setattr(fields.practice("stories").fidelity("story_map"), "drawn_from", "diagram"), "story_map drawn from diagram")

        with it("should read it back from session.json"):
            expect(Sessions(self.project.root).named("refund-order").record.fields.practice("stories").fidelity("story_map").drawn_from).to(equal("diagram"))

    with context("keeping the formats a Claude artifact replaced"):
        with before.each:
            self.file.write_text(json.dumps({"name": "refund-order", "practices": {
                "stories": {"fidelities": {"story_map": {"formats": ["markdown", "drawio", "whiteboard"]}}},
                "ux": {"fidelities": {"mockup": {"formats": ["html", "claude_design", "canvas"]}}},
            }, "guidance": {"chips": {"diagram": True, "canvas": False}}}), encoding="utf-8")
            self.session = Sessions(self.project.root).named("refund-order")

        with it("should read a whiteboard as a Claude artifact"):
            expect(self.session.record.fields.practice("stories").fidelity("story_map").formats).to(equal(["markdown", "drawio", "claude_artifact"]))

        with it("should read a design canvas and the canvas group as one Claude artifact"):
            expect(self.session.record.fields.practice("ux").fidelity("mockup").formats).to(equal(["html", "claude_artifact"]))

        with it("should keep no chip of the canvas group"):
            expect(self.session.record.fields.guidance.chips).to(equal({"diagram": True}))

    # Card 49ff5963d921: at UX's mockup the Claude artifact is the design canvas, so a whiteboard chosen there before CDR
    # 0006 names a board the mockup no longer draws, and reading it as a Claude artifact switched the design canvas on.
    with context("that chose a whiteboard at UX's mockup, whose Claude artifact is now the design canvas"):
        with before.each:
            self.file.write_text(json.dumps({"name": "refund-order", "practices": {
                "ux": {"fidelities": {"ia": {"formats": ["json", "whiteboard"]}, "mockup": {"formats": ["html", "drawio", "whiteboard"]}}},
            }}), encoding="utf-8")
            self.session = Sessions(self.project.root).named("refund-order")
            self.read = self.session.record.fields

        with it("should leave the whiteboard out of the mockup's formats"):
            expect(self.read.practice("ux").fidelity("mockup").formats).to(equal(["html", "drawio"]))

        with it("should still read the information architecture's whiteboard as its Claude artifact"):
            expect(self.read.practice("ux").fidelity("ia").formats).to(equal(["json", "claude_artifact"]))

        with it("should say in the session log that the mockup's whiteboard was left out"):
            expect(self.session.log.path.read_text(encoding="utf-8")).to(contain("whiteboard chosen for ux mockup"))

        with it("should write session.json without it, so the log says so once"):
            expect(json.loads(self.file.read_text(encoding="utf-8"))["practices"]["ux"]["fidelities"]["mockup"]["formats"]).to(equal(["html", "drawio"]))

    with context("that pressed the canvas group's chip with the diagram group's off"):
        with before.each:
            self.file.write_text(json.dumps({"name": "refund-order", "guidance": {"chips": {"diagram": False, "markdown": True, "canvas": True}}}), encoding="utf-8")
            self.session = Sessions(self.project.root).named("refund-order")

        with it("should press the diagram group's chip, which offers the design canvas now"):
            expect(self.session.record.fields.guidance.chips).to(equal({"diagram": True, "markdown": True}))

    with context("whose board fields the board changes"):
        with before.each:
            self.session.record.extra("ticket").save(stage="Discovery", stage_mark="")

        with it("should keep them at the top of session.json"):
            expect(json.loads(self.file.read_text(encoding="utf-8"))["stage"]).to(equal("Discovery"))

        with it("should refuse the board a field of the session's own"):
            expect(lambda: self.session.record.extra("ticket").save(title="Taken")).to(raise_error(SessionFieldOwnedError))

    with context("whose checkout records the chat a person assigned"):
        with before.each:
            self.session.checkout.assign_chat("picked")

        with it("should answer that chat"):
            expect(self.session.checkout.assigned_chat).to(equal("picked"))

        with it("should keep it in session.json as chat"):
            expect(json.loads(self.file.read_text(encoding="utf-8"))["chat"]).to(equal("picked"))

    # git and the board list branches by their short name, so a branch recorded by its full ref names the same branch.
    with context("whose checkout recorded its branch by its full ref"):
        with before.each:
            self.session.record.update(lambda fields: setattr(fields, "branch", "refs/heads/claude/refund-order-cef4bc"), "branch")

        with it("should read the branch by its short name"):
            expect(self.session.record.fields.branch).to(equal("claude/refund-order-cef4bc"))

    # Two chats changing one session's record at once each read it, changed it and wrote it with nothing held, so the
    # later write dropped the earlier change. The real processes are in session_record_processes_heavy_spec.py.
    with context("changed by two callers at the same moment, each through its own sessions"):
        with before.each:
            def tag(word):
                Sessions(self.project.root).named("refund-order").add_tag(word)

            callers = [threading.Thread(target=tag, args=(word,)) for word in ("urgent", "billing", "refund", "legal")]
            for caller in callers:
                caller.start()
            for caller in callers:
                caller.join()

        with it("should keep every caller's change"):
            expect(sorted(json.loads(self.file.read_text(encoding="utf-8"))["tags"])).to(equal(["billing", "legal", "refund", "urgent"]))

    with context("changed while another change holds it"):
        with it("should wait for that change, and keep both"):
            def held_change(fields):
                waiting.start()
                fields.title = "Refund in full"

            waiting = threading.Thread(target=lambda: Sessions(self.project.root).named("refund-order").add_tag("urgent"))
            self.session.record.update(held_change, "title")
            waiting.join()
            saved = json.loads(self.file.read_text(encoding="utf-8"))
            expect((saved["title"], saved["tags"])).to(equal(("Refund in full", ["urgent"])))

    with context("whose file a writer killed partway left half written"):
        with before.each:
            self.half = '{"name": "refund-order", "title": "Refund an or'
            self.file.write_text(self.half, encoding="utf-8")

        with it("should refuse a change, naming the file"):
            expect(lambda: self.session.add_tag("urgent")).to(raise_error(JsonFileUnreadable, contain("session.json")))

        with it("should leave the file as it is, never written over as if it were empty"):
            try:
                self.session.add_tag("urgent")
            except JsonFileUnreadable:
                pass
            expect(self.file.read_text(encoding="utf-8")).to(equal(self.half))

    with context("with the text a killed writer staged still beside its file"):
        with it("should change the file itself and keep what it held"):
            self.file.with_name("session.json.4242.1.tmp").write_text('{"name": "refund-or', encoding="utf-8")
            self.session.add_tag("urgent")
            saved = json.loads(self.file.read_text(encoding="utf-8"))
            expect((saved["title"], saved["tags"])).to(equal(("Refund an order", ["urgent"])))


    # Card 88aa6797c93a: a move of several tickets checks each session.json before it writes any. The check read the
    # record past this answer's reads and kept nothing, and a file that was not there read as empty, so a child whose
    # session.json had gone passed it and its move wrote a new file holding only the board's fields.
    with context("checked before a change of several sessions writes any"):
        with it("should pass a file it can read"):
            self.session.record.fields
            self.session.record.refuse_unreadable()

        with it("should refuse a file a killed writer left half written, naming it"):
            self.session.record.fields
            self.file.write_text('{"name": "refund-or', encoding="utf-8")
            expect(lambda: self.session.record.refuse_unreadable()).to(raise_error(JsonFileUnreadable, contain("session.json")))

        with it("should refuse a file removed since the session was read, naming the session"):
            self.session.record.fields
            self.file.unlink()
            expect(lambda: self.session.record.refuse_unreadable()).to(raise_error(SessionRecordMissingError, contain("refund-order")))

        # Main is listed on the board before anything is saved in it, so it has no session.json to read yet.
        with it("should pass main before anything is saved in it"):
            Sessions(self.project.root).named("main").record.refuse_unreadable()

    # Card f35388ae2983: a write of several session.json files that failed put back those written before it one by one
    # and stopped at the first it could not put back, leaving the earlier ones changed and the write's own failure
    # hidden behind the put back's.
    with context("written with the records of other sessions as one"):
        with before.each:
            self.records = {name: self._seeded(name) for name in ("a-refund", "B-refund", "c-refund")}

        def _seeded(self, name):
            folder = self.project.root / ".sessions" / name
            folder.mkdir(parents=True)
            (folder / "session.json").write_text(json.dumps({"name": name, "title": name}), encoding="utf-8")
            return Sessions(self.project.root).named(name).record

        def _changes(self, names):
            return RecordChanges([self.records[name].change(lambda fields: fields.raw.update(stage="Specification"), "stage") for name in names])

        def _text(self, name):
            return (self.project.root / ".sessions" / name / "session.json").read_text(encoding="utf-8")

        with context("that one cannot write, after one it then cannot put back"):
            with before.each:
                self.before = {name: self._text(name) for name in self.records}
                unwritable, stuck = (self.project.root / ".sessions" / name / "session.json" for name in ("c-refund", "B-refund"))
                written, put_back = JsonFile.write, FileSwap.write_bytes

                def write(file, json_object):
                    if file.path == unwritable:
                        raise PermissionError(f"{file.path} is held open by another program")
                    return written(file, json_object)

                def write_bytes(swap, data):
                    if swap._target == stuck:
                        raise PermissionError(f"{swap._target} was taken hold of by another program")
                    return put_back(swap, data)

                with patch.object(JsonFile, "write", write), patch.object(FileSwap, "write_bytes", write_bytes):
                    try:
                        self._changes(["a-refund", "B-refund", "c-refund"]).write()
                    except PermissionError as refused:
                        self.refusal = refused

            with it("should raise the write's own failure"):
                expect(str(self.refusal)).to(contain("c-refund"))

            with it("should add a note naming each file it could not put back"):
                expect(getattr(self.refusal, "__notes__", [])).to(equal([f"{self.project.root / '.sessions' / 'B-refund' / 'session.json'} was not put back: {self.project.root / '.sessions' / 'B-refund' / 'session.json'} was taken hold of by another program"]))

            with it("should still put back every other file written before it"):
                expect(self._text("a-refund")).to(equal(self.before["a-refund"]))

        # Windows names one file in any capitals, so two writers whose paths differ only in capitals would hold the same
        # files in two orders and wait on each other.
        with context("that holds its files before it changes any"):
            with it("should hold them in the order of their paths as the file system compares them"):
                held, hold = [], JsonFile.held

                def recorded(file):
                    held.append(file.path.parent.name)
                    return hold(file)

                with patch.object(JsonFile, "held", recorded):
                    self._changes(["B-refund", "a-refund"]).write()
                expect(held).to(equal(["a-refund", "B-refund"] if os.name == "nt" else ["B-refund", "a-refund"]))
