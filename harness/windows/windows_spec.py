"""Windows: the open windows of one project, which follow each other's selections and filters while synchronization
is on, the selection only from the parent a person chose to drive the others."""
from expects import be_empty, equal, expect, raise_error
from mamba import before, describe, it

from harness.windows.windows import WINDOW_CLOSED_AFTER_SECONDS, UnknownTopicError, WindowNotOpenError, Windows


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def topics(messages) -> list[tuple[str, str]]:
    return [(message.window, message.topic) for message in messages]


with describe(Windows):
    with before.each:
        self.clock = Clock()
        self.windows = Windows(self.clock)
        self.windows.join("explorer-1", "file-explorer", "File Explorer")
        self.windows.join("viewer-1", "content-viewer", "Content Viewer")
        self.windows.join("graph-1", "knowledge-graph", "Knowledge Graph")

    with describe("a selection made in one window"):
        with before.each:
            self.windows.publish("explorer-1", "selection", '{"files": [{"path": "src/order.py"}]}')

        with it("should be followed by every other window"):
            expect(topics(self.windows.since("viewer-1", 0))).to(equal([("explorer-1", "selection")]))

        with it("should not be followed by the window that made it"):
            expect(self.windows.since("explorer-1", 0)).to(be_empty)

        with it("should carry the payload the window wrote"):
            expect(self.windows.since("graph-1", 0)[0].payload).to(equal('{"files": [{"path": "src/order.py"}]}'))

        with it("should carry the kind of the window that made it"):
            expect(self.windows.since("graph-1", 0)[0].kind).to(equal("file-explorer"))

        with it("should not be read again once a window asked past its version"):
            expect(self.windows.since("viewer-1", self.windows.version)).to(be_empty)

    with describe("with a parent chosen to drive the others"):
        with before.each:
            self.windows.choose_parent("graph-1")
            self.windows.publish("explorer-1", "selection", "{}")
            self.windows.publish("graph-1", "selection", "{}")

        with it("should have the others follow only the parent's selection"):
            expect(topics(self.windows.since("viewer-1", 0))).to(equal([("graph-1", "selection")]))

        with it("should have the parent follow no other window's selection"):
            expect(self.windows.since("graph-1", 0)).to(be_empty)

        with it("should name the parent"):
            expect(self.windows.parent).to(equal("graph-1"))

        with it("should still have every window follow any window's filter"):
            self.windows.publish("explorer-1", "filter", "{}")
            expect(topics(self.windows.since("graph-1", 0))).to(equal([("explorer-1", "filter")]))

        with it("should refuse a parent that is not an open window"):
            expect(lambda: self.windows.choose_parent("story-1")).to(raise_error(WindowNotOpenError))

        with it("should have every window drive again once the parent is cleared"):
            self.windows.choose_parent("")
            expect(topics(self.windows.since("graph-1", 0))).to(equal([("explorer-1", "selection")]))

    with describe("with synchronization turned off"):
        with before.each:
            self.windows.turn(False)
            self.windows.publish("explorer-1", "selection", "{}")

        with it("should have no window follow another"):
            expect(self.windows.since("viewer-1", 0)).to(be_empty)

        with it("should say it is off"):
            expect(self.windows.is_on).to(equal(False))

        with it("should have the windows follow what was said once it is on again"):
            self.windows.turn(True)
            expect(topics(self.windows.since("viewer-1", 0))).to(equal([("explorer-1", "selection")]))

    with describe("a window that stopped asking"):
        with before.each:
            self.windows.choose_parent("graph-1")
            self.clock.now = WINDOW_CLOSED_AFTER_SECONDS + 1
            self.windows.since("viewer-1", 0)
            self.windows.since("explorer-1", 0)

        with it("should drop from the windows open"):
            expect([window.window for window in self.windows.windows]).to(equal(["explorer-1", "viewer-1"]))

        with it("should drive nothing once it closed"):
            expect(self.windows.parent).to(equal(""))

    with describe("a window that left"):
        with it("should drop from the windows open"):
            self.windows.leave("graph-1")
            expect([window.window for window in self.windows.windows]).to(equal(["explorer-1", "viewer-1"]))

    with describe("a topic no window follows"):
        with it("should be refused"):
            expect(lambda: self.windows.publish("explorer-1", "zoom", "{}")).to(raise_error(UnknownTopicError))
