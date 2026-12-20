"""The refreshes a graph's reads carry out for the checks after each edit (``GraphReads.refreshed``): a check that
arrives while another refresh of the graph runs joins the next one, so a burst of edits costs one more build, not one
for each edit, and each check is still answered with the nodes of its own files."""

import json
import os
import shutil
import threading
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Callable, Iterator
from unittest.mock import PropertyMock, patch

from expects import be, be_a, be_none, contain, equal, expect, raise_error
from mamba import _it, after, before, context, description, it

from harness.graph.file_texts import FileChangedOutside
from harness.graph.graph import Graph, PracticeRuleRun
from harness.graph.graph_build import BuildStep, GraphBuild
from harness.graph.graph_reads import GraphHeldElsewhere, GraphReads, RefreshedFiles
from harness.graph.load_scope import LoadScope
from harness.graph.render_stamps import RenderedBy
from harness.graph.rules_not_run import RulesNotRun
from harness.graph.saved_graph import SAVED_SHAPE_VERSION, SavedGraph
from harness.graph.settled_heap import SETTLED_HEAP
from harness.graph.unsaved_graphs import UNSAVED_GRAPHS
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.guidance.worked_session import NO_SESSION_OUTPUT, NoSessionOutput
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.kanban.graph_view_examples import SCENARIOS, SCENARIOS_TEXT, STORY_MAP, STORY_MAP_TEXT
from space.session.spec_support.spec_folders import SPEC_FOLDERS


FIRST = "shop/cart.py"
WAITING = ["shop/till.py", "shop/basket.py", "shop/receipt.py"]
# The shop's module card, whose words are facts of its module in Clean Engineering.
SHOP_CARD = "shop/.context/module-context.md"


class HeldBuild:
    """A graph's build that counts each build it is asked to run, and each that reads files again (reads), and holds
    the first one until it is let go, as a build over a large graph takes minutes; each build is then carried
    out as the graph's own build would."""

    def __init__(self, graph: Graph) -> None:
        self.runs = 0
        self.reads = 0
        self.started = threading.Event()
        self._let_go = threading.Event()
        build = graph.build
        runs = build.run

        def run(task, state=None) -> None:
            self.runs += 1
            self.reads += task.step is BuildStep.REFRESH
            if self.runs == 1:
                self.started.set()
                self._let_go.wait(10)
            runs(task, state)

        build.run = run

    def let_go(self) -> None:
        self._let_go.set()


class CountedLock:
    """A graph's ``changing`` lock that counts each time a caller asks for it, so a spec knows every check has arrived
    and waits on the lock before it lets the running build go."""

    def __init__(self, lock) -> None:
        self._lock = lock
        self._asked = 0
        self._counted = threading.Condition()

    def __enter__(self):
        with self._counted:
            self._asked += 1
            self._counted.notify_all()
        return self._lock.__enter__()

    def __exit__(self, *failure):
        return self._lock.__exit__(*failure)

    def __getattr__(self, name: str):
        """Every other part of the lock, such as whether this thread holds it, as the lock answers it."""
        return getattr(self._lock, name)

    def asked(self, times: int) -> None:
        """Wait until the lock has been asked for times times."""
        with self._counted:
            self._counted.wait_for(lambda: self._asked >= times, 10)


def shop(folder: Path) -> Graph:
    """A clean engineering graph that read every file of a shop of one class a file."""
    for path in [FIRST, *WAITING]:
        name = Path(path).stem.capitalize()
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.load_files(str(folder), ["clean_engineering"], ["."])
    return graph


def files_checked(checked: Path) -> set[str]:
    """The files the operations written at checked were read from. A class of another file is written there too when
    it holds a violation of a rule over the whole working copy, as each class of the shop does, since none is used."""
    return {node.file for node in SavedGraph.from_file(checked).practices["clean_engineering"].nodes if node.type == "Operation"}


def burst(graph: Graph, checked: Path, joins: bool) -> HeldBuild:
    """Refresh FIRST, and while its build runs, each of WAITING on a thread of its own, each check writing its own
    file's nodes to a file named for it; answer the build, once every refresh is answered."""
    build = HeldBuild(graph)
    lock = graph.reads.changing = CountedLock(graph.reads.changing)

    def refreshed(path: str) -> threading.Thread:
        thread = threading.Thread(target=graph.reads.refreshed, args=([path], checked / f"{Path(path).stem}.json"), kwargs={"joins": joins})
        thread.start()
        return thread

    first = refreshed(FIRST)
    build.started.wait(10)
    waiting = [refreshed(path) for path in WAITING]
    lock.asked(1 + len(WAITING))
    build.let_go()
    for thread in [first, *waiting]:
        thread.join(30)
    return build


def held_through_refresh(graph: Graph, checked: Path) -> list[str]:
    """Hold the graph's reads as an after-edit check does for the whole check, with another call waiting for them on a
    thread of its own, and refresh FIRST as the check's joined refresh; what happened, in
    order: the other call taking the graph, and the check ending its refresh and letting the graph go."""
    happened: list[str] = []
    lock = graph.reads.changing = CountedLock(graph.reads.changing)

    def other_call() -> None:
        with lock:
            happened.append("another call took the graph")

    with lock:
        other = threading.Thread(target=other_call)
        other.start()
        lock.asked(2)
        graph.reads.refreshed([FIRST], checked, joins=True)
        happened.append("the check refreshed and let the graph go")
    other.join(30)
    return happened


# Defect #129: each after-edit check refreshed its file in a build of its own, and a burst of edits queued one build for
# each behind the graph's lock; with the graph held over a whole checkout each build took minutes.
with description("a graph's after-edit refreshes") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="joined-refresh-"))
        self.checked = Path(SPEC_FOLDERS.made(prefix="joined-checked-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.checked, ignore_errors=True)

    with context("that arrive while another refresh of the graph runs"):
        with before.all:
            self.build = burst(shop(self.folder / "joined"), self.checked / "joined", joins=True)

        with it("should cost one more read of the files, not one for each check"):
            expect(self.build.reads).to(equal(2))

        with it("should write the running check's file with the nodes of its own file"):
            expect(files_checked(self.checked / "joined" / "cart.json")).to(equal({FIRST}))

        with it("should write each waiting check's file with the nodes of its own file"):
            written = {path: files_checked(self.checked / "joined" / f"{Path(path).stem}.json") for path in WAITING}
            expect(written).to(equal({path: {path} for path in WAITING}))

    with context("that are refreshes no after-edit check asks for"):
        with before.all:
            self.build = burst(shop(self.folder / "apart"), self.checked / "apart", joins=False)

        with it("should cost a build for each refresh, as before"):
            expect(self.build.runs).to(equal(1 + len(WAITING)))

        with it("should write each refresh's file with the nodes of its own file"):
            written = {path: files_checked(self.checked / "apart" / f"{Path(path).stem}.json") for path in WAITING}
            expect(written).to(equal({path: {path} for path in WAITING}))

    # Card 9eb5fa46b8a1: an edit goes ahead of after-edit checks, which every edit otherwise waited out, about 24 s each on the cdd server, so the check gives way to every call waiting for the graph.
    with context("asked by a check that holds the graph"):
        with before.all:
            self.happened = held_through_refresh(shop(self.folder / "held"), self.checked / "held.json")

        with it("should let the other call waiting for the graph take it before the check ends"):
            expect(self.happened).to(equal(["another call took the graph", "the check refreshed and let the graph go"]))


def counted(graph: Graph) -> HeldBuild:
    """The graph's builds counted, none held."""
    build = HeldBuild(graph)
    build.let_go()
    return build


# Ripple-3 (card 4879c4ec5400): the after-edit check refreshed its file, then each fidelity's validate refreshed the
# same file again, a second build as long as the first, which on a whole repository's graph took minutes.
# Card 2f5349326f11: screen.move_shown_to wrote its 32 links on another screen while a check's refresh held the graph's
# reads, and the nodes that refresh put in the graph, read before the move, showed none of them on that screen. Card
# a8f3f31312ab: a refresh on another thread dropped a story's scenarios while an edit added one.
with description("a graph's refresh in this process with an edit in place made on another thread") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="edit-waits-"))
        graph = shop(self.folder)
        build = HeldBuild(graph)
        refresh = threading.Thread(target=graph.reads.refresh, args=([str(self.folder / FIRST)],), kwargs={"checks": False})
        refresh.start()
        build.started.wait(10)
        self.made_after_let_go: list[bool] = []
        edit = threading.Thread(target=graph.reads.changed_in_place, args=([self.folder / WAITING[0]], lambda: self.made_after_let_go.append(build._let_go.is_set()) or True))
        edit.start()
        edit.join(0.05)
        self.made_while_reading = bool(self.made_after_let_go)
        build.let_go()
        refresh.join(30)
        edit.join(30)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should not make the edit while the refresh reads"):
        expect(self.made_while_reading).to(equal(False))

    with it("should make the edit once the refresh reads on"):
        expect(self.made_after_let_go).to(equal([True]))


with description("a graph's refresh of a file its last refresh read") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="refreshed-again-"))
        self.checked = Path(SPEC_FOLDERS.made(prefix="refreshed-checked-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.checked, ignore_errors=True)

    with context("that is still as that refresh read it"):
        with before.all:
            graph = shop(self.folder / "same")
            self.build = counted(graph)
            graph.reads.refreshed([FIRST], self.checked / "first.json")
            graph.reads.refreshed([FIRST], self.checked / "again.json")

        with it("should build once"):
            expect(self.build.runs).to(equal(1))

        with it("should still write the nodes of the file at the second check's file"):
            expect(files_checked(self.checked / "again.json")).to(equal({FIRST}))

    with context("that was changed since"):
        with before.all:
            graph = shop(self.folder / "changed")
            self.build = counted(graph)
            graph.reads.refreshed([FIRST], self.checked / "changed-first.json")
            (self.folder / "changed" / FIRST).write_text("class Cart:\n    def paid(self) -> int:\n        return 1\n", encoding="utf-8")
            graph.reads.refreshed([FIRST], self.checked / "changed-again.json")

        with it("should read it again"):
            expect(self.build.runs).to(equal(2))

    with context("whose graph changed since in another file"):
        with before.all:
            graph = shop(self.folder / "other")
            self.build = counted(graph)
            graph.reads.refreshed([FIRST], self.checked / "other-first.json")
            graph.reads.refreshed([WAITING[0]], self.checked / "other-between.json")
            graph.reads.refreshed([FIRST], self.checked / "other-again.json")

        with it("should read it again"):
            expect(self.build.runs).to(equal(3))


class PracticeRoot:
    """What a practice has in a session that names one folder for it, root, and nothing for its fidelities: the Graph
    app reads the practice from there."""

    session = None

    def __init__(self, root: Path) -> None:
        self.folder = root

    def of_fidelity(self, fidelity) -> NoSessionOutput:
        return NO_SESSION_OUTPUT


def rooted_shop(folder: Path) -> Graph:
    """A clean engineering graph open on folder, its practice's session root the shop of one class a file under it."""
    for path in [FIRST, *WAITING]:
        name = Path(path).stem.capitalize()
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    practice = next(practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering")
    practice.work_in(PracticeRoot(folder / "shop"))
    graph = Graph([practice])
    graph.reads.open(folder)
    return graph


# Ryder-3 (card e9f4527ff5f0): every open of the Graph app read every practice root again from scratch, which on a whole
# repository took minutes, though nothing under the roots had changed since the last open.
with description("a graph's load of its practices' session roots, made again") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="practice-roots-again-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with every file under the roots as the first load read it"):
        with before.all:
            graph = rooted_shop(self.folder / "same")
            self.build = counted(graph)
            graph.reads.practice_roots()
            self.again = graph.reads.practice_roots()
            self.held = {node.name for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")}

        with it("should build once"):
            expect(self.build.runs).to(equal(1))

        with it("should say the graph holds the files as the first load read them"):
            expect(self.again.message).to(contain("as they are now"))

        with it("should still hold every class under the roots"):
            expect(self.held).to(equal({"Cart", "Till", "Basket", "Receipt"}))

    with context("with a file under the roots changed since"):
        with before.all:
            graph = rooted_shop(self.folder / "changed")
            self.build = counted(graph)
            graph.reads.practice_roots()
            (self.folder / "changed" / FIRST).write_text("class Cart:\n    def paid(self) -> int:\n        return 1\n", encoding="utf-8")
            graph.reads.practice_roots()

        with it("should read the roots again"):
            expect(self.build.runs).to(equal(2))

    with context("whose graph changed since in another read"):
        with before.all:
            graph = rooted_shop(self.folder / "other")
            self.build = counted(graph)
            graph.reads.practice_roots()
            graph.reads.refresh([FIRST])
            graph.reads.practice_roots()

        with it("should read the roots again"):
            expect(self.build.runs).to(equal(3))


def saved_shop(folder: Path) -> None:
    """The shop of one class a file read by a graph opened on folder by names, every file of it opened, then saved with
    the manifest of the files it read, as a cdd server saves a session's graph."""
    for path in [FIRST, *WAITING]:
        name = Path(path).stem.capitalize()
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.load_json(folder)
    graph.reads.open_files([folder / path for path in [FIRST, *WAITING]])
    graph.save_json()


def opened_again(folder: Path) -> Graph:
    """A graph made anew on folder, as a restarted cdd server makes it, holding the graph saved there as it was saved."""
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.load_json(folder)
    return graph


def classes_held(graph: Graph) -> set[str]:
    return {node.name for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("OoadClass")}


# Seen walking the Story UI, 2026-12-09: a cdd server restarted while the last one held edits it had not saved yet held
# the graph as it was saved, older than the files, and a view naming its practice read no file, so the map showed a
# story the files no longer held and the next edit refused the file as changed by hand.
with description("a graph opened again from the graph saved for its folder") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="opened-again-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a file changed since it was saved"):
        with before.all:
            saved_shop(self.folder / "changed")
            (self.folder / "changed" / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
            graph = opened_again(self.folder / "changed")
            graph.reads.current(["clean_engineering"], [self.folder / "changed" / WAITING[0]])
            self.held = classes_held(graph)
            graph.reads.current(["clean_engineering"], [self.folder / "changed" / FIRST])
            self.opened = classes_held(graph)

        with it("should forget the changed file's nodes rather than hold them as saved, whatever files a view names"):
            expect(self.held).to(equal({"Till", "Basket", "Receipt"}))

        with it("should read the changed file once a view names it"):
            expect(self.opened).to(equal({"Trolley", "Till", "Basket", "Receipt"}))

    with context("checked once for a view of its practice"):
        with before.all:
            saved_shop(self.folder / "checked")
            graph = opened_again(self.folder / "checked")
            graph.reads.current(["clean_engineering"])
            self.build = counted(graph)
            graph.reads.current(["clean_engineering"])

        with it("should read no file for the next view of it"):
            expect(self.build.runs).to(equal(0))

    with context("checked once for a view of its practice, then a file a view shows changed by hand and read again for it"):
        with before.all:
            folder = self.folder / "shown-by-hand"
            saved_shop(folder)
            graph = opened_again(folder)
            graph.reads.current(["clean_engineering"])
            (folder / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
            graph.reads.read_changed_by_hand([folder / FIRST])
            self.held = classes_held(graph)

        with it("should read the file the view shows again, taking the hand edit"):
            expect(self.held).to(equal({"Trolley", "Till", "Basket", "Receipt"}))

    with context("checked once for a view of its practice, then a file a view does not show changed by hand"):
        with before.all:
            folder = self.folder / "unshown-by-hand"
            saved_shop(folder)
            graph = opened_again(folder)
            graph.reads.current(["clean_engineering"])
            (folder / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
            graph.reads.read_changed_by_hand([folder / WAITING[0]])
            self.held = classes_held(graph)

        with it("should hold the file as it read it"):
            expect(self.held).to(equal({"Cart", "Till", "Basket", "Receipt"}))

    with context("with a file its nodes wrote after it was read, then saved"):
        with before.all:
            saved_shop(self.folder / "written")
            graph = opened_again(self.folder / "written")
            self.written = self.folder / "written" / WAITING[1]
            graph.file_texts.write(self.written, ["class Basket:\n", "    def total(self) -> int:\n", "        return 2\n"])
            graph.save_json()
            self.again = opened_again(self.folder / "written")

        with it("should hold the file as the graph wrote it, not as a hand edit"):
            expect(self.again.file_texts.of(self.written)).to(equal(["class Basket:\n", "    def total(self) -> int:\n", "        return 2\n"]))

    with context("with a file it keeps that no practice reads, changed since it was saved"):
        with before.all:
            folder = self.folder / "unread"
            (folder / ".context").mkdir(parents=True)
            (folder / ".context" / "story-map.md").write_text("# (E) Sell Books\n\n## (S) Customer --> Add Book\n", encoding="utf-8")
            self.board = folder / ".context" / "story-map.whiteboard"
            self.board.write_text('{"elements": {}}\n', encoding="utf-8")
            stories = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            stories.load_json(folder)
            stories.save_json()
            # Written by a server whose save of the graph after the write was lost, as a restart can lose it.
            self.board.write_bytes(b'{"elements": {"story.user.1": {}}}\n')
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.load_json(folder)

        with it("should hold the file as it is now, since no node of the graph was read from it"):
            expect(self.again.file_texts.of(self.board)).to(equal(['{"elements": {"story.user.1": {}}}\n']))

    # Card 2090e6dd0d45: once a refresh of a story map's drawing read nothing more (card 1fe90e0e984f), an edit wrote
    # over a cell drawn by hand there, and a change replayed onto it no longer waited for graph.synch.
    with context("with the drawing of its story map, changed by hand since it was saved"):
        with before.all:
            folder = self.folder / "drawn"
            (folder / ".context").mkdir(parents=True)
            text = "# (E) Sell Books\n\n## (S) Customer --> Add Book\n"
            (folder / ".context" / "story-map.md").write_text(text, encoding="utf-8")
            formats = PRACTICE_CATALOGUE.create("stories").formats
            self.drawing = folder / ".context" / "story-map.drawio"
            self.drawing.write_text(formats.adapter_class("drawio")().render(formats.adapter_class("markdown")().parse(text)), encoding="utf-8")
            stories = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            stories.load_json(folder)
            stories.save_json()
            self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace("</root>", '<mxCell id="by-hand" value="drawn by hand" vertex="1" parent="1"/></root>'), encoding="utf-8")
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.load_json(folder)

        # Pending, card 4a228d61e170: opened by names, the graph reads the story map alone, not its drawing, so nothing
        # held says the drawing was changed by hand. Whether a format's drawing counts among the files holding the
        # hierarchy is the lead's question to the person.
        with _it("should refuse it as a hand edit, since the graph's story map is drawn there"):
            expect(lambda: self.again.file_texts.of(self.drawing)).to(raise_error(FileChangedOutside))

    # Card 264a2f807953: the render stamps were held only in memory, so after a restart no UX drawing was listed at its
    # fidelity until a render drew it again, and a drawing changed by hand while no server ran was written over.
    with context("with a drawing a UX render wrote, then saved"):
        with before.all:
            folder = self.folder / "stamped"
            self.drawing, self.changed = stamped_and_saved(folder)
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.load_json(folder)

        with it("should list the drawing at the fidelity whose render wrote it"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

        with it("should refuse a write over a drawing changed by hand while no server ran"):
            expect(lambda: self.again.render_stamps.write(self.changed, "<mxfile/>\n")).to(raise_error(FileChangedOutside))

    # Card 24d58cf0409a: the stamps were saved inside the manifest, so a save with none, as after the graph's overlays
    # changed or calls changed files while it was read whole, wrote no stamps and dropped the file's.
    with context("with a drawing a UX render wrote, then saved, then opened and saved again by a graph that keeps no manifest"):
        with before.all:
            folder = self.folder / "stamped-no-manifest"
            self.drawing, _ = stamped_and_saved(folder)
            opened = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            opened.load_json(folder)
            opened.manifest = None
            opened.save_json()
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.load_json(folder)

        with it("should list the drawing at the fidelity whose render wrote it"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

    # Card 24d58cf0409a: a graph that rendered a drawing before it read the saved graph saved only its own stamp,
    # dropping every other drawing's.
    with context("with a drawing a UX render wrote, then saved, and another a new graph rendered and saved before it read the saved graph"):
        with before.all:
            folder = self.folder / "stamped-before-read"
            self.drawing, _ = stamped_and_saved(folder)
            self.other = (folder / "ux" / "checkout.drawio").resolve()
            early = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            early.reads.open(folder)
            early.render_stamps.write(self.other, "<mxfile/>\n", RenderedBy("ux", "mockup"))
            early.save_json()
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.load_json(folder)

        with it("should list the drawing the saved graph's stamp says a render wrote"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

        with it("should list the drawing the new graph rendered"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.other)).to(equal("mockup"))

    # Card 9fc3aeeed014: a graph read whole again because its key differs, as after an upgrade that saves graphs in a new
    # shape, never took the saved manifest, so no stamp was restored and its first stamp's save dropped the others. The
    # stamps say what is on disk, not what the graph was made under, so those whose drawing still matches are kept.
    with context("with a drawing a UX render wrote, then saved in an older shape, as before an upgrade"):
        with before.all:
            folder = self.folder / "stamped-outdated"
            self.drawing, self.changed = stamped_and_saved(folder)
            saved = folder / ".context" / "graph.json"
            # The server that saved it is gone before the upgrade, so it writes no change of its own over the file.
            UNSAVED_GRAPHS.save_before_reading(saved)
            document = json.loads(saved.read_text(encoding="utf-8"))
            document["version"] = SAVED_SHAPE_VERSION - 1
            saved.write_text(json.dumps(document), encoding="utf-8")
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.load_json(folder)

        with it("should list the drawing at the fidelity a saved stamp says rendered it"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

        with it("should keep no stamp of a drawing changed by hand while no server ran"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.changed)).to(equal(None))

    with context("with a drawing a UX render wrote, then saved, and loaded by a graph that reads another practice too"):
        with before.all:
            folder = self.folder / "stamped-loaded"
            self.drawing, self.changed = stamped_and_saved(folder)
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key in ("stories", "clean_engineering")])
            self.again.load_json(folder)

        with it("should list the drawing at the fidelity a saved stamp says rendered it"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.drawing)).to(equal("mockup"))

        with it("should keep no stamp of a drawing changed by hand while no server ran"):
            expect(self.again.render_stamps.rendered_by("ux").get(self.changed)).to(equal(None))

    # Card 84a709f18acd: text written over the drawing that is no drawing at all was refused as a hand edit to keep, so a
    # synch said the drawing was changed by hand rather than that it cannot be read.
    with context("with the drawing of its story map written over by hand with text that is not a drawing"):
        with before.all:
            folder = self.folder / "overwritten"
            (folder / ".context").mkdir(parents=True)
            text = "# (E) Sell Books\n\n## (S) Customer --> Add Book\n"
            (folder / ".context" / "story-map.md").write_text(text, encoding="utf-8")
            formats = PRACTICE_CATALOGUE.create("stories").formats
            self.drawing = folder / ".context" / "story-map.drawio"
            self.drawing.write_text(formats.adapter_class("drawio")().render(formats.adapter_class("markdown")().parse(text)), encoding="utf-8")
            stories = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            stories.load_json(folder)
            stories.save_json()
            self.drawing.write_text("not a drawing", encoding="utf-8")
            self.again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
            self.again.load_json(folder)

        with it("should hold its text as it is, keeping no hand edit, so the write refuses it as a drawing that cannot be read"):
            expect(self.again.file_texts.of(self.drawing)).to(equal(["not a drawing"]))


SELL_BOOKS_MAP = "# (E) Sell Books\n## (E) Take Orders\n### (S) Customer --> Place Order\n"
SELL_BOOKS_THIN_SLICE = "# Thin slicing\n\n## Increments\n\n### Increment 1: Walking Skeleton\n\n**Stories in this increment:**\n\n- *Place Order*\n"


def stamped_and_saved(folder: Path) -> tuple[Path, Path]:
    """A story map's graph saved in folder after a UX mockup render wrote two drawings, the second then changed by hand
    while no server ran: the two drawings, each by its whole path."""
    (folder / ".context").mkdir(parents=True)
    (folder / ".context" / "story-map.md").write_text("# (E) Sell Books\n\n## (S) Customer --> Add Book\n", encoding="utf-8")
    drawing = (folder / "ux" / "book-details.drawio").resolve()
    drawing.parent.mkdir(parents=True)
    changed = (folder / "ux" / "cart.drawio").resolve()
    stories = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
    stories.load_json(folder)
    stories.render_stamps.write(drawing, "<mxfile/>\n", RenderedBy("ux", "mockup"))
    stories.render_stamps.write(changed, "<mxfile/>\n", RenderedBy("ux", "mockup"))
    stories.save_json()
    # The server that saved it is gone, so it writes no change it still holds over what a later graph saves there.
    UNSAVED_GRAPHS.save_before_reading(folder / ".context" / "graph.json")
    stamp = os.stat(changed).st_mtime_ns + 1_000_000_000
    changed.write_text('<mxfile id="by-hand"/>\n', encoding="utf-8")
    os.utime(changed, ns=(stamp, stamp))
    return drawing, changed


def stories_read(folder: Path) -> Graph:
    """A Stories graph opened by names on folder, holding a story map and no thin slice, as the cdd server holds a
    session's graph once a view of the story map has asked for it."""
    (folder / ".context").mkdir(parents=True)
    (folder / ".context" / "story-map.md").write_text(SELL_BOOKS_MAP, encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
    graph.load_json(folder)
    graph.reads.current(["stories"])
    return graph


def increments_held(graph: Graph) -> list[str]:
    return [node.name for node in graph.practices.named("stories").reading.in_graph.nodes("Increment")]


# Card 641b33513776: a thin slice created by hand after the graph read the folder without one was never read, since a
# file the manifest never kept was taken as not changed since read, so the Story UI's Increment View showed only
# UNASSIGNED until a graph.synch or an edit.
with description("a graph's read of the files a view shows, one of them created by hand after the graph read its folder") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="created-by-hand-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a thin slice written beside the story map, which the graph read without one"):
        with before.all:
            folder = self.folder / "thin-slice"
            graph = stories_read(folder)
            self.before = increments_held(graph)
            thin_slice = folder / ".context" / "thin-slice.md"
            thin_slice.write_text(SELL_BOOKS_THIN_SLICE, encoding="utf-8")
            self.read = graph.reads.read_changed_by_hand([folder / ".context" / "story-map.md", thin_slice])
            self.after = increments_held(graph)
            self.build = counted(graph)
            self.read_again = graph.reads.read_changed_by_hand([folder / ".context" / "story-map.md", thin_slice])

        with it("should hold no increment before the thin slice is written"):
            expect(self.before).to(equal([]))

        with it("should read the new file"):
            expect(self.read).to(equal(True))

        with it("should hold the thin slice's increments"):
            expect(self.after).to(equal(["Walking Skeleton"]))

        with it("should find nothing changed the next time the view shows it unchanged"):
            expect(self.read_again).to(equal(False))

        with it("should build nothing the next time the view shows it unchanged"):
            expect(self.build.runs).to(equal(0))

    with context("with a file no practice reads written beside the story map"):
        with before.all:
            folder = self.folder / "unread"
            graph = stories_read(folder)
            notes = folder / ".context" / "notes.txt"
            notes.write_text("Nothing a practice reads.\n", encoding="utf-8")
            self.build = counted(graph)
            self.read = graph.reads.read_changed_by_hand([folder / ".context" / "story-map.md", notes])

        with it("should find nothing changed"):
            expect(self.read).to(equal(False))

        with it("should build nothing"):
            expect(self.build.runs).to(equal(0))


# #210: a warm read opening a saved graph of 214 MB settled the heap after it with a whole collection, which walked
# every object of the cdd server for over a second while every call waited for the interpreter.
with description("a graph opened from the graph saved for its folder, as a warm read opens it") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="opened-settled-"))
        saved_shop(self.folder)
        self.settles: list[str] = []
        patches = [
            patch.object(SETTLED_HEAP, "settle", lambda: self.settles.append("whole")),
            patch.object(SETTLED_HEAP, "settle_held", lambda: self.settles.append("held")),
            patch("harness.graph.graph_build.NODES_WORTH_SETTLING", 0),
        ]
        for each in patches:
            each.start()
        try:
            opened_again(self.folder)
        finally:
            for each in patches:
                each.stop()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should settle what it restored without walking the heap"):
        expect(self.settles).to(equal(["held"]))


def overlays_kept(folder: Path) -> tuple[list[str], list[str]]:
    """The names of the overlays the graph saved for folder applied, and of those its manifest says it was read with."""
    saved = SavedGraph.from_file(folder / ".context" / "graph.json")
    return [Path(path).name for path in saved.overlays], [Path(path).name for path in saved.manifest.graph_key.overlays]


# Card c68d1011c2f3: a session laid its pattern overlays on the graph it opened from a graph saved with none, which kept
# the manifest of the read with none; the next save wrote both, so every cdd server restarted after it found its manifest
# made with other overlays and read the whole repository again, for minutes, each time.
with description("a graph opened again from the graph saved for its folder, then given other pattern overlays") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="overlaid-again-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("as a session lays its own on"):
        with before.all:
            saved_shop(self.folder / "laid-on")
            self.graph = opened_again(self.folder / "laid-on")
            self.graph.overlays = ["cdd_architecture"]

        with it("should no longer hold what its manifest says it was read from"):
            expect(self.graph.reads.holds_whole_read).to(equal(False))

        with context("then saved before anything reads it"):
            with before.all:
                self.graph.reads.save_whole()

            with it("should leave the saved graph as it was saved, with the overlays its manifest names"):
                expect(overlays_kept(self.folder / "laid-on")).to(equal(([], [])))

    with context("made current"):
        with before.all:
            saved_shop(self.folder / "current")
            graph = opened_again(self.folder / "current")
            graph.overlays = ["cdd_architecture"]
            graph.reads.current()
            graph.save_json()
            self.kept = overlays_kept(self.folder / "current")
            again = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
            again.overlays = ["cdd_architecture"]
            again.load_json(self.folder / "current")
            self.build = counted(again)
            again.reads.current()

        with it("should save the overlays with a manifest made with them"):
            expect(self.kept).to(equal((["cdd_architecture"], ["cdd_architecture"])))

        with it("should read nothing when opened again with the same overlays"):
            expect(self.build.runs).to(equal(0))


class ReplayedLog:
    """A graph's Change Log replay made to stand for one whose changes wait on the shop's practice, which loads a node
    of it as each change is replayed, as a story map's change loads the map (``current_of``): how many builds ran while
    the replay ran, and which classes the replay found."""

    def __init__(self, graph: Graph) -> None:
        self.builds_while_replaying = 0
        self.found: set[str] = set()
        build = counted(graph)
        graph.files_behind_on_log = lambda: {"clean_engineering": [Path(graph.scope.folder) / FIRST]}

        def replayed() -> None:
            before = build.runs
            graph.reads.current(["clean_engineering"])
            self.builds_while_replaying = build.runs - before
            self.found = classes_held(graph)

        graph.replayed_from_log = replayed


# Card 0e0b37790f77: a node tool's load after a cdd server restart replayed the Change Log, and each change it replayed
# loaded its story map, which made the graph current again from inside the replay: the story practice, unchecked since
# the restart, read its changed files in the cdd server's own process while the tool's call waited minutes.
with description("a graph opened again from the graph saved for its folder, replaying its Change Log as it opens") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="replayed-again-"))
        saved_shop(self.folder)
        (self.folder / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
        graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        self.replay = ReplayedLog(graph)
        graph.load_json(self.folder)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should read nothing while the replay runs"):
        expect(self.replay.builds_while_replaying).to(equal(0))

    with it("should replay against the files of the practice its changes wait on as they are now"):
        expect(self.replay.found).to(equal({"Trolley", "Till", "Basket", "Receipt"}))


# A graph opened by names for a chat's call reads, before the replay, the files the log's changes wait on as they are
# now, and forgets the nodes of every other file changed since, read once a node of it is opened.
with description("a graph opened again by a chat's call, two of its files changed since it was saved, a change waiting on the log in one") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="replayed-for-chat-"))
        saved_shop(self.folder)
        for path, name in ((FIRST, "Trolley"), (WAITING[0], "Register")):
            (self.folder / path).write_text(f"class {name}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
        graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
        self.replay = ReplayedLog(graph)
        with CALLS_BEING_ANSWERED.answering(ToolCall(request=ToolRequest(answers_a_chat=True))):
            graph.load_json(self.folder)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should replay against the file the change waits on as it is now, the other changed file forgotten until opened"):
        expect(self.replay.found).to(equal({"Trolley", "Basket", "Receipt"}))


def opened_by_names(folder: Path) -> Graph:
    """A clean engineering graph opened by names on a shop of one class a file, its module card the only file read."""
    for path in [FIRST, *WAITING]:
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(f"class {Path(path).stem.capitalize()}:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
    (folder / SHOP_CARD).parent.mkdir(parents=True, exist_ok=True)
    (folder / SHOP_CARD).write_text("# Shop\n\n## Purpose\n\nSells things.\n", encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
    graph.reads.open_names(folder)
    return graph


def modules_held(graph: Graph) -> set[str]:
    return {node.source.file for node in graph.practices.named("clean_engineering").reading.in_graph.nodes("Module")}


# The person, 2026-12-16: one graph, loaded from its json. A graph opened by names on a folder whose graph is saved
# holds what the json holds, reads again only the files that hold the hierarchy and changed since, and leaves every
# other changed file to be read when a node of it is opened.
with description("a graph opened by names on a folder whose graph is saved") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="names-from-saved-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with nothing changed since it was saved"):
        with before.all:
            folder = self.folder / "unchanged"
            folder.mkdir()
            (folder / SHOP_CARD).parent.mkdir(parents=True, exist_ok=True)
            (folder / SHOP_CARD).write_text("# Shop\n\n## Purpose\n\nSells things.\n", encoding="utf-8")
            saved_shop(folder)
            self.unchanged = folder
            self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
            self.build = counted(self.graph)
            self.graph.reads.open_names(folder)

        with it("should hold every class the saved graph holds"):
            expect(classes_held(self.graph)).to(equal({"Cart", "Till", "Basket", "Receipt"}))

        with it("should read no file"):
            expect(self.build.runs).to(equal(0))

        with it("should be opened by names"):
            expect(self.graph.reads.opened_by_names).to(be(True))

        with it("should keep each file the saved graph read as read"):
            expect(self.graph.reads.has_read(self.unchanged / FIRST)).to(be(True))

    with context("with a class file and the hierarchy changed since it was saved"):
        with before.all:
            folder = self.folder / "changed"
            folder.mkdir()
            (folder / SHOP_CARD).parent.mkdir(parents=True, exist_ok=True)
            (folder / SHOP_CARD).write_text("# Shop\n\n## Purpose\n\nSells things.\n", encoding="utf-8")
            saved_shop(folder)
            (folder / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
            (folder / "desk" / ".context").mkdir(parents=True)
            (folder / "desk" / ".context" / "module-context.md").write_text("# Desk\n\n## Purpose\n\nServes a shopper.\n", encoding="utf-8")
            self.folder_changed = folder
            self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
            self.graph.reads.open_names(folder)
            self.held = classes_held(self.graph)
            self.modules = modules_held(self.graph)

        with it("should read again the hierarchy file added since"):
            expect(self.modules).to(contain("desk"))

        with it("should hold the classes of the files unchanged as the saved graph holds them"):
            expect(self.held).to(equal({"Till", "Basket", "Receipt"}))

        with it("should keep the changed class file as not read"):
            expect(self.graph.reads.has_read(self.folder_changed / FIRST)).to(be(False))

        with context("that a node of the changed class file is then opened"):
            with before.all:
                self.graph.reads.open_files([self.folder_changed / FIRST])

            with it("should read it as it is now"):
                expect(classes_held(self.graph)).to(equal({"Trolley", "Till", "Basket", "Receipt"}))

    with context("that changed"):
        with before.all:
            folder = self.folder / "saves"
            folder.mkdir()
            (folder / SHOP_CARD).parent.mkdir(parents=True, exist_ok=True)
            (folder / SHOP_CARD).write_text("# Shop\n\n## Purpose\n\nSells things.\n", encoding="utf-8")
            saved_shop(folder)
            (folder / FIRST).write_text("class Trolley:\n    def total(self) -> int:\n        return 1\n", encoding="utf-8")
            graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
            graph.reads.open_names(folder)
            graph.reads.open_files([folder / FIRST])
            graph.reads.saving.wait_until_saved()
            self.reopened = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "clean_engineering"])
            self.build = counted(self.reopened)
            self.reopened.reads.open_names(folder)

        with it("should save what it read, so the next open by names holds it with no read"):
            expect((classes_held(self.reopened), self.build.runs)).to(equal(({"Trolley", "Till", "Basket", "Receipt"}, 0)))


# Card 68a06042552d (issue #238): on a graph opened by names, a story change replayed from the Change Log loaded the
# story map, whose view made the session's graph current again from inside the replay and read every file it shows,
# 27 s of a node edit's 1 s.
with description("a graph opened by names, replaying its Change Log as a node edit loads it") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="replayed-by-names-"))
        graph = opened_by_names(self.folder)
        graph.files_behind_on_log = lambda: {"clean_engineering": [self.folder / FIRST]}
        build = counted(graph)
        self.builds_while_replaying = None

        def replayed() -> None:
            before = build.runs
            graph.reads.current(["clean_engineering"], [self.folder / WAITING[0]])
            self.builds_while_replaying = build.runs - before

        graph.replayed_from_log = replayed
        graph.reads.current(["clean_engineering"], [self.folder / FIRST])

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should read nothing while the replay runs"):
        expect(self.builds_while_replaying).to(equal(0))


class BatchHoldingWrites:
    """A node batch on another thread, holding the Change Log's turn and the writes it has made so far
    (``FileTexts.held``), until let go."""

    def __init__(self, graph: Graph, path: Path, lines: list[str]) -> None:
        self._graph = graph
        self._path, self._lines = path, lines
        self._holding = threading.Event()
        self._let_go = threading.Event()
        self._thread = threading.Thread(target=self._held, daemon=True)
        self._thread.start()
        self._holding.wait(10)

    def _held(self) -> None:
        turns = self._graph.changes.taking_turns
        turns.acquire()
        writes = self._graph.file_texts.held()
        writes.__enter__()
        try:
            self._graph.file_texts.write(self._path, self._lines)
            self._holding.set()
            self._let_go.wait(10)
        finally:
            writes.__exit__(None, None, None)
            turns.release()

    def released(self) -> None:
        self._let_go.set()
        self._thread.join(10)


# Card b9cd2b3b9702 (Mockup, card 021408d03586): a check's refresh on another thread wrote the writes a batch on
# ux.json held so far, half its edits, and cleared them from the batch, which then answered "dictionary changed size
# during iteration" and lost links. A refresh writes the held writes only of a batch on its own thread.
with description("a graph's refresh while a node batch on another thread holds its writes") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="refresh-beside-batch-"))
        self.checked = Path(SPEC_FOLDERS.made(prefix="refresh-beside-batch-checked-"))
        graph = shop(self.folder)
        counted(graph)
        self.file = self.folder / FIRST
        self.as_before = self.file.read_text(encoding="utf-8")
        batch = BatchHoldingWrites(graph, self.file, ["class First:\n", "    pass\n"])
        graph.reads.refreshed([WAITING[0]], self.checked / "beside.json")
        self.during_batch = self.file.read_text(encoding="utf-8")
        batch.released()
        self.after_batch = self.file.read_text(encoding="utf-8")

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.checked, ignore_errors=True)

    with it("should leave the batch's file as it was while the batch holds its writes"):
        expect(self.during_batch).to(equal(self.as_before))

    with it("should leave the batch to write its file when it ends"):
        expect(self.after_batch).to(equal("class First:\n    pass\n"))


class ReadsHeld:
    """Another call holding a graph's reads on a thread of its own, as a put-off after-edit check does, until let go."""

    def __init__(self, graph: Graph) -> None:
        self._holding = threading.Event()
        self._let_go = threading.Event()
        self._thread = threading.Thread(target=self._held, args=(graph,), name="spec-reads-held", daemon=True)
        self._thread.start()
        self._holding.wait(10)

    def _held(self, graph: Graph) -> None:
        changing = graph.reads.changing
        with changing:
            self._holding.set()
            self._let_go.wait(10)

    def released(self) -> None:
        self._let_go.set()
        self._thread.join(10)


class DrawingAfterAnswer:
    """The thread that writes drawings after edits' answers, holding the change log's turn while it writes one, as
    *WritesAfterAnswer* does, its write waiting for the graph's reads."""

    def __init__(self, graph: Graph) -> None:
        self.written = threading.Event()
        self._thread = threading.Thread(target=self._drawn, args=(graph,), daemon=True)
        self._thread.start()

    def _drawn(self, graph: Graph) -> None:
        turns, reads = graph.changes.taking_turns, graph.reads
        with turns:
            with reads.unchanging_after_answer(["clean_engineering"]):
                self.written.set()

    def ended(self) -> None:
        self._thread.join(10)


def edit_took_turn(graph: Graph, seconds: float) -> bool:
    """Whether an edit on another thread took the change log's turn within seconds."""
    taken = threading.Event()

    def take() -> None:
        turns = graph.changes.taking_turns
        with turns:
            taken.set()

    threading.Thread(target=take, daemon=True).start()
    return taken.wait(seconds)


# Card 9eb5fa46b8a1: a 12-edit batch waited for the change log's turn while the thread writing drawings after edits'
# answers held it, itself waiting about 19 s for the graph's reads a put-off after-edit check held (server 14300).
with description("a drawing written after an edit's answer, holding the change log's turn, while another call holds the graph's reads") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="drawing-beside-check-"))
        graph = shop(self.folder)
        check = ReadsHeld(graph)
        self.drawing = DrawingAfterAnswer(graph)
        self.edit_took_turn = edit_took_turn(graph, 2)
        check.released()
        self.drawing.ended()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should let an edit take the change log's turn while it waits"):
        expect(self.edit_took_turn).to(equal(True))

    with it("should be written once the reads are let go"):
        expect(self.drawing.written.is_set()).to(equal(True))


# The cart with an operation a batch's edit added.
CART_PAID = "class Cart:\n    def total(self) -> int:\n        return 1\n\n    def paid(self) -> int:\n        return 2\n"


def read_from(graph: Graph, path: str) -> list:
    """The nodes the graph's Clean Engineering holds read from the file at path."""
    in_graph = graph.practices.named("clean_engineering").reading.in_graph
    return [node for node in in_graph.nodes() if node.source_file is not None and Path(node.source_file).name == Path(path).name]


def ruled_operations(graph: Graph, path: str) -> set[str]:
    """The names of the operations read from the file at path whose node rules have run (*RulesNotRun*)."""
    owed = RulesNotRun(graph.practices.named("clean_engineering").reading.in_graph.root).nodes
    return {node.name for node in read_from(graph, path) if node.type == "Operation" and node.node_id not in owed}


def owed_operations(graph: Graph, path: str) -> set[str]:
    """The names of the operations read from the file at path whose node rules are not yet run (*RulesNotRun*)."""
    owed = RulesNotRun(graph.practices.named("clean_engineering").reading.in_graph.root).nodes
    return {node.name for node in read_from(graph, path) if node.type == "Operation" and node.node_id in owed}


@contextmanager
def a_step_a_build(given_way: Callable[[GraphReads], None] = lambda reads: None) -> Iterator[None]:
    """Each build of an after-edit check's rules stage takes one step, as when a call waits for the graph's reads before
    every step; given_way is told each time the check gives way, as the call it gave way to would act then."""
    with ExitStack() as stack:
        stack.enter_context(patch.object(GraphReads, "must_give_way", new_callable=PropertyMock, return_value=True))
        stack.enter_context(patch.object(GraphReads, "give_way", side_effect=given_way, autospec=True))
        yield


class RuleFailed(Exception):
    """A rule that fails as it runs, as one meeting a node it cannot read does."""


def scope_of_read(graph: Graph, kept: list) -> ExitStack:
    """Keep in kept the graph's scope each refresh build reads with; the builds carried out as the graph's own."""
    run = GraphBuild.run

    def kept_scope(build, task, state=None) -> None:
        if task.step is BuildStep.REFRESH:
            kept.append(build.graph.scope)
        run(build, task, state)

    stack = ExitStack()
    stack.enter_context(patch.object(GraphBuild, "run", side_effect=kept_scope, autospec=True))
    return stack


def happened_in_check(graph: Graph, happened: list[str]) -> ExitStack:
    """Note in happened each build of the rules stage ("rules") and each time the graph is marked changed and unsaved
    ("saved"), each carried out as the graph's own."""
    run, changed_unsaved = GraphBuild.run, GraphReads.changed_unsaved

    def noted_run(build, task, state=None) -> None:
        run(build, task, state)
        if task.step is BuildStep.RULES:
            happened.append("rules")

    def noted_save(reads) -> None:
        happened.append("saved")
        changed_unsaved(reads)

    stack = ExitStack()
    stack.enter_context(patch.object(GraphBuild, "run", side_effect=noted_run, autospec=True))
    stack.enter_context(patch.object(GraphReads, "changed_unsaved", side_effect=noted_save, autospec=True))
    return stack


def checked_after_held_write(graph: Graph, folder: Path, checked: Path) -> None:
    """Check FIRST after an edit, then, holding a batch's writes, write FIRST with an operation added and check it again,
    as a batch's after-edit check does on the thread holding the writes."""
    graph.reads.refreshed([FIRST], checked / "held-first.json", joins=True)
    texts = graph.file_texts
    with texts.held():
        texts.write(folder / FIRST, CART_PAID.splitlines(keepends=True))
        graph.reads.refreshed([FIRST], checked / "held-again.json", joins=True)


def failure_of_check_with_rule_failing(graph: Graph, checked: Path, scopes: list) -> Exception | None:
    """Check FIRST after an edit, a step a build, while Clean Engineering's node rules fail as they run, after the
    supplements' steps ran; keep in scopes the scope each refresh build read with; answer the failure the check passed on."""
    with a_step_a_build(), scope_of_read(graph, scopes), patch.object(PracticeRuleRun, "_check_each_node", side_effect=RuleFailed(), autospec=True):
        try:
            graph.reads.refreshed([FIRST], checked, joins=True)
        except RuleFailed as failure:
            return failure
    return None


def happened_with_folder_closed_between_steps(graph: Graph, checked: Path) -> list[str]:
    """Check FIRST after an edit, a step a build, while the call the check gives way to after its first step of rules
    opens no folder; what happened, in order (``happened_in_check``)."""
    happened: list[str] = []
    given: list[int] = []

    def given_way(reads: GraphReads) -> None:
        given.append(1)
        # Once the check has read its file and run a step of its rules, a call opens no folder.
        if len(given) == 3:
            graph.scope = LoadScope(None)

    with a_step_a_build(given_way), happened_in_check(graph, happened):
        graph.reads.refreshed([FIRST], checked, joins=True)
    return happened


# A bookshop every practice reads, whose till calls the cart's add, and whose cart has a spec, a story and an aggregate.
DEPENDED_SHOP = {
    ".context/story-map.md": "# Story Map - Bookshop\n\n# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Shopper --> Add Book To Cart\n",
    ".context/bounded-context-map.md": "# Bookshop\n\n## Ordering\n\nTakes orders.\n\n### Cart\n\nKeeps what a shopper buys.\n",
    "story_tests/sell-books/fill-cart/add_book_to_cart_story.test.md": (
        "# Add Book To Cart\n\n## Scenario: Add one book\n\n- Given a shopper\n- When the shopper adds a book\n- Then the cart holds one book\n"
    ),
    SHOP_CARD: "# Shop\n\n## Purpose\n\nSells books.\n",
    FIRST: "class Cart:\n    def add(self, title: str) -> None:\n        self.title = title\n",
    "shop/till.py": "from shop.cart import Cart\n\n\nclass Till:\n    def ring(self, cart: Cart) -> None:\n        cart.add(\"book\")\n",
    "shop/cart_spec.py": "from mamba import description, it\n\nwith description('a cart'):\n    with it('holds one book'):\n        pass\n",
}
# The cart's add taking more than its till passes, which a rule of its parameters finds and its till's call reaches.
CART_TAKING_MORE = "class Cart:\n    def add(self, title: str, copies: int, gift: bool, note: str, wrap: bool, sender: str) -> None:\n        self.title = title\n"
# The cart with a second operation added to CART_PAID by a later edit.
CART_EMPTIED = CART_PAID + "\n    def emptied(self) -> None:\n        self.title = \"\"\n"


def bookshop(folder: Path) -> Graph:
    """A graph of every practice that read every file of DEPENDED_SHOP written in folder."""
    for path, text in DEPENDED_SHOP.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_text(text, encoding="utf-8")
    graph = Graph(PRACTICE_CATALOGUE.create_all())
    graph.load_files(str(folder), [practice.key for practice in graph.practices.held.values()], ["."])
    return graph


def checked_stepped_and_whole(folder: Path, checked: Path) -> tuple[Graph, Graph]:
    """Two bookshops whose cart's add was changed to CART_TAKING_MORE, each checked after the edit: the first by the
    stepped check, a step a build, the second by the same check run in one build, as a refresh no edit joins runs it."""
    stepped, whole = bookshop(folder / "stepped" / "shop"), bookshop(folder / "whole" / "shop")
    for graph, name in ((stepped, "stepped"), (whole, "whole")):
        (folder / name / "shop" / FIRST).write_text(CART_TAKING_MORE, encoding="utf-8")
    with a_step_a_build():
        stepped.reads.refreshed([FIRST], checked / "dependants-stepped.json", joins=True)
    whole.reads.refreshed([FIRST], checked / "dependants-whole.json")
    return stepped, whole


def findings_of(graph: Graph) -> list[tuple[str, str, str, str]]:
    """Every violation on every practice's nodes, as the practice, the node, the rule and the message, sorted."""
    found = []
    for practice in graph.practices.opened.values():
        for node in practice.reading.in_graph.nodes():
            found.extend((practice.key, node.node_id, violation.rule, violation.message) for violation in node.rules.violations)
    return sorted(found)


def not_yet_run_of(graph: Graph) -> dict[str, tuple[list[str], list[str]]]:
    """Each practice's checks over the whole practice and nodes whose rules are not yet run (*RulesNotRun*), sorted."""
    held = {}
    for practice in graph.practices.opened.values():
        not_run = RulesNotRun(practice.reading.in_graph.root)
        held[practice.key] = (sorted(not_run.checks), sorted(not_run.nodes))
    return held


def checked_with_second_edit_between_steps(graph: Graph, folder: Path, checked: Path) -> None:
    """Check FIRST after an edit writes CART_PAID, a step a build, while the call the check gives way to after its first
    step of rules is a second edit of FIRST, writing CART_EMPTIED and reading it with no rule run, as an edit reads its
    file; then the second edit's own check."""
    (folder / FIRST).write_text(CART_PAID, encoding="utf-8")
    given: list[int] = []

    def second_edit() -> None:
        (folder / FIRST).write_text(CART_EMPTIED, encoding="utf-8")
        graph.reads.refresh([str(folder / FIRST)], checks=False)

    def given_way(reads: GraphReads) -> None:
        given.append(1)
        if len(given) != 3:
            return
        edit = threading.Thread(target=second_edit)
        changing = reads.changing
        with changing.let_go():
            edit.start()
            edit.join(30)

    with a_step_a_build(given_way):
        graph.reads.refreshed([FIRST], checked / "second-edit-first.json", joins=True)
    graph.reads.refreshed([FIRST], checked / "second-edit-again.json", joins=True)


# The review of 003d555dc (card 628b5964ad27): the check stepping its rules tested whether its files were held checked
# before a batch's held writes were written, gave up without keeping what its steps ran when its files left the graph's
# folder, and marked the graph stale, and every rule of a failed step run, when one rule failed.
with description("a graph's after-edit check, which reads its file and then runs its rules a step at a time") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="stepped-check-"))
        self.checked = Path(SPEC_FOLDERS.made(prefix="stepped-checked-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.checked, ignore_errors=True)

    with context("that reads a change whose node has dependants, beside the same check in one build"):
        with before.all:
            self.stepped, self.whole = checked_stepped_and_whole(self.folder / "dependants", self.checked)

        with it("should find what the check in one build finds"):
            expect(findings_of(self.stepped)).to(equal(findings_of(self.whole)))

        with it("should leave the same rules not yet run as the check in one build"):
            expect(not_yet_run_of(self.stepped)).to(equal(not_yet_run_of(self.whole)))

    with context("with a second edit of the same file made between its steps"):
        with before.all:
            folder = self.folder / "second-edit"
            self.graph = graph = shop(folder)
            checked_with_second_edit_between_steps(graph, folder, self.checked)

        with it("should read the second edit into the graph"):
            expect({node.name for node in read_from(self.graph, FIRST)}).to(contain("emptied"))

        with it("should run the rules of the second edit's nodes"):
            expect(ruled_operations(self.graph, FIRST)).to(contain("emptied"))

    with context("that checks a file a batch's held write changed, after a check of the same file"):
        with before.all:
            folder = self.folder / "held"
            self.graph = graph = shop(folder)
            checked_after_held_write(graph, folder, self.checked)

        with it("should read the held write into the graph"):
            expect({node.name for node in read_from(self.graph, FIRST)}).to(contain("paid"))

        with it("should run the rules of the nodes read from the file"):
            expect(ruled_operations(self.graph, FIRST)).to(contain("paid"))

    with context("whose rules fail in a step after the steps before it ran"):
        with before.all:
            folder = self.folder / "failing"
            self.graph = graph = shop(folder)
            (folder / FIRST).write_text(CART_PAID, encoding="utf-8")
            self.scopes: list = []
            self.failure = failure_of_check_with_rule_failing(graph, self.checked / "failing.json", self.scopes)

        with it("should pass the failure on to the check"):
            expect(self.failure).to(be_a(RuleFailed))

        with it("should hold the file as read"):
            expect({node.name for node in read_from(self.graph, FIRST)}).to(contain("paid"))

        with it("should leave the graph not stale"):
            expect(self.graph.reads.stale_because).to(be_none)

        with it("should keep the rules of the failed step owed"):
            expect(owed_operations(self.graph, FIRST)).to(contain("paid"))

        with it("should put the graph's scope back as the read left it"):
            expect(self.graph.scope).to(be(self.scopes[-1]))

    with context("whose files a call given way to between its steps takes out of the graph's folder"):
        with before.all:
            folder = self.folder / "taken-out"
            graph = shop(folder)
            (folder / FIRST).write_text(CART_PAID, encoding="utf-8")
            self.happened = happened_with_folder_closed_between_steps(graph, self.checked / "taken-out.json")

        with it("should save what the steps before it ran"):
            expect(self.happened[self.happened.index("rules"):]).to(contain("saved"))


def ruled_after_read(folder: Path, since: int, finished: bool) -> tuple[RefreshedFiles, list[Path]]:
    """The files a refresh read with no rule run, the graph then at revision 4, and a step of the rules stage that took
    the graph from revision since to since + 1, finishing the stage when finished; with the files read."""
    file = folder / "cart.py"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text("class Cart:\n    pass\n", encoding="utf-8")
    refreshed = RefreshedFiles()
    refreshed.keep(RefreshedFiles.states_of([file]), 4, checked=False)
    refreshed.ruled(since, since + 1, finished)
    return refreshed, [file]


class EditDuringRules:
    """An after-edit check of one file, during whose rules stage a node edit comes to wait for the graph's reads, as one
    made right after a hand edit does: at the first node the practice keyed practice checks, the edit takes the graph's
    reads on a thread of its own, as an edit's call does. Notes in order each node the practice checks ("node") and the
    edit holding the graph's reads ("edit"), and what the edit found of the file's nodes."""

    def __init__(self, graph: Graph, practice: str) -> None:
        self._graph = graph
        self._practice = practice
        self.order: list[str] = []
        self._edit: threading.Thread | None = None

    def checked(self, file: str, checked: Path) -> None:
        """Check file after its edit as the chat bar's check does, the edit coming at the practice's first node checked."""
        check_node = PracticeRuleRun._check_node

        def noted(run: PracticeRuleRun, node, context, covering, only) -> None:
            if run._part.practice.key == self._practice:
                self.order.append("node")
                self._edit_come()
            check_node(run, node, context, covering, only)

        with patch.object(PracticeRuleRun, "_check_node", side_effect=noted, autospec=True):
            self._graph.reads.refreshed([file], checked, joins=True)
        if self._edit is not None:
            self._edit.join(10)

    def _edit_come(self) -> None:
        """Start the edit once, and go on only when it waits for the graph's reads, as the check's next node finds it."""
        if self._edit is not None:
            return
        self._edit = threading.Thread(target=self._edited, name="node edit", daemon=True)
        self._edit.start()
        changing = self._graph.reads.changing
        for _ in range(1000):
            if changing.waiters:
                return
            threading.Event().wait(0.001)

    def _edited(self) -> None:
        with ExitStack() as held:
            held.enter_context(self._graph.reads.taken())
            self.order.append("edit")

    @property
    def nodes_checked_before_edit(self) -> int:
        """How many nodes the practice checked before the edit held the graph's reads."""
        return self.order.index("edit") if "edit" in self.order else len(self.order)


def edited_by_hand(folder: Path, file: str, old: str, new: str) -> None:
    path = folder / file
    path.write_text(path.read_text(encoding="utf-8").replace(old, new), encoding="utf-8")


def stories_graph(folder: Path) -> Graph:
    """A stories graph that read the story map and Delete Ticket's scenarios."""
    for file, text in ((STORY_MAP, STORY_MAP_TEXT), (SCENARIOS, SCENARIOS_TEXT)):
        (folder / file).parent.mkdir(parents=True, exist_ok=True)
        (folder / file).write_text(text, encoding="utf-8")
    graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
    graph.load_files(str(folder), ["stories"], ["."])
    return graph


# Card bdf717056bba, 2026-12-20: node edits made right after a hand edit waited 8 to 17 s for the graph's reads behind
# the chat bar's check of that file, which held them through a whole practice's rules; Clean Engineering's took 3 s on a
# warm graph and 14 to 28 s after a start. The same held for every practice, a story.rename waiting 2 to 5 s.
with description("a node edit that comes while an after-edit check runs a practice's rules") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="edit-during-rules-"))
        self.checked = Path(SPEC_FOLDERS.made(prefix="edit-during-rules-checked-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)
        shutil.rmtree(self.checked, ignore_errors=True)

    with context("of a Clean Engineering code file"):
        with before.all:
            folder = self.folder / "code"
            self.graph = graph = shop(folder)
            (folder / FIRST).write_text(CART_PAID, encoding="utf-8")
            self.edit = EditDuringRules(graph, "clean_engineering")
            self.edit.checked(FIRST, self.checked / "code.json")
            self.whole = shop(self.folder / "whole")
            (self.folder / "whole" / FIRST).write_text(CART_PAID, encoding="utf-8")
            self.whole.reads.refreshed([FIRST], self.checked / "whole.json")

        with it("should take the graph's reads at the node the practice was checking when it came"):
            expect(self.edit.nodes_checked_before_edit).to(equal(1))

        with it("should still run the rules of every node read from the file"):
            expect(owed_operations(self.graph, FIRST)).to(equal(set()))

        with it("should find what the same check in one build finds"):
            expect(findings_of(self.graph)).to(equal(findings_of(self.whole)))

    with context("of a Stories scenarios file"):
        with before.all:
            folder = self.folder / "stories"
            self.graph = graph = stories_graph(folder)
            edited_by_hand(folder, SCENARIOS, "deletes the ticket's card", "removes the ticket's card")
            self.edit = EditDuringRules(graph, "stories")
            self.edit.checked(SCENARIOS, self.checked / "stories.json")

        with it("should take the graph's reads at the node the practice was checking when it came"):
            expect(self.edit.nodes_checked_before_edit).to(equal(1))


# The review of 003d555dc (card 1e84700583e6): a check's rules stage holds its files checked only once it finished, with
# nothing else changing the graph between its read and its steps.
with description("the files a graph's last refresh read, as the steps of an after-edit check's rules stage rule them") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="ruled-files-"))

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a stage that finished, nothing changing the graph between"):
        with before.all:
            self.refreshed, self.files = ruled_after_read(self.folder / "finished", 4, True)

        with it("should hold the files checked"):
            expect(self.refreshed.hold(self.files, 5)).to(equal(True))

    with context("with a step that left steps to take"):
        with before.all:
            self.refreshed, self.files = ruled_after_read(self.folder / "steps-left", 4, False)

        with it("should hold the files read"):
            expect(self.refreshed.hold(self.files, 5, checks=False)).to(equal(True))

        with it("should not hold the files checked"):
            expect(self.refreshed.hold(self.files, 5)).to(equal(False))

    with context("with the graph changed between the read and the step"):
        with before.all:
            self.refreshed, self.files = ruled_after_read(self.folder / "changed-between", 5, True)

        with it("should not hold the files"):
            expect(self.refreshed.hold(self.files, 6, checks=False)).to(equal(False))


# Card 789435d8660d: a story's scenarios are read once their story opens; the read of every file and a file the Files app
# opens for itself still read them.
with description("the files a page lists, read for every file and read for themselves") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="trees-read-"))
        for file, text in ((STORY_MAP, STORY_MAP_TEXT), (SCENARIOS, SCENARIOS_TEXT)):
            (self.folder / file).parent.mkdir(parents=True, exist_ok=True)
            (self.folder / file).write_text(text, encoding="utf-8")
        self.graph = Graph([practice for practice in PRACTICE_CATALOGUE.create_all() if practice.key == "stories"])
        self.graph.load_json(self.folder)
        self.listed = [self.folder / STORY_MAP, self.folder / SCENARIOS]

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should still name a story's scenarios among the files a read of every file waits on"):
        expect([file.name for file in self.graph.reads.waiting_among(self.listed)]).to(equal(["remove_tickets_story.test.md"]))

    with it("should read a story's scenarios that the Files app opens for themselves"):
        self.graph.reads.open_files([self.folder / SCENARIOS])
        expect(self.graph.reads.has_read(self.folder / SCENARIOS)).to(be(True))


def edit_within(graph: Graph, seconds: float) -> tuple[bool, GraphHeldElsewhere | None]:
    """Whether an edit that waits for the graph no longer than seconds was made, and why it was not."""
    unchanging = graph.reads.unchanging(["clean_engineering"], within=seconds)
    try:
        unchanging.__enter__()
    except GraphHeldElsewhere as failure:
        return False, failure
    unchanging.__exit__(None, None, None)
    return True, None


# Card d0a4d2f67de2, 2026-12-19: the person's rename of a sub-epic in the Knowledge Graph said Saving for minutes and
# never answered, its graph.batch waiting for the graph's reads behind another call's read of it.
with description("an edit that waits for the graph no longer than its limit, while another call holds the graph's reads") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="held-past-limit-"))
        graph = shop(self.folder)
        check = ReadsHeld(graph)
        self.entered, self.failure = edit_within(graph, 0.05)
        check.released()
        self.edit_took_turn = edit_took_turn(graph, 2)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should make no change"):
        expect(self.entered).to(equal(False))

    with it("should name what held the graph and how long the edit waited"):
        expect(str(self.failure)).to(equal("The graph was held by the thread spec-reads-held for longer than 0.05 s, so the edit was not made: try it again once that is done."))

    with it("should let go of the change log's turn, so the next edit takes it"):
        expect(self.edit_took_turn).to(equal(True))
