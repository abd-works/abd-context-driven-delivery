"""Windows: the open windows of one project, each synchronized as the parent that drives the others, a child that
follows the parent, or off, neither driving nor following."""
from expects import be_empty, equal, expect, raise_error
from mamba import before, describe, it

from harness.windows.windows import (
    CHILD,
    OFF,
    PARENT,
    WINDOW_CLOSED_AFTER_SECONDS,
    UnknownSyncError,
    UnknownTopicError,
    WindowNotOpenError,
    Windows,
)


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def topics(messages) -> list[tuple[str, str]]:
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
            expect(topics(self.windows.since("viewer-1", 0))).to(equal([("explorer-1", "selection")]))

        with it("should not be followed by the parent that made it"):
            expect(self.windows.since("explorer-1", 0)).to(be_empty)

        with it("should carry the payload the window wrote"):
            expect(self.windows.since("graph-1", 0)[0].payload).to(equal('{"files": [{"path": "src/order.py"}]}'))

        with it("should carry the kind of the window that made it"):
            expect(self.windows.since("graph-1", 0)[0].kind).to(equal("file-explorer"))

        with it("should not be read again once a window asked past its version"):
            expect(self.windows.since("viewer-1", self.windows.version)).to(be_empty)

    with describe("a window made the parent"):
        with before.each:
            self.windows.choose_sync("graph-1", PARENT)
            self.windows.publish("explorer-1", "selection", "{}")
            self.windows.publish("graph-1", "selection", "{}")

        with it("should make the former parent a child"):
            expect(syncs(self.windows)).to(equal([("explorer-1", CHILD), ("viewer-1", CHILD), ("graph-1", PARENT)]))

        with it("should have the children follow only its selection"):
            expect(topics(self.windows.since("viewer-1", 0))).to(equal([("graph-1", "selection")]))

        with it("should follow no child's selection"):
            expect(self.windows.since("graph-1", 0)).to(be_empty)

        with it("should still have every window follow another's filter"):
            self.windows.publish("explorer-1", "filter", "{}")
            expect(topics(self.windows.since("graph-1", 0))).to(equal([("explorer-1", "filter")]))

    with describe("a window turned off"):
        with before.each:
            self.windows.choose_sync("viewer-1", OFF)

        with it("should follow no selection of the parent"):
            self.windows.publish("explorer-1", "selection", "{}")
            expect(self.windows.since("viewer-1", 0)).to(be_empty)

        with it("should follow no filter"):
            self.windows.publish("graph-1", "filter", "{}")
            expect(self.windows.since("viewer-1", 0)).to(be_empty)

        with it("should have no window follow its filter"):
            self.windows.publish("viewer-1", "filter", "{}")
            expect(self.windows.since("graph-1", 0)).to(be_empty)

        with it("should follow the parent again once it is a child"):
            self.windows.publish("explorer-1", "selection", "{}")
            self.windows.choose_sync("viewer-1", CHILD)
            expect(topics(self.windows.since("viewer-1", 0))).to(equal([("explorer-1", "selection")]))

    with describe("the parent turned off"):
        with before.each:
            self.windows.choose_sync("explorer-1", OFF)
            self.windows.publish("explorer-1", "selection", "{}")

        with it("should drive no child"):
            expect(self.windows.since("viewer-1", 0)).to(be_empty)

        with it("should leave no window the parent"):
            expect([sync for _, sync in syncs(self.windows)]).to(equal([OFF, CHILD, CHILD]))

    with describe("a sync chosen for a window"):
        with it("should refuse a window that is not open"):
            expect(lambda: self.windows.choose_sync("story-1", PARENT)).to(raise_error(WindowNotOpenError))

        with it("should refuse a sync other than parent, child or off"):
            expect(lambda: self.windows.choose_sync("graph-1", "on")).to(raise_error(UnknownSyncError))

    with describe("a parent that stopped asking"):
        with before.each:
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS + 1
            self.windows.since("viewer-1", 0)
            self.windows.since("graph-1", 0)

        with it("should drop from the windows open"):
            expect([window.window for window in self.windows.windows]).to(equal(["viewer-1", "graph-1"]))

        with it("should leave its children with no parent"):
            expect([sync for _, sync in syncs(self.windows)]).to(equal([CHILD, CHILD]))

        with it("should have the next window that joins drive the others"):
            self.windows.join("story-1", "practice-explorer", "Story Explorer")
            expect(syncs(self.windows)[2]).to(equal(("story-1", PARENT)))

    with describe("a window that left"):
        with it("should drop from the windows open"):
            self.windows.leave("graph-1")
            expect([window.window for window in self.windows.windows]).to(equal(["explorer-1", "viewer-1"]))

    with describe("a topic no window follows"):
        with it("should be refused"):
            expect(lambda: self.windows.publish("explorer-1", "zoom", "{}")).to(raise_error(UnknownTopicError))
