"""The change log of a knowledge graph: every edit kept the moment it is made, with where each format has written up to."""

import json
import os
import shutil
import threading
import time
from contextlib import AbstractContextManager
from pathlib import Path

from expects import be_a, be_false, be_true, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.graph.edit_in_log import EditProcess, FileWrite
from harness.graph.change_log import ChangeLog, ChangeLogUnreadable, ChangeSource, EditTurn, FidelityFormat, NodeChange
from space.session.spec_support.spec_folders import SPEC_FOLDERS


# How long a spec waits at most for another thread, which answers at once unless the spec fails.
_WAIT_SECONDS = 10

MARKDOWN = FidelityFormat("stories", "story_map", "markdown")
DRAWIO = FidelityFormat("stories", "story_map", "drawio")
SCENARIOS_DRAWIO = FidelityFormat("stories", "scenarios", "drawio")
MODEL_DRAWIO = FidelityFormat("ddd", "model", "drawio")


def _from_another_thread(act):
    """What act gives, or the error it raises, run on a thread of its own."""
    outcome = {}

    def run():
        try:
            outcome["value"] = act()
        except Exception as error:
            outcome["error"] = error

    thread = threading.Thread(target=run)
    thread.start()
    thread.join()
    return outcome


def _held_until(turn: EditTurn, held: threading.Event, let_go: threading.Event) -> None:
    """Hold turn until let_go is set, saying it is held with held, as a synch holds it while it writes."""
    with turn:
        held.set()
        let_go.wait(_WAIT_SECONDS)


def _until(happened) -> None:
    """Wait for happened to answer true, a tenth of a second at most."""
    deadline = time.monotonic() + 0.1
    while not happened() and time.monotonic() < deadline:
        time.sleep(0.001)


class _LastPositionsCounted(ChangeLog):
    """A change log counting how often its last position is read, so a call that spins on it shows."""

    reads = 0

    @property
    def last_position(self) -> int:
        self.reads += 1
        return super().last_position


def _change(name: str, practice: str = "stories") -> NodeChange:
    return NodeChange("stories.Epic", "orders", ".context/story-map.md", "rename", {"name": name}, ChangeSource.UI, practice=practice)


with description("the change log a graph keeps its edits in"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.file = self.folder / "change-log.jsonl"
        self.log = ChangeLog(self.file)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a node renamed, then the node above it moved, and renamed there"):
        with before.each:
            for path, operation, arguments in (("orders/pay", "rename", {"name": "Settle"}), ("orders", "move_under", {"parent": "sales"}), ("sales/orders", "rename", {"name": "Purchases"})):
                self.log.append(NodeChange("stories.Epic", path, ".context/story-map.md", operation, arguments, practice="stories"))

        with it("should give each path the node held before, the latest first"):
            expect(self.log.former_paths("stories", "sales/purchases/settle")).to(equal(["sales/orders/settle", "orders/settle", "orders/pay"]))

        with it("should give a node beside it the paths the node above them held alone"):
            expect(self.log.former_paths("stories", "sales/purchases/ship")).to(equal(["sales/orders/ship", "orders/ship"]))

        with it("should give none for a node of another practice, or one nothing renamed or moved"):
            expect([self.log.former_paths("ddd", "sales/purchases"), self.log.former_paths("stories", "sales/returns")]).to(equal([[], []]))

        with it("should follow a rename made since it was asked last"):
            self.log.former_paths("stories", "sales/purchases")
            self.log.append(NodeChange("stories.Epic", "sales/purchases", ".context/story-map.md", "rename", {"name": "Buying"}, practice="stories"))
            expect(self.log.former_paths("stories", "sales/buying")).to(equal(["sales/purchases", "sales/orders", "orders"]))

        # Card c03d9fe96bb4: a drawing of the story map asked the log for each story's former paths, and each ask looked
        # at the log's file on disk again, 3,706 looks and 6.9 s for one render of this repository's story map.
        with it("should give them read once for a caller that asks of many nodes"):
            expect(self.log.former_paths_now("stories").of("sales/purchases/settle")).to(equal(["sales/orders/settle", "orders/settle", "orders/pay"]))

        # Card 5fa31c1a5773: a story test still naming a story as the map did before its rename is read at the old path.
        with it("should tell a path a change took a node, or the node above it, away from"):
            former = self.log.former_paths_now("stories")
            expect([former.left_behind("orders/pay"), former.left_behind("sales/orders/ship"), former.left_behind("sales/purchases")]).to(equal([True, True, False]))

        with it("should tell a folder that a path left behind lies under"):
            former = self.log.former_paths_now("stories")
            expect([former.left_at_or_under("sales"), former.left_at_or_under("returns")]).to(equal([True, False]))

        # Card 19fe98ce08cd: a story renamed, then its epic renamed, its story test moved to the epic's new folder still
        # naming the story as it was.
        with it("should tell a path a change took a node away from, named under the latest name of the node above it"):
            former = self.log.former_paths_now("stories")
            expect([former.left_behind("sales/purchases/pay"), former.left_behind("sales/purchases/settle")]).to(equal([True, False]))

        with it("should tell a folder, by the latest name of a node, that a path left behind lies under"):
            expect(self.log.former_paths_now("stories").left_at_or_under("sales/purchases")).to(equal(True))

    with it("should hold no change before an edit"):
        expect(self.log.last_position).to(equal(0))

    with context("that an edit is appended"):
        with before.each:
            self.logged = self.log.append(_change("Orders"))

        with it("should give the change the next position"):
            expect(self.logged.position).to(equal(1))

        with it("should keep the change on disk, read back by another log of the file"):
            expect(ChangeLog(self.file).after(0)).to(equal([self.logged]))

        with it("should count the change as one a format has not written"):
            expect(self.log.behind(MARKDOWN)).to(equal(1))

        with context("that a format passed it"):
            with before.each:
                self.log.passed(MARKDOWN, 1)

            with it("should hold the format's place on disk"):
                expect(ChangeLog(self.file).position_of(MARKDOWN)).to(equal(1))

            with it("should count the format caught up"):
                expect(self.log.behind(MARKDOWN)).to(equal(0))

            with context("that a later change is passed and the first passed again, as a synch replaying it does"):
                with before.each:
                    self.log.append(_change("Invoices"))
                    self.log.passed(MARKDOWN, 2)
                    self.log.passed(MARKDOWN, 1)

                with it("should keep the format at the later change, read back too"):
                    expect(ChangeLog(self.file).position_of(MARKDOWN)).to(equal(2))

        with context("that one fidelity's format passed it while another fidelity's has it switched off"):
            with before.each:
                self.log.passed(DRAWIO, 1)

            with it("should count the change behind for the fidelity that has not written it"):
                expect(self.log.behind(SCENARIOS_DRAWIO)).to(equal(1))

            with it("should answer the format's lowest position from the fidelities that wrote it"):
                expect(self.log.lowest_position_of("drawio")).to(equal(1))

        with context("that another practice's change follows it"):
            with before.each:
                self.log.append(_change("Order", practice="ddd"))

            with it("should count only its own practice's changes behind for a fidelity's format"):
                expect(self.log.behind(DRAWIO)).to(equal(1))

            with it("should count the other practice's change behind for that practice's fidelity"):
                expect(self.log.behind(MODEL_DRAWIO)).to(equal(1))

        with context("that its edit refused it"):
            with before.each:
                self.log.withdraw(self.logged)

            with it("should hold it no more, read back too"):
                expect(ChangeLog(self.file).after(0)).to(equal([]))

            with it("should say so of it, read back too"):
                read_back = ChangeLog(self.file)
                read_back.after(0)
                expect([log.is_withdrawn(self.logged) for log in (self.log, read_back)]).to(equal([True, True]))

            with it("should say so of it still once the log was trimmed and its file read again"):
                self.log.trim_to(0)
                self.file.write_text(self.file.read_text(encoding="utf-8") + "\n", encoding="utf-8", newline="\n")
                self.log.after(0)
                expect(self.log.is_withdrawn(self.logged)).to(equal(True))

            # A change of a log that replaced this one was taken for the withdrawn change of its position, so no format
            # wrote it and nobody was told.
            with it("should not say so of the change at its position in a log that replaced this one"):
                self.file.unlink()
                again = self.log.append(_change("Refunds"))
                expect([again.position, self.log.is_withdrawn(again)]).to(equal([1, False]))

            with it("should give the next change a position never given"):
                expect(self.log.append(_change("Payments")).position).to(equal(2))

        with context("that a format failed to write it"):
            with before.each:
                self.log.failed("drawio", "drawio cannot write it", self.folder / "story-map.drawio", 1)

            with it("should say what failed"):
                expect(self.log.state_of(DRAWIO, True).failure).to(equal("drawio cannot write it"))

            # Card 538f6faa5e6e: a format told failed at a change is told no second time for it.
            with it("should say the change it failed at, and the file"):
                expect(self.log.failures_at("drawio")).to(equal({1: self.folder / "story-map.drawio"}))

            with it("should cover only the change it failed at"):
                expect([self.log.failure_covers("drawio", position) for position in (1, 2)]).to(equal([True, False]))

            with it("should say the failure recorded again"):
                self.log.failed("drawio", "drawio still cannot write it", self.folder / "story-map.drawio", 1)
                expect(self.log.failure_of("drawio")).to(equal("drawio still cannot write it"))

            with it("should forget the failure once the format passes the change"):
                self.log.passed(DRAWIO, 1)
                expect(self.log.failure_of("drawio")).to(equal(""))

        # Card 5c6e41f3dd59: a failure recorded again at the batch's first change covered that change alone.
        with context("that a format failed to write it and the changes of its batch after it"):
            with before.each:
                self.drawing = self.folder / "story-map.drawio"
                self.covered = lambda positions: [self.log.failure_covers("drawio", position) for position in positions]
                self.log.failed("drawio", "drawio cannot write it", self.drawing, 1, through=3)

            with it("should cover each change of the batch and no change after it"):
                expect(self.covered([1, 2, 3, 4])).to(equal([True, True, True, False]))

            with it("should cover the same changes once the failure is recorded again at the batch's first change"):
                self.log.failed("drawio", "drawio still cannot write it", self.drawing, 1)
                expect(self.covered([1, 2, 3, 4])).to(equal([True, True, True, False]))

            with it("should cover the batch's changes still once a later change fails too, and say what failed first"):
                self.log.failed("drawio", "drawio cannot write the next", self.drawing, 4)
                expect((self.covered([1, 2, 3, 4]), self.log.failure_of("drawio"))).to(equal(([True] * 4, "drawio cannot write it")))

        with context("that it is trimmed to a position every format holds"):
            with before.each:
                self.log.append(_change("Payments"))
                self.log.passed(MARKDOWN, 1)
                self.log.trim_to(1)

            with it("should keep only the changes after it, read back too"):
                expect([change.position for change in ChangeLog(self.file).after(0)]).to(equal([2]))

            with it("should keep each fidelity's format's position, read back too"):
                expect(ChangeLog(self.file).position_of(MARKDOWN)).to(equal(1))

            with it("should keep the last position given"):
                expect(ChangeLog(self.file).last_position).to(equal(2))

        # A save trims the log to what every active format holds, each held back by the first change of its own
        # practice it has not written, so a format of another practice never holds this practice's changes in the log.
        with context("with a second change, which one format of its practice has written and the other not"):
            with before.each:
                self.log.append(_change("Payments"))
                self.log.passed(MARKDOWN, 2)
                self.log.passed(DRAWIO, 1)

            with it("should hold the log back, for the format that waits, to the change before the one it waits for"):
                expect(self.log.held_by(DRAWIO)).to(equal(1))

            with it("should hold none of it back for the format that wrote both"):
                expect(self.log.held_by(MARKDOWN)).to(equal(2))

            with it("should hold none of it back for a format of another practice, which writes neither"):
                expect(self.log.held_by(MODEL_DRAWIO)).to(equal(2))

        with context("that another server appended a change to its file since it read it, as a restarted server does"):
            with before.each:
                self.log.after(0)
                ChangeLog(self.file).append(_change("Refunds"))
                self.log.trim_to(1)

            with it("should keep the other server's change when it is trimmed"):
                expect([change.arguments["name"] for change in ChangeLog(self.file).after(1)]).to(equal(["Refunds"]))

        with context("whose file is deleted, as a session's folder taken away between two runs is"):
            with before.each:
                self.log.failed("drawio", "drawio could not write it", self.file, 1)
                self.file.unlink()

            with it("should hold no change"):
                expect(self.log.after(0)).to(equal([]))

            with it("should count no change a format has not written"):
                expect(self.log.behind(MARKDOWN)).to(equal(0))

            with it("should hold no failed write"):
                self.log.after(0)
                expect(self.log.failure_of("drawio")).to(equal(""))

            with it("should give the next edit the first position"):
                expect(self.log.append(_change("Refunds")).position).to(equal(1))

        with context("whose file is replaced by another log's"):
            with before.each:
                self.file.unlink()
                ChangeLog(self.file).append(_change("Refunds"))

            with it("should hold the changes the new file keeps"):
                expect([change.arguments["name"] for change in self.log.after(0)]).to(equal(["Refunds"]))

        with context("that another server appended a change to its file since it read it"):
            with before.each:
                self.log.after(0)
                ChangeLog(self.file).append(_change("Refunds"))

            with it("should hold both changes"):
                expect([change.arguments["name"] for change in self.log.after(0)]).to(equal(["Orders", "Refunds"]))

    with context("that holds its passes while three changes are passed, as a batch of edits does"):
        with before.each:
            self.told = []
            self.held = self.log.passes_held(lambda written, position: self.told.append(position))
            self.passes = self.held.__enter__()
            for name in ("Orders", "Invoices", "Refunds"):
                self.log.passed(MARKDOWN, self.log.append(_change(name)).position)

        with after.each:
            self.held.__exit__(None, None, None)

        with it("should move the format's place at once"):
            expect(self.log.position_of(MARKDOWN)).to(equal(3))

        with it("should keep nothing of the passes on disk yet"):
            expect(ChangeLog(self.file).position_of(MARKDOWN)).to(equal(0))

        with it("should tell each pass as it is made"):
            expect(self.told).to(equal([1, 2, 3]))

        with context("that are no longer held"):
            with before.each:
                self.held.__exit__(None, None, None)

            with it("should keep the last pass on disk"):
                expect(ChangeLog(self.file).position_of(MARKDOWN)).to(equal(3))

        with context("that put one back, as a file changed by hand from its second change"):
            with before.each:
                self.passes.put_back(MARKDOWN, [2])
                self.held.__exit__(None, None, None)

            with it("should leave the format waiting for the changes after it"):
                expect(self.log.behind(MARKDOWN)).to(equal(2))

            with it("should keep that place on disk"):
                expect(ChangeLog(self.file).position_of(MARKDOWN)).to(equal(1))

    with context("that a format took a change while it waits for an earlier one"):
        with before.each:
            for name in ("Orders", "Invoices", "Refunds"):
                self.log.append(_change(name))
            self.log.took(MARKDOWN, 2)

        with it("should hold the change as taken"):
            expect(self.log.has_taken(MARKDOWN, 2)).to(equal(True))

        with it("should keep it on disk, read back by another log of the file"):
            expect(ChangeLog(self.file).has_taken(MARKDOWN, 2)).to(equal(True))

        with it("should not hold it as taken by another fidelity's format"):
            expect(self.log.has_taken(SCENARIOS_DRAWIO, 2)).to(equal(False))

        with it("should keep it when the log is trimmed below it"):
            self.log.trim_to(1)
            expect(ChangeLog(self.file).has_taken(MARKDOWN, 2)).to(equal(True))

    # GitHub #249: TypeScript chosen for the scenarios was written every change of the log from the first.
    with context("that a format is chosen on once its files are there, two changes after the log began"):
        with before.each:
            self.log.append(_change("Orders"))
            self.log.append(_change("Invoices"))
            self.log.failed("markdown", "no Epic is called so", self.file, 1)
            self.log.follow_from_now(MARKDOWN)

        with it("should hold no change waiting for the format, read back too"):
            expect([log.behind(MARKDOWN) for log in (self.log, ChangeLog(self.file))]).to(equal([0, 0]))

        with it("should tell no earlier failure of the format"):
            expect(self.log.failure_of("markdown")).to(equal(""))

        with it("should owe the format each change made after it was chosen"):
            self.log.append(_change("Payments"))
            expect([change.position for change in self.log.waiting_for(MARKDOWN)]).to(equal([3]))

        with it("should keep where the format began when the log is trimmed"):
            self.log.trim_to(2)
            expect(ChangeLog(self.file).follows_after(MARKDOWN)).to(equal(2))

    with context("that a format is chosen on while another fidelity's waits for a change it could not write"):
        with before.each:
            self.log.append(_change("Orders"))
            self.log.append(_change("Invoices"))
            self.log.passed(SCENARIOS_DRAWIO, 1)
            self.log.failed("drawio", "the drawing is open in another program", self.file, 2)
            self.log.follow_from_now(DRAWIO)

        with it("should still tell what failed"):
            expect(self.log.failure_of("drawio")).to(equal("the drawing is open in another program"))

    with context("that a format is left out, a change after its last"):
        with before.each:
            self.log.append(_change("Orders"))
            self.log.passed(MARKDOWN, 1)
            self.log.keep_following(MARKDOWN)
            self.log.append(_change("Invoices"))

        with it("should say the format is owed what it misses, read back too"):
            read = ChangeLog(self.file)
            expect((read.follows_after(MARKDOWN), [change.position for change in read.waiting_for(MARKDOWN)])).to(equal((0, [2])))

    with context("that its file keeps one position for a format, as a log written before positions were kept for each fidelity"):
        with before.each:
            self.file.write_text(_change("Orders").at(1).line + "\n" + '{"format": "drawio", "passed": 1}\n', encoding="utf-8")

        with it("should stand each fidelity of the format at that position"):
            expect(ChangeLog(self.file).position_of(SCENARIOS_DRAWIO)).to(equal(1))

    # Issue #226: the Claude artifact format was named whiteboard before CDR 0006's rename. A log kept under that name
    # held the story map's board at change 1901 and the board's cells for change 121's rename, so claude_artifact, found
    # nowhere in it, stood at change 120 and refused change 121, "claude_artifact cannot write one Epic's own lines yet".
    with context("that its file was kept while the Claude artifact format was named whiteboard"):
        with before.each:
            renamed = json.dumps({**json.loads(_change("Payments").at(2).line), "written_at": {"drawings": {"whiteboard": {"drawing": ".context/story-map.whiteboard", "ids": ["subepic.0.1"]}}}})
            lines = [_change("Orders").at(1).line, renamed, '{"practice": "stories", "fidelity": "story_map", "format": "whiteboard", "passed": 2}', '{"practice": "stories", "fidelity": "story_map", "format": "claude_artifact", "passed": 1}', '{"format": "whiteboard", "passed": 2}', '{"practice": "ux", "fidelity": "mockup", "format": "whiteboard", "passed": 2}']
            self.file.write_text("".join(f"{line}\n" for line in lines), encoding="utf-8")
            self.read = ChangeLog(self.file)

        with it("should stand the fidelity's Claude artifact where its whiteboard stood"):
            expect(self.read.position_of(FidelityFormat("stories", "story_map", "claude_artifact"))).to(equal(2))

        with it("should keep a change's board cells as its Claude artifact's"):
            expect(list(self.read.after(1)[0].written_at.drawings)).to(equal(["claude_artifact"]))

        with it("should leave out the whiteboard of a fidelity whose Claude artifact is the design canvas"):
            expect(self.read.position_of(FidelityFormat("ux", "mockup", "claude_artifact"))).to(equal(0))

    with context("that a line of its file is not a change"):
        with before.each:
            self.file.write_text('{"position": 1}\n', encoding="utf-8")

        with it("should refuse to read it, naming the file and the line"):
            expect(lambda: ChangeLog(self.file).after(0)).to(raise_error(ChangeLogUnreadable, f"{self.file} line 1, after position 0, is not a change the log can read: 'node_type'"))

    with context("that is kept in no folder"):
        with it("should keep its changes in memory"):
            log = ChangeLog(None)
            log.append(_change("Orders"))
            expect(log.last_position).to(equal(1))

        # Card c72051e28691: a trim read the log again from its file, which a log kept in memory has none of, so it
        # forgot every change, those after the position too, and gave its positions again from the first.
        with context("that it is trimmed to a position before its last change"):
            with before.each:
                self.log = ChangeLog(None)
                self.log.append(_change("Orders"))
                self.log.append(_change("Payments"))
                self.log.trim_to(1)

            with it("should keep only the changes after it"):
                expect([change.position for change in self.log.after(0)]).to(equal([2]))

            with it("should keep the last position given"):
                expect(self.log.last_position).to(equal(2))

    # Card ba34e08d0c61: an open Knowledge Graph showed a node a chat removed until the person read it again by hand.
    with context("that a page waits past the last position it drew"):
        with it("should answer at once when a change is already past it"):
            self.log.append(_change("Orders"))
            started = time.monotonic()
            self.log.wait_past(0, _WAIT_SECONDS)
            expect(time.monotonic() - started < 0.05).to(be_true)

        with it("should answer as soon as another thread appends a change"):
            waited = threading.Thread(target=lambda: self.log.wait_past(0, _WAIT_SECONDS))
            started = time.monotonic()
            waited.start()
            # Long enough for the waiting call to be waiting, as a page's is when the edit comes.
            time.sleep(0.01)
            self.log.append(_change("Orders"))
            waited.join(_WAIT_SECONDS)
            expect([waited.is_alive(), time.monotonic() - started < 0.5]).to(equal([False, True]))

        with it("should answer once its time is up with no change"):
            self.log.wait_past(0, 0.01)
            expect(self.log.last_position).to(equal(0))

        # Card 3f0cc373d03d: a log replaced by one at a lower position kept the old log's last position as told, so the
        # call never waited and held a processor core for its whole time, on every ask of every open Knowledge Graph.
        with context("whose file was replaced by a log at a lower position"):
            with before.each:
                self.log = _LastPositionsCounted(self.file)
                for name in ("Orders", "Refunds", "Returns"):
                    self.log.append(_change(name))
                self.file.unlink()
                ChangeLog(self.file).append(_change("Payments"))

            with it("should wait quietly until its time is up"):
                self.log.wait_past(1, 0.05)
                expect(self.log.reads <= 3).to(be_true)

            with it("should still answer as soon as another thread appends a change"):
                waited = threading.Thread(target=lambda: self.log.wait_past(1, _WAIT_SECONDS))
                started = time.monotonic()
                waited.start()
                time.sleep(0.01)
                self.log.append(_change("Invoices"))
                waited.join(_WAIT_SECONDS)
                expect([waited.is_alive(), time.monotonic() - started < 0.5]).to(equal([False, True]))

            with it("should answer as soon as a change is appended, though the page drew a position the log no longer reaches"):
                waited = threading.Thread(target=lambda: self.log.wait_past(3, _WAIT_SECONDS))
                started = time.monotonic()
                waited.start()
                time.sleep(0.01)
                self.log.append(_change("Invoices"))
                waited.join(_WAIT_SECONDS)
                expect([waited.is_alive(), time.monotonic() - started < 0.5]).to(equal([False, True]))

    with context("that an edit naming a member by its path is appended with the member's name before it"):
        with before.each:
            self.logged = self.log.append(NodeChange("clean_engineering.OoadClass", "change-log", "model.md", "rename_member", {"member": "change-log/append", "name": "add"}, named_before={"member": "append"}))

        with it("should keep the member's name on disk, read back by another log of the file"):
            expect(ChangeLog(self.file).after(0)[0].named_before).to(equal({"member": "append"}))

    # Card 4d716955f33b: a rename's new path was made from its name argument, which breaks the join the day the graph
    # names a node's path otherwise, as it names a step by its place.
    with context("that a rename is appended with the path the graph gives the node under its new name"):
        with before.each:
            self.logged = self.log.append(NodeChange("cart.Then", "orders/place-order/step-2", "orders.md", "rename", {"name": "Then the order is paid"}, new_path="orders/place-order/step-2"))

        with it("should keep the path on disk, read back by another log of the file"):
            expect(ChangeLog(self.file).after(0)[0].new_path).to(equal("orders/place-order/step-2"))

        with it("should follow the node to the path it recorded, not to the kebab case of its new name"):
            expect(self.log.path_since("orders/place-order/step-2/note", 0)).to(equal("orders/place-order/step-2/note"))

    with context("that a rename is read from a line logged before renames recorded their path"):
        with before.each:
            self.file.write_text(_change("Customer Orders").at(1).line + "\n", encoding="utf-8")

        with it("should follow the node to the kebab case of its new name under the same parent"):
            expect(ChangeLog(self.file).path_since("orders/place-order", 0)).to(equal("customer-orders/place-order"))

    with context("that moved a node under another at a path the graph worked out, as a module whose new parent's folder gives no level of it"):
        with before.each:
            self.edited = self.log.append(NodeChange("cart.Book", "shop/ledger/book", "shop/ledger/book.py", "edit_description", {"description": "Keeps sales"}))
            self.log.append(NodeChange("cart.Ledger", "shop/ledger", "shop/ledger", "move_under", {"parent": "src/desk"}, new_path="desk/ledger"))
            self.withdrawn = self.log.append(NodeChange("cart.Ledger", "desk/ledger", "src/desk/ledger", "move_under", {"parent": "src/till"}, new_path="till/ledger"))
            self.log.withdraw(self.withdrawn)

        with it("should find the node, and every node under it, at that path, also for an edit made before the move"):
            expect([self.log.path_since(path, self.edited.position - 1) for path in ("shop/ledger", "shop/ledger/book")]).to(equal(["desk/ledger", "desk/ledger/book"]))

        with it("should find it there in the log read again, a move withdrawn after it moving nothing"):
            expect(ChangeLog(self.file).path_since("shop/ledger/book", 0)).to(equal("desk/ledger/book"))

    with context("that moved a node under another and keeps no path, as every move logged before one was kept"):
        with it("should find the node under the parent the move names, in the log as it was made and read again"):
            self.log.append(NodeChange("cart.Ledger", "shop/ledger", "shop/ledger", "move_under", {"parent": "desk"}))
            found = [log.path_since("shop/ledger/book", 0) for log in (self.log, ChangeLog(self.file))]
            expect(["new_path" in self.file.read_text(encoding="utf-8"), *found]).to(equal([False, "desk/ledger/book", "desk/ledger/book"]))


def _an_edit(log: ChangeLog, chat: str = "") -> AbstractContextManager:
    # Mamba reads a `with` on an attribute's method as a context of its own.
    return log.edit_whole(chat)


def _of_process(log: Path, process: EditProcess) -> None:
    """Have each edit the log's file holds be process's."""
    lines = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()]
    log.write_text("".join(json.dumps({**line, "process": [process.pid, process.started]} if "process" in line else line) + "\n" for line in lines), encoding="utf-8")


# Card 9e638dacde0f: a server killed between two files of one edit left half of it made, with nobody told.
with description("the files of an edit, kept in the change log before they are written"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.file = self.folder / "change-log.jsonl"
        self.log = ChangeLog(self.file)
        self.write = FileWrite("map.md", "one\ntwo\nthree\n", "one\n2\nthree\n")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("while the edit is made"):
        with before.each:
            with _an_edit(self.log, "a-chat"):
                self.log.append(_change("Orders"))
                self.log.wrote(MARKDOWN, 1)
                self.log.write_kept(self.write)
                self.halfway, self.passed = self.file.read_bytes(), self.log.position_of(MARKDOWN)

        with it("should be read back by the next server as an edit left halfway, its process gone"):
            self.file.write_bytes(self.halfway)
            _of_process(self.file, EditProcess(1, "2001-01-01T00:00:00+00:00"))
            [left] = ChangeLog(self.file).left_halfway
            expect((left.chat, left.positions, left.writes)).to(equal(("a-chat", [1], [self.write])))

        with it("should not be taken back while the process that makes it runs"):
            self.file.write_bytes(self.halfway)
            _of_process(self.file, EditProcess.of(os.getppid()))
            expect(ChangeLog(self.file).left_halfway).to(equal([]))

        with it("should have no format past its change on disk until it is answered"):
            self.file.write_bytes(self.halfway)
            expect([ChangeLog(self.file).position_of(MARKDOWN), self.passed]).to(equal([0, 1]))

        with it("should leave nothing to take back once it is answered, its change kept and its format past it"):
            read_back = ChangeLog(self.file)
            expect([read_back.left_halfway, len(read_back.after(0)), read_back.position_of(MARKDOWN)]).to(equal([[], 1, 1]))

        with it("should keep its files in a log trimmed while it is made"):
            with _an_edit(self.log):
                self.log.write_kept(self.write)
                self.log.trim_to(0)
                _of_process(self.file, EditProcess(1, "2001-01-01T00:00:00+00:00"))
                expect([each.writes for each in ChangeLog(self.file).left_halfway]).to(equal([[self.write]]))

    with context("with the line of one cut short as its server was killed"):
        with before.each:
            self.log.append(_change("Orders"))
            with open(self.file, "ab") as cut:
                cut.write(b'{"edit": "e1", "process": [1, ""], "chat": "", "file": "map.md", "bef')

        with it("should leave that line out, the file not yet written"):
            expect([len(ChangeLog(self.file).after(0)), ChangeLog(self.file).left_halfway]).to(equal([1, []]))

        with it("should keep the next change on a line of its own"):
            ChangeLog(self.file).append(_change("Refunds"))
            expect([change.arguments["name"] for change in ChangeLog(self.file).after(0)]).to(equal(["Orders", "Refunds"]))


with description("the turn the edits of one change log take"):
    with before.each:
        self.turn = EditTurn()

    with it("should be held by no thread before it is taken"):
        expect(self.turn.is_held_here).to(be_false)

    with context("that a thread takes it twice, as an edit inside another edit does"):
        with before.each:
            self.turn.acquire()
            self.turn.acquire()

        with after.each:
            while self.turn.is_held_here:
                self.turn.release()

        with it("should still be held by the thread once it lets go of it once"):
            self.turn.release()
            expect(self.turn.is_held_here).to(be_true)

        with it("should be free for another thread once it lets go of it twice"):
            self.turn.release()
            self.turn.release()
            expect(_from_another_thread(lambda: self.turn.acquire(blocking=False))["value"]).to(be_true)

        with context("that another thread, which does not hold it, lets go of it"):
            with before.each:
                self.refused = _from_another_thread(self.turn.release)

            with it("should refuse it"):
                expect(self.refused["error"]).to(be_a(RuntimeError))

            with it("should keep the turn held by the thread that took it"):
                expect(self.turn.is_held_here).to(be_true)

            with it("should still need the holder to let go of it twice"):
                self.turn.release()
                expect(self.turn.is_held_here).to(be_true)

    with context("that a block holding it raises an error"):
        with before.each:
            try:
                with self.turn:
                    raise ValueError("the edit failed")
            except ValueError:
                pass

        with it("should be let go of"):
            expect(self.turn.is_held_here).to(be_false)

        with it("should be free for another thread"):
            expect(_from_another_thread(lambda: self.turn.acquire(blocking=False))["value"]).to(be_true)

    # Issue #232: a graph.batch waiting for a synch to let go of the turn was told to the person as holding one of the cdd
    # server's threads for over ten seconds.
    with context("that another call holds, as a synch of the log does"):
        with before.each:
            self.held, self.let_go = threading.Event(), threading.Event()
            self.holder = threading.Thread(target=_held_until, args=(self.turn, self.held, self.let_go), daemon=True)
            self.holder.start()
            self.held.wait(_WAIT_SECONDS)
            self.edit = threading.Thread(target=lambda: self.turn.acquire() and self.turn.release(), daemon=True)
            self.edit.start()
            _until(lambda: THREAD_WAITS.is_waiting(self.edit.ident))

        with after.each:
            self.let_go.set()
            self.holder.join(_WAIT_SECONDS)
            self.edit.join(_WAIT_SECONDS)

        with it("should count the time an edit waits for it as waiting, not as running Python"):
            expect(THREAD_WAITS.is_waiting(self.edit.ident)).to(be_true)
