"""Windows: the open windows of one project, each synchronized as the parent that drives the others, a child that
follows the parent, or off, neither driving nor following."""
import threading
import time

from expects import be_empty, equal, expect, raise_error
from mamba import before, describe, it

from harness.windows.windows import (
    CHILD,
    OFF,
    PARENT,
    WINDOW_CLOSED_AFTER_SECONDS,
    UnknownSyncError,
    UnknownTopicError,
    UnknownWindowKindError,
    WINDOW_KINDS,
    WINDOWS_CHANGED,
    WindowNotOpenError,
    Windows,
)


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def said(messages) -> list:
    """What the other windows said, leaving out the hub telling a window the windows changed."""
    return [message for message in messages if message.topic != WINDOWS_CHANGED]


def topics(messages) -> list[tuple[str, str]]:
    """Who said what, of what the other windows said."""
    return [(message.window, message.topic) for message in said(messages)]


def told(messages) -> list[tuple[str, str]]:
    """Who said what, the hub telling a window the windows changed included."""
    return [(message.window, message.topic) for message in messages]


def syncs(windows: Windows) -> list[tuple[str, str]]:
    return [(window.window, window.sync) for window in windows.windows]


with describe(Windows):
    with before.each:
        self.clock = Clock()
        self.windows = Windows(self.clock)
        self.windows.join("explorer-1", "file-explorer", "File Explorer")
        self.windows.join("viewer-1", "content-viewer", "Content Viewer")
        self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")
        # Each page reads the windows as it joins; the first two read them again once all three are open.
        self.windows.join("explorer-1", "file-explorer", "File Explorer")
        self.windows.join("viewer-1", "content-viewer", "Content Viewer")

    with describe("windows that joined"):
        with it("should make the first the parent and the others its children"):
            expect(syncs(self.windows)).to(equal([("explorer-1", PARENT), ("viewer-1", CHILD), ("graph-1", CHILD)]))

        with it("should keep a window's sync when it joins again to say it is still open"):
            self.windows.choose_sync("graph-1", OFF)
            self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")
            expect(syncs(self.windows)[2]).to(equal(("graph-1", OFF)))

    with describe("a selection made in the parent"):
        with before.each:
            self.windows.publish("explorer-1", "selection", '{"files": [{"path": "src/order.py"}]}')

        with it("should be followed by every child"):
            expect(topics(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(equal([("explorer-1", "selection")]))

        with it("should not be followed by the parent that made it"):
            expect(said(self.windows.since_each({"explorer-1": 0})["explorer-1"])).to(be_empty)

        with it("should carry the payload the window wrote"):
            expect(self.windows.since_each({"graph-1": 0})["graph-1"][0].payload).to(equal('{"files": [{"path": "src/order.py"}]}'))

        with it("should carry the kind of the window that made it"):
            expect(self.windows.since_each({"graph-1": 0})["graph-1"][0].kind).to(equal("file-explorer"))

        with it("should not be read again once a window asked past its version"):
            expect(said(self.windows.since_each({"viewer-1": self.windows.version})["viewer-1"])).to(be_empty)

    # Card 17d7688e8ff0: a page asked once a second for each of its windows; it now asks once for all of them.
    with describe("the windows of one page asking together"):
        with before.each:
            self.windows.publish("explorer-1", "selection", '{"files": [{"path": "src/order.py"}]}')
            self.answered = self.windows.since_each({"viewer-1": 0, "graph-1": self.windows.version, "explorer-1": 0})

        with it("should answer each window what it follows after the version it gives"):
            expect({window: topics(messages) for window, messages in self.answered.items()}).to(equal({"viewer-1": [("explorer-1", "selection")], "graph-1": [], "explorer-1": []}))

        with it("should keep each window that asked open"):
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS / 2
            self.windows.since_each({"viewer-1": 0})
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS * 1.2
            expect([window.window for window in self.windows.windows]).to(equal(["viewer-1"]))

        with it("should tell a window the hub does not hold that the windows changed"):
            expect(told(self.windows.since_each({"gone-1": 0})["gone-1"])).to(equal([("", WINDOWS_CHANGED)]))

    # Card 0515f1bd9a44: an idle page asked once a second, about 65 times a minute; it now holds one ask open, which the
    # hub answers as soon as there is something to follow.
    with describe("the windows of one page waiting for news"):
        with before.each:
            self.since = self.windows.version
            self.answers = []
            self.waiting = threading.Thread(target=lambda: self.answers.append(self.windows.since_each({"viewer-1": self.since}, wait_seconds=5)))

        with it("should answer at once what a window already follows"):
            self.windows.publish("explorer-1", "selection", "{}")
            started = time.monotonic()
            answered = self.windows.since_each({"viewer-1": self.since}, wait_seconds=5)
            expect([time.monotonic() - started < 0.5, topics(answered["viewer-1"])]).to(equal([True, [("explorer-1", "selection")]]))

        with it("should answer as soon as another window says what a person did"):
            started = time.monotonic()
            self.waiting.start()
            time.sleep(0.02)
            self.windows.publish("explorer-1", "selection", "{}")
            self.waiting.join(5)
            expect([time.monotonic() - started < 0.5, [topics(answer["viewer-1"]) for answer in self.answers]]).to(equal([True, [[("explorer-1", "selection")]]]))

        with it("should answer as soon as another window joins"):
            started = time.monotonic()
            self.waiting.start()
            time.sleep(0.02)
            self.windows.join("node-1", "node-editor", "Node Editor")
            self.waiting.join(5)
            expect([time.monotonic() - started < 0.5, [told(answer["viewer-1"]) for answer in self.answers]]).to(equal([True, [[("", WINDOWS_CHANGED)]]]))

        with it("should answer nothing new once its wait runs out"):
            started = time.monotonic()
            answered = self.windows.since_each({"viewer-1": self.since}, wait_seconds=0.05)
            expect([time.monotonic() - started >= 0.05, answered]).to(equal([True, {"viewer-1": []}]))

    with describe("a window made the parent"):
        with before.each:
            self.windows.choose_sync("graph-1", PARENT)
            self.windows.publish("explorer-1", "selection", "{}")
            self.windows.publish("graph-1", "selection", "{}")

        with it("should make the former parent a child"):
            expect(syncs(self.windows)).to(equal([("explorer-1", CHILD), ("viewer-1", CHILD), ("graph-1", PARENT)]))

        with it("should have the children follow only its selection"):
            expect(topics(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(equal([("graph-1", "selection")]))

        with it("should follow no child's selection"):
            expect(said(self.windows.since_each({"graph-1": 0})["graph-1"])).to(be_empty)

        with it("should still have every window follow another's filter"):
            self.windows.publish("explorer-1", "filter", "{}")
            expect(topics(self.windows.since_each({"graph-1": 0})["graph-1"])).to(equal([("explorer-1", "filter")]))

        # Card 1a0d457442ba: a node opened or closed in one pane is opened or closed in every synced pane, both ways.
        with it("should have the parent follow a child's nodes opened and closed"):
            self.windows.publish("explorer-1", "opened", "{}")
            expect(topics(self.windows.since_each({"graph-1": 0})["graph-1"])).to(equal([("explorer-1", "opened")]))

        with it("should have a child follow the parent's nodes opened and closed"):
            self.windows.publish("graph-1", "opened", "{}")
            expect(topics(self.windows.since_each({"viewer-1": 0})["viewer-1"])[-1:]).to(equal([("graph-1", "opened")]))

    with describe("a window turned off"):
        with before.each:
            self.windows.choose_sync("viewer-1", OFF)

        with it("should follow no selection of the parent"):
            self.windows.publish("explorer-1", "selection", "{}")
            expect(said(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(be_empty)

        with it("should follow no filter"):
            self.windows.publish("graph-1", "filter", "{}")
            expect(said(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(be_empty)

        with it("should have no window follow its filter"):
            self.windows.publish("viewer-1", "filter", "{}")
            expect(said(self.windows.since_each({"graph-1": 0})["graph-1"])).to(be_empty)

        with it("should follow no node opened or closed in another window"):
            self.windows.publish("graph-1", "opened", "{}")
            expect(said(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(be_empty)

        with it("should have no window follow the nodes opened and closed in it"):
            self.windows.publish("viewer-1", "opened", "{}")
            expect(said(self.windows.since_each({"graph-1": 0})["graph-1"])).to(be_empty)

        with it("should follow the parent again once it is a child"):
            self.windows.publish("explorer-1", "selection", "{}")
            self.windows.choose_sync("viewer-1", CHILD)
            expect(topics(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(equal([("explorer-1", "selection")]))

    with describe("the parent turned off"):
        with before.each:
            self.windows.choose_sync("explorer-1", OFF)
            self.windows.publish("explorer-1", "selection", "{}")

        with it("should drive no child"):
            expect(said(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(be_empty)

        with it("should make the child open longest the parent, so no window follows nobody"):
            expect([sync for _, sync in syncs(self.windows)]).to(equal([OFF, PARENT, CHILD]))

    with describe("the parent made a child"):
        with it("should make the child open longest before it the parent in its place"):
            self.windows.choose_sync("explorer-1", CHILD)
            expect([sync for _, sync in syncs(self.windows)]).to(equal([CHILD, PARENT, CHILD]))

    with describe("the only window made a child"):
        with before.each:
            self.lone = Windows(self.clock)
            self.lone.join("graph-1", "knowledge-graph", "Knowledge Graph")
            self.lone.choose_sync("graph-1", CHILD)

        with it("should stay a child when the windows are read again"):
            expect(syncs(self.lone)).to(equal([("graph-1", CHILD)]))

        with it("should stay a child once another window joins, which drives it"):
            self.lone.join("explorer-1", "file-explorer", "File Explorer")
            expect(syncs(self.lone)).to(equal([("graph-1", CHILD), ("explorer-1", PARENT)]))

    with describe("the parent made a child while every other window is off"):
        with it("should leave no window the parent rather than make it the parent again"):
            self.windows.choose_sync("viewer-1", OFF)
            self.windows.choose_sync("graph-1", OFF)
            self.windows.choose_sync("explorer-1", CHILD)
            expect(syncs(self.windows)).to(equal([("explorer-1", CHILD), ("viewer-1", OFF), ("graph-1", OFF)]))

    with describe("a window a person made a child"):
        with it("should not take the parent when the parent leaves"):
            self.windows.choose_sync("viewer-1", OFF)
            self.windows.choose_sync("viewer-1", CHILD)
            self.windows.leave("explorer-1")
            expect(syncs(self.windows)).to(equal([("viewer-1", CHILD), ("graph-1", PARENT)]))

    # Card d3f8c9ab4cb8: a window a person had made the parent, then demoted by another's Parent choice, kept the mark of a
    # person's choice, so with two windows no window was the parent once the new parent closed.
    with describe("a parent a person chose, made a child by another window made the parent"):
        with before.each:
            self.pair = Windows(self.clock)
            self.pair.join("graph-1", "knowledge-graph", "Knowledge Graph")
            self.pair.join("explorer-1", "file-explorer", "File Explorer")
            self.pair.choose_sync("graph-1", PARENT)
            self.pair.choose_sync("explorer-1", PARENT)

        with it("should take the parent again when the new parent leaves"):
            self.pair.leave("explorer-1")
            expect(syncs(self.pair)).to(equal([("graph-1", PARENT)]))

    # From the review of d3f8c9ab4cb8: a hand-over after a new parent leaves still never goes to a window a person made a
    # child, even one that joined before the window that takes it.
    with describe("a window a person made a child, beside a parent made a child by another window made the parent"):
        with it("should stay a child when the new parent leaves"):
            pair = Windows(self.clock)
            pair.join("explorer-1", "file-explorer", "File Explorer")
            pair.join("graph-1", "knowledge-graph", "Knowledge Graph")
            pair.choose_sync("explorer-1", CHILD)
            pair.join("viewer-1", "content-viewer", "Content Viewer")
            pair.choose_sync("viewer-1", PARENT)
            pair.leave("viewer-1")
            expect(syncs(pair)).to(equal([("explorer-1", CHILD), ("graph-1", PARENT)]))

    with describe("a window turned off and on again, made a child by another window made the parent"):
        with it("should take the parent again when the new parent leaves"):
            pair = Windows(self.clock)
            pair.join("graph-1", "knowledge-graph", "Knowledge Graph")
            pair.join("explorer-1", "file-explorer", "File Explorer")
            pair.choose_sync("graph-1", OFF)
            pair.choose_sync("graph-1", PARENT)
            pair.choose_sync("explorer-1", PARENT)
            pair.leave("explorer-1")
            expect(syncs(pair)).to(equal([("graph-1", PARENT)]))

    # A page orders the hub's answers by their version, so an answer that left the hub before a change never draws over it.
    with describe("the version of the windows"):
        with it("should grow when a sync is chosen"):
            before_choice = self.windows.version
            self.windows.choose_sync("graph-1", PARENT)
            expect(self.windows.version > before_choice).to(equal(True))

        with it("should grow when a window joins"):
            before_joining = self.windows.version
            self.windows.join("story-1", "practice-explorer", "Story Explorer")
            expect(self.windows.version > before_joining).to(equal(True))

        with it("should grow when the parent leaves and hands the parent on"):
            before_leaving = self.windows.version
            self.windows.leave("explorer-1")
            expect(self.windows.version > before_leaving).to(equal(True))

        with it("should stay as it was when a window joins again to say it is still open"):
            before_joining = self.windows.version
            self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")
            expect(self.windows.version).to(equal(before_joining))

    # The person, 2026-12-17: "why does KG keep refreshing": each page joined again every second to read the windows,
    # though nothing had changed, and asked what to follow from a version it never moved past (card ad6c6621f2ec). A
    # window asks only what to follow, and is told when the windows it read changed, so it joins again only then.
    with describe("a window that read the windows when it last joined"):
        with it("should be told nothing more while no window joins, leaves or changes its sync"):
            expect(self.windows.since_each({"viewer-1": self.windows.version})["viewer-1"]).to(be_empty)

        with it("should be told the windows changed once another window joins"):
            self.windows.join("story-1", "practice-explorer", "Story Explorer")
            expect(told(self.windows.since_each({"viewer-1": self.windows.version})["viewer-1"])).to(equal([("", WINDOWS_CHANGED)]))

        with it("should be told the windows changed once another window is made the parent"):
            self.windows.choose_sync("graph-1", PARENT)
            expect(told(self.windows.since_each({"viewer-1": self.windows.version})["viewer-1"])).to(equal([("", WINDOWS_CHANGED)]))

        with it("should be told nothing more once it joined again to read them"):
            self.windows.join("story-1", "practice-explorer", "Story Explorer")
            self.windows.join("viewer-1", "content-viewer", "Content Viewer")
            expect(self.windows.since_each({"viewer-1": self.windows.version})["viewer-1"]).to(be_empty)

        with it("should be told the windows changed while it is off"):
            self.windows.choose_sync("viewer-1", OFF)
            self.windows.join("viewer-1", "content-viewer", "Content Viewer")
            self.windows.join("story-1", "practice-explorer", "Story Explorer")
            expect(told(self.windows.since_each({"viewer-1": self.windows.version})["viewer-1"])).to(equal([("", WINDOWS_CHANGED)]))

        with it("should be told it after what the parent selected"):
            self.windows.join("story-1", "practice-explorer", "Story Explorer")
            self.windows.publish("explorer-1", "selection", "{}")
            expect(told(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(equal([("explorer-1", "selection"), ("", WINDOWS_CHANGED)]))

        # From the review of card ad6c6621f2ec: the page knew the notice by its topic's word, written again in TypeScript.
        with it("should be told it in the one message marked as telling the windows changed"):
            self.windows.join("story-1", "practice-explorer", "Story Explorer")
            self.windows.publish("explorer-1", "selection", "{}")
            expect([message.tells_windows_changed for message in self.windows.since_each({"viewer-1": 0})["viewer-1"]]).to(equal([False, True]))

    with describe("a window that stopped asking while another asks"):
        with it("should drop from the windows open, telling the one that asks"):
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS + 1
            told_viewer = told(self.windows.since_each({"viewer-1": self.windows.version})["viewer-1"])
            expect((told_viewer, [window.window for window in self.windows.windows])).to(equal(([("", WINDOWS_CHANGED)], ["viewer-1"])))

    with describe("a window the hub does not hold, as after the cdd server started again"):
        with it("should be told the windows changed, so it joins again"):
            expect(told(self.windows.since_each({"story-9": 40})["story-9"])).to(equal([("", WINDOWS_CHANGED)]))

    with describe("the windows as answered"):
        with it("should be copies a caller cannot change the hub through"):
            self.windows.windows[0].sync = OFF
            expect(syncs(self.windows)[0]).to(equal(("explorer-1", PARENT)))

    with describe("a window that joins again under another title"):
        with it("should show the title and kind it joined with last"):
            self.windows.join("graph-1", "practice-explorer", "Story Explorer")
            expect([(window.kind, window.title) for window in self.windows.windows][2]).to(equal(("practice-explorer", "Story Explorer")))

    with describe("a selection a window made before it was the parent"):
        with it("should not be followed once it is the parent"):
            self.windows.publish("graph-1", "selection", "{}")
            self.windows.choose_sync("graph-1", PARENT)
            expect(said(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(be_empty)

    with describe("a filter a window made while it was off"):
        with it("should not be followed once it is on again"):
            self.windows.choose_sync("graph-1", OFF)
            self.windows.publish("graph-1", "filter", "{}")
            self.windows.choose_sync("graph-1", CHILD)
            expect(said(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(be_empty)

    with describe("a sync chosen for a window"):
        with it("should refuse a window that is not open"):
            expect(lambda: self.windows.choose_sync("story-1", PARENT)).to(raise_error(WindowNotOpenError))

        with it("should refuse a sync other than parent, child or off"):
            expect(lambda: self.windows.choose_sync("graph-1", "on")).to(raise_error(UnknownSyncError))

    with describe("a parent that stopped asking"):
        with before.each:
            # The two children keep asking; the parent asks no more.
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS / 2
            self.windows.since_each({"viewer-1": 0})["viewer-1"]
            self.windows.since_each({"graph-1": 0})["graph-1"]
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS + 1
            self.windows.since_each({"viewer-1": 0})["viewer-1"]
            self.windows.since_each({"graph-1": 0})["graph-1"]

        with it("should drop from the windows open"):
            expect([window.window for window in self.windows.windows]).to(equal(["viewer-1", "graph-1"]))

        with it("should make the child open longest the parent in its place"):
            expect([sync for _, sync in syncs(self.windows)]).to(equal([PARENT, CHILD]))

        with it("should have the next window that joins follow it"):
            self.windows.join("story-1", "practice-explorer", "Story Explorer")
            expect(syncs(self.windows)[2]).to(equal(("story-1", CHILD)))

    with describe("a window that left"):
        with it("should drop from the windows open"):
            self.windows.leave("graph-1")
            expect([window.window for window in self.windows.windows]).to(equal(["explorer-1", "viewer-1"]))

    with describe("the parent that left"):
        with before.each:
            self.windows.leave("explorer-1")

        with it("should make the child open longest the parent in its place"):
            expect(syncs(self.windows)).to(equal([("viewer-1", PARENT), ("graph-1", CHILD)]))

        with it("should be the parent again when it joins again, as a page reloaded does"):
            self.windows.join("explorer-1", "file-explorer", "File Explorer")
            expect(syncs(self.windows)).to(equal([("viewer-1", CHILD), ("graph-1", CHILD), ("explorer-1", PARENT)]))

        with it("should join as a child once a person made another window the parent meanwhile"):
            self.windows.choose_sync("graph-1", PARENT)
            self.windows.join("explorer-1", "file-explorer", "File Explorer")
            expect(syncs(self.windows)).to(equal([("viewer-1", CHILD), ("graph-1", PARENT), ("explorer-1", CHILD)]))

    with describe("a page reloaded, whose windows all leave and then join again in another order"):
        with before.each:
            # The page's windows leave one after another as it unloads, each handed the parent the one before left.
            self.windows.leave("explorer-1")
            self.windows.leave("viewer-1")
            self.windows.leave("graph-1")
            self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")
            self.windows.join("viewer-1", "content-viewer", "Content Viewer")
            self.windows.join("explorer-1", "file-explorer", "File Explorer")

        with it("should make the window that was the parent before the reload the parent again"):
            expect(syncs(self.windows)).to(equal([("graph-1", CHILD), ("viewer-1", CHILD), ("explorer-1", PARENT)]))

    with describe("a parent that left longer ago than a window stays open without asking"):
        with it("should join as a child, the parent staying with the window that holds it now"):
            self.windows.leave("explorer-1")
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS / 2
            self.windows.since_each({"viewer-1": 0, "graph-1": 0})
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS + 1
            self.windows.since_each({"viewer-1": 0, "graph-1": 0})
            self.windows.join("explorer-1", "file-explorer", "File Explorer")
            expect(syncs(self.windows)).to(equal([("viewer-1", PARENT), ("graph-1", CHILD), ("explorer-1", CHILD)]))

    with describe("a page reloaded after another window was handed the parent by an earlier reload's leave"):
        with it("should make the parent before this reload the parent again, not the one of the reload before"):
            self.windows.leave("explorer-1")
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS / 2
            self.windows.since_each({"viewer-1": 0, "graph-1": 0})
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS + 1
            self.windows.since_each({"viewer-1": 0, "graph-1": 0})
            self.windows.leave("viewer-1")
            self.windows.leave("graph-1")
            self.windows.join("explorer-1", "file-explorer", "File Explorer")
            self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")
            self.windows.join("viewer-1", "content-viewer", "Content Viewer")
            expect(syncs(self.windows)).to(equal([("explorer-1", CHILD), ("graph-1", CHILD), ("viewer-1", PARENT)]))

    with describe("a topic no window follows"):
        with it("should be refused"):
            expect(lambda: self.windows.publish("explorer-1", "zoom", "{}")).to(raise_error(UnknownTopicError))

    # Card c4f072ef9c9d: the page listed the kinds of window and made each window's id itself; the hub answers both.
    with describe("a window opening in a tab that has not opened it before"):
        with before.each:
            self.id = self.windows.new_window_id("knowledge-graph")

        with it("should be given an id named by its kind"):
            expect(self.id.startswith("knowledge-graph-")).to(equal(True))

        with it("should be given an id no open window has"):
            expect(self.id in [window.window for window in self.windows.windows]).to(equal(False))

        with it("should be given another id than the window opened before it"):
            expect(self.windows.new_window_id("knowledge-graph")).not_to(equal(self.id))

    with describe("the kinds of window"):
        with it("should be the UIs that open as windows of their own"):
            expect(self.windows.kinds).to(equal(list(WINDOW_KINDS)))

        with it("should hold the node editor"):
            expect("node-editor" in self.windows.kinds).to(equal(True))

        # Card 1a0d457442ba: the Story UI pane has the same Parent, Child and Off toggle as every other pane.
        with it("should hold the Story UI"):
            expect("story-ui" in self.windows.kinds).to(equal(True))

    with describe("a window of a kind no UI is"):
        with it("should be refused an id"):
            expect(lambda: self.windows.new_window_id("board-view")).to(raise_error(UnknownWindowKindError))

        with it("should be refused a join"):
            expect(lambda: self.windows.join("board-1", "board-view", "Board")).to(raise_error(UnknownWindowKindError))

    with describe("a window's sync toggle"):
        with it("should offer Child next to the parent, Off next to a child and Parent next to a window that is off"):
            self.windows.choose_sync("graph-1", OFF)
            expect([window.next_sync for window in self.windows.windows]).to(equal([CHILD, OFF, PARENT]))


# The pane the person made the parent of the guidance page's layout leads the hub, so the parent they chose stays the
# parent after a cdd server restart, whichever window joins first (card 6ca69e300aec: after a restart the Content
# Viewer joined first, took the parent, and a press in the Knowledge Graph, a child, showed nothing).
with describe("windows of a project whose layout makes a pane the parent"):
    with before.each:
        self.clock = Clock()
        self.leading = "knowledge-graph"
        self.windows = Windows(self.clock, leading_kind=lambda: self.leading)
        self.windows.join("viewer-1", "content-viewer", "Content Viewer")

    with describe("a window of the leading kind joining after another took the parent by joining first"):
        with before.each:
            self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")

        with it("should take the parent"):
            expect(syncs(self.windows)).to(equal([("viewer-1", CHILD), ("graph-1", PARENT)]))

        with it("should be the parent the others follow"):
            self.windows.publish("graph-1", "selection", "{}")
            expect(topics(self.windows.since_each({"viewer-1": 0})["viewer-1"])).to(equal([("graph-1", "selection")]))

    with describe("a second window of the leading kind joining, as from another tab"):
        with it("should leave the parent with the first"):
            self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")
            self.windows.join("graph-2", "knowledge-graph", "Knowledge Graph")
            expect(syncs(self.windows)).to(equal([("viewer-1", CHILD), ("graph-1", PARENT), ("graph-2", CHILD)]))

    with describe("a window of the leading kind joining while a person chose another window the parent"):
        with it("should join as a child"):
            self.windows.join("explorer-1", "file-explorer", "File Explorer")
            self.windows.choose_sync("explorer-1", PARENT)
            self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")
            expect(dict(syncs(self.windows))["explorer-1"]).to(equal(PARENT))

    with describe("the parent leaving"):
        with it("should hand the parent to a window of the leading kind before the child open longest"):
            self.windows.join("explorer-1", "file-explorer", "File Explorer")
            self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")
            self.windows.join("graph-2", "knowledge-graph", "Knowledge Graph")
            self.windows.leave("graph-1")
            expect(dict(syncs(self.windows))["graph-2"]).to(equal(PARENT))

    with describe("the layout making another pane the parent"):
        with before.each:
            self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")
            self.leading = "content-viewer"
            self.windows.lead()

        with it("should make a window of that kind the parent"):
            expect(syncs(self.windows)).to(equal([("viewer-1", PARENT), ("graph-1", CHILD)]))

        with it("should tell the windows they changed"):
            expect(told(self.windows.since_each({"graph-1": self.windows.version - 1})["graph-1"])).to(equal([("", WINDOWS_CHANGED)]))

    with describe("the layout making a pane the parent that no window shows"):
        with it("should leave the parent as it is"):
            self.leading = "node-editor"
            self.windows.lead()
            expect(syncs(self.windows)).to(equal([("viewer-1", PARENT)]))
