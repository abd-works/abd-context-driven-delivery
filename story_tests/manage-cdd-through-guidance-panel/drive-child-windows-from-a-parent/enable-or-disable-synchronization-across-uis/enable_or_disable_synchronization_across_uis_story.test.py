from __future__ import annotations

import json
import re

from expects import be_above, be_none, contain, equal, expect, raise_error

from harness.windows.windows import CHILD, OFF, OPENED, PARENT, SELECTION, UnknownWindowKindError, Windows
from story_test import and_, but_, given, pending, scenario, story, then, when

# The windows hub of the repo abd-cdd, harness/windows Windows, as the cdd server keeps it: each step makes the call a
# window's page makes (join, choose_sync for a press on its Parent, Child and Off toggle, publish for a selection,
# since_each for what it follows) and reads what the hub answers. How a page draws the toggle and what it shows of a
# selection are the page's, proven by the page-tier story test beside this file and by window-sync-bar.test.tsx beside the base's toggle (harness/installation/templates/typescript/harness/windows/).
GRAPH = "knowledge-graph-1"
STORY_EXPLORER = "practice-explorer-1"
FILE_EXPLORER = "file-explorer-1"
CONTENT_VIEWER = "content-viewer-1"
NODE_EDITOR = "node-editor-1"
KINDS = {FILE_EXPLORER: ("file-explorer", "File Explorer"), CONTENT_VIEWER: ("content-viewer", "Content Viewer"), GRAPH: ("knowledge-graph", "Knowledge Graph")}
TOGGLE_STAGES = json.dumps({"path": ["stories", "Filter All UIs By Stage And Fidelity", "Toggle Stages"]})
TOGGLE_FORMATS = json.dumps({"path": ["stories", "Filter All UIs By Format", "Toggle Formats"]})
# Each example of Choose how a window is synchronized: the File Explorer's choice, the Knowledge Graph app's sync after
# it, and the selections of the Knowledge Graph app the File Explorer follows.
CHOICES = {
    "the file explorer drives": (PARENT, CHILD, []),
    "the file explorer follows": (CHILD, PARENT, [TOGGLE_STAGES]),
    "the file explorer works alone": (OFF, PARENT, []),
}
PARENT_LEAVES = ("closes", "goes quiet", "set to Child", "set to Off")
PAGE_REJOIN = (
    "The page's: a window that joined again asks on from the version that join answered (WindowSync.rejoin), proven by "
    "enable-or-disable-synchronization-across-uis.story.ui.test.tsx beside this file."
)
PAGE_TOGGLE_DISABLED = (
    "The page's: WindowSyncBar draws the toggle disabled while the hub is not reached, proven by "
    "enable-or-disable-synchronization-across-uis.story.ui.test.tsx beside this file."
)

PAGE_OPENED = (
    "The page's: the Story UI hands its cards opened and lanes folded to its window once the person pauses, and the "
    "Knowledge Graph opens and closes them (PageOpenNodes, MapOpenedKept, StoryUiPane), proven by map-opened.spec.ts, "
    "page-open-nodes.spec.ts and story-ui-pane.test.tsx."
)
STORY_UI = "story-ui-1"
# The nodes the Person opened and closed in the Story UI, as its window says them.
OPENED_IN_STORY_UI = json.dumps({"opened": ["stories:Story:toggle-formats"], "closed": ["stories:Epic:keep-chosen-formats-across-actions"]})


def openings(windows: Windows, window: str) -> list[str]:
    """The nodes other windows opened and closed that window follows, as it asks the hub from the start."""
    return [message.payload for message in windows.since_each({window: 0})[window] if message.topic == OPENED]


class Clock:
    """The hub's clock, moved on by hand, so a window goes quiet without waiting."""

    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def sync_of(windows: Windows, window: str) -> str:
    return next(each.sync for each in windows.windows if each.window == window)


def selections(windows: Windows, window: str) -> list[str]:
    """The selections of other windows window follows, as it asks the hub from the start."""
    return [message.payload for message in windows.since_each({window: 0})[window] if message.topic == SELECTION]

# Epic: Drive Child Windows From A Parent
# Orders: 0.9.8.1

# Story: Enable Or Disable Synchronization Across UIs
# Actor: Person
with story("Enable Or Disable Synchronization Across UIs"):
    with scenario("Stop a pane following the parent"):
        with given("the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.windows = Windows(clock=Clock())
        with and_("that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on"):
            # The windows hub keeps no session: the panes follow each other whatever session is open.
            self.session = "graph-fixes"
        with and_("the Knowledge Graph app [pane](../../../harness/panes/.context/panes-model.md#pane) is on, showing the story Toggle Stages"):
            self.windows.join(GRAPH, "knowledge-graph", "Knowledge Graph")
        with and_("the Story Explorer is on, showing the story Toggle Stages"):
            self.windows.join(STORY_EXPLORER, "practice-explorer", "Story Explorer")
        with and_("the Knowledge Graph app is the parent"):
            self.windows.choose_sync(GRAPH, PARENT)
        with and_("the Story Explorer is synchronized with it, as the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [graph leads the explorer](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-leads-the-explorer) holds"):
            self.windows.choose_sync(STORY_EXPLORER, CHILD)
        with when("the Person turns the Story Explorer pane's sync toggle to Off"):
            self.windows.choose_sync(STORY_EXPLORER, OFF)
        with then("the Story Explorer's toggle shows Off, keeping what it shows, no longer following the Knowledge Graph app"):
            expect(sync_of(self.windows, STORY_EXPLORER)).to(equal(OFF))
        with when("the Person selects the story Toggle Formats in the Knowledge Graph app, the parent [pane](../../../harness/panes/.context/panes-model.md#pane)"):
            self.windows.publish(GRAPH, SELECTION, TOGGLE_FORMATS)
        with then("the [session](../../../space/session/.context/session-model.md#session)'s selection holds Toggle Formats, and the Knowledge Graph app shows it"):
            # What the Knowledge Graph app draws is the page's; the hub numbered the selection for the windows that follow it.
            expect(self.windows.version).to(be_above(0))
        with but_("the Story Explorer still shows Toggle Stages, since it no longer follows the parent"):
            expect(selections(self.windows, STORY_EXPLORER)).to(equal([]))
    with scenario("Start a pane following the parent"):
        with given("the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.windows = Windows(clock=Clock())
        with and_("that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on"):
            self.session = "graph-fixes"
        with and_("the Knowledge Graph app [pane](../../../harness/panes/.context/panes-model.md#pane) is on, showing the story Toggle Formats"):
            self.windows.join(GRAPH, "knowledge-graph", "Knowledge Graph")
            self.windows.publish(GRAPH, SELECTION, TOGGLE_FORMATS)
        with and_("the Story Explorer is on, showing the story Toggle Stages"):
            self.windows.join(STORY_EXPLORER, "practice-explorer", "Story Explorer")
        with and_("the Knowledge Graph app is the parent"):
            self.windows.choose_sync(GRAPH, PARENT)
        with and_("the Story Explorer is not synchronized, as the [pane layout](../../../harness/panes/.context/panes-model.md#panelayout) [explorer not following](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/explorer-not-following) holds"):
            self.windows.choose_sync(STORY_EXPLORER, OFF)
        with when("the Person turns the Story Explorer pane's sync toggle to Child"):
            self.windows.choose_sync(STORY_EXPLORER, CHILD)
        with then("the Story Explorer's toggle shows Child, following the Knowledge Graph app"):
            expect(sync_of(self.windows, STORY_EXPLORER)).to(equal(CHILD))
        with and_("the Story Explorer shows Toggle Formats, the story the parent has selected"):
            expect(selections(self.windows, STORY_EXPLORER)).to(equal([TOGGLE_FORMATS]))
    with scenario("Choose how a window is synchronized with its one toggle"):
        # examples: the file explorer drives, the file explorer follows, the file explorer works alone
        # outline-examples: {"the file explorer drives": {"example": "the file explorer drives", "choice": "Parent", "graph": "Child", "followed": "is not followed by the File Explorer, which now drives it"}, "the file explorer follows": {"example": "the file explorer follows", "choice": "Child", "graph": "Parent", "followed": "is selected in the File Explorer too"}, "the file explorer works alone": {"example": "the file explorer works alone", "choice": "Off", "graph": "Parent", "followed": "is not followed by the File Explorer, which keeps what it shows"}}
        with given("the Knowledge Graph app and the File Explorer are open as windows of the repo abd-cdd, the Knowledge Graph app the parent and the File Explorer its child"):
            self.hubs = {example: Windows(clock=Clock()) for example in CHOICES}
            for hub in self.hubs.values():
                hub.join(GRAPH, "knowledge-graph", "Knowledge Graph")
                hub.join(FILE_EXPLORER, "file-explorer", "File Explorer")
        with when("the Person presses ${choice} on the File Explorer's sync toggle, which offers Parent, Child and Off alone"):
            for example, (choice, _graph, _followed) in CHOICES.items():
                self.hubs[example].choose_sync(FILE_EXPLORER, choice)
        with then("the File Explorer's toggle shows ${choice} and the Knowledge Graph app's shows ${graph}"):
            expect({example: (sync_of(hub, FILE_EXPLORER), sync_of(hub, GRAPH)) for example, hub in self.hubs.items()}).to(equal({example: (choice, graph) for example, (choice, graph, _followed) in CHOICES.items()}))
        with then("a node the Person selects in the Knowledge Graph app ${followed}"):
            for hub in self.hubs.values():
                hub.publish(GRAPH, SELECTION, TOGGLE_STAGES)
            expect({example: selections(hub, FILE_EXPLORER) for example, hub in self.hubs.items()}).to(equal({example: followed for example, (_choice, _graph, followed) in CHOICES.items()}))
    with scenario("The child open longest takes over when the parent leaves"):
        with given("the File Explorer, the Content Viewer and the Knowledge Graph app are open as windows of the repo abd-cdd, joined in that order, the File Explorer the parent and the other two its children"):
            self.clocks = {way: Clock() for way in PARENT_LEAVES}
            self.hubs = {way: Windows(clock=clock) for way, clock in self.clocks.items()}
            for hub in self.hubs.values():
                hub.join(FILE_EXPLORER, "file-explorer", "File Explorer")
                hub.join(CONTENT_VIEWER, "content-viewer", "Content Viewer")
                hub.join(GRAPH, "knowledge-graph", "Knowledge Graph")
        with when("the File Explorer closes, goes quiet for two minutes, or the Person sets it to Child or Off"):
            self.hubs["closes"].leave(FILE_EXPLORER)
            quiet, clock = self.hubs["goes quiet"], self.clocks["goes quiet"]
            for _ in range(2):
                clock.now += 61
                quiet.since_each({CONTENT_VIEWER: 0})[CONTENT_VIEWER]
                quiet.since_each({GRAPH: 0})[GRAPH]
            self.hubs["set to Child"].choose_sync(FILE_EXPLORER, CHILD)
            self.hubs["set to Off"].choose_sync(FILE_EXPLORER, OFF)
        with then("the Content Viewer, the child open longest, is the parent, and the Knowledge Graph app follows it"):
            expect({way: (sync_of(hub, CONTENT_VIEWER), sync_of(hub, GRAPH)) for way, hub in self.hubs.items()}).to(equal({way: (PARENT, CHILD) for way in PARENT_LEAVES}))
    with scenario("A parent reloaded is the parent again"):
        with given("the File Explorer is the parent of the Content Viewer and the Knowledge Graph app"):
            self.hubs = {way: Windows(clock=Clock()) for way in ("alone", "another made the parent meanwhile")}
            for hub in self.hubs.values():
                hub.join(FILE_EXPLORER, "file-explorer", "File Explorer")
                hub.join(CONTENT_VIEWER, "content-viewer", "Content Viewer")
                hub.join(GRAPH, "knowledge-graph", "Knowledge Graph")
        with when("the Person reloads the File Explorer, which leaves the windows and joins them again"):
            for way, hub in self.hubs.items():
                hub.leave(FILE_EXPLORER)
                if way == "another made the parent meanwhile":
                    hub.choose_sync(GRAPH, PARENT)
                hub.join(FILE_EXPLORER, "file-explorer", "File Explorer")
        with then("the File Explorer is the parent again and the Content Viewer, which held the parent while it was gone, is a child, unless the Person made another window the parent meanwhile"):
            expect({way: (sync_of(hub, FILE_EXPLORER), sync_of(hub, CONTENT_VIEWER), sync_of(hub, GRAPH)) for way, hub in self.hubs.items()}).to(equal({"alone": (PARENT, CHILD, CHILD), "another made the parent meanwhile": (CHILD, CHILD, PARENT)}))
    with scenario("A selection made before a window drove is never followed"):
        with given("the Person selected the story Toggle Stages in the Knowledge Graph app while it was a child or off"):
            self.windows = Windows(clock=Clock())
            self.windows.join(FILE_EXPLORER, "file-explorer", "File Explorer")
            self.windows.join(GRAPH, "knowledge-graph", "Knowledge Graph")
            self.windows.publish(GRAPH, SELECTION, TOGGLE_STAGES)
        with when("the Person makes the Knowledge Graph app the parent"):
            self.windows.choose_sync(GRAPH, PARENT)
        with then("its children keep what they show, following only what it selects from then on"):
            expect(selections(self.windows, FILE_EXPLORER)).to(equal([]))
            self.windows.publish(GRAPH, SELECTION, TOGGLE_FORMATS)
            expect(selections(self.windows, FILE_EXPLORER)).to(equal([TOGGLE_FORMATS]))
    with scenario("A window opens with an id the hub gives it, of a kind the hub knows"):
        with given("the Person opens the Knowledge Graph app as a window of the repo abd-cdd, in a tab that has not opened it before"):
            self.windows = Windows(clock=Clock())
            self.windows.join(FILE_EXPLORER, "file-explorer", "File Explorer")
        with when("the Knowledge Graph app joins the windows"):
            self.given_id = self.windows.new_window_id("knowledge-graph")
            self.windows.join(self.given_id, "knowledge-graph", "Knowledge Graph")
            self.windows.join(self.given_id, "knowledge-graph", "Knowledge Graph")
        with then("the hub gives it an id no open window has, named by its kind, such as knowledge-graph-3f9a1c, which the tab keeps while it is open, so a reload joins as the same window"):
            expect(re.fullmatch(r"knowledge-graph-[0-9a-f]{6}", self.given_id)).not_to(be_none)
            expect([each.window for each in self.windows.windows]).to(equal([FILE_EXPLORER, self.given_id]))
        with and_("its sync toggle offers next the sync the hub names for it, Child after Parent, Off after Child and Parent after Off"):
            self.windows.choose_sync(self.given_id, PARENT)
            offered = [next(each for each in self.windows.windows if each.window == self.given_id).next_sync]
            for sync in (CHILD, OFF):
                self.windows.choose_sync(self.given_id, sync)
                offered.append(next(each for each in self.windows.windows if each.window == self.given_id).next_sync)
            expect(offered).to(equal([CHILD, OFF, PARENT]))
        with but_("a window of a kind no UI is, such as board-view, is refused, naming the kinds of window there are"):
            expect(lambda: self.windows.join("board-view-1", "board-view", "Board")).to(raise_error(UnknownWindowKindError, contain("knowledge-graph")))
    with scenario("A window joins again only when the windows change"):
        with given("the File Explorer, the Content Viewer and the Knowledge Graph app joined the windows of the repo abd-cdd, and the hub answered them at version 9"):
            self.windows = Windows(clock=Clock())
            for window, kind, title in ((FILE_EXPLORER, "file-explorer", "File Explorer"), (CONTENT_VIEWER, "content-viewer", "Content Viewer"), (GRAPH, "knowledge-graph", "Knowledge Graph")):
                self.windows.join(window, kind, title)
            # Each window joined again once it was told the others joined after it, as the page does.
            for window in (FILE_EXPLORER, CONTENT_VIEWER, GRAPH):
                self.windows.join(window, *KINDS[window])
            self.answered_at = self.windows.version
        with when("each window asks every second what to follow, while no window joins, leaves or changes its sync"):
            self.asked = [self.windows.since_each({window: self.answered_at})[window] for window in (FILE_EXPLORER, CONTENT_VIEWER, GRAPH) for _ in range(3)]
        with then("each asks from version 9, or the version of what it followed last, and joins no more, so no pane is drawn again"):
            expect([told for each in self.asked for told in each]).to(equal([]))
        with but_("once a window joins, leaves or is synchronized anew, or the cdd server started again and holds none of them, the hub tells each window that asks, and it joins again once to read the windows"):
            self.windows.join(NODE_EDITOR, "node-editor", "Node Editor")
            told = [[message.tells_windows_changed for message in self.windows.since_each({window: self.answered_at})[window]] for window in (FILE_EXPLORER, CONTENT_VIEWER, GRAPH)]
            started_again = Windows(clock=Clock())
            expect((told, [message.tells_windows_changed for message in started_again.since_each({GRAPH: self.answered_at})[GRAPH]])).to(equal(([[True], [True], [True]], [True])))
        with and_("a window that joined again asks on from the version that join answered, so it follows nothing said before it joined again, though a cdd server started again numbered past the version it followed"):
            pending(PAGE_REJOIN)
    with scenario("Show the sync toggle disabled while the other windows cannot be reached"):
        with given("the Knowledge Graph app is open as a window of the repo abd-cdd, and its sync toggle shows Parent"):
            pending(PAGE_TOGGLE_DISABLED)
        with when("the cdd server stops answering the Knowledge Graph app"):
            pending(PAGE_TOGGLE_DISABLED)
        with then("its sync toggle still shows Parent, how it was synchronized last, and takes no press, saying the other windows cannot be reached"):
            pending(PAGE_TOGGLE_DISABLED)
        with and_("once the cdd server answers again, the toggle takes a press again"):
            pending(PAGE_TOGGLE_DISABLED)
    with scenario("A node opened or closed in a synced pane opens or closes in the others"):
        with given("the guidance panel is open on the repo abd-cdd, with the Story UI and the Knowledge Graph app on"):
            self.windows = Windows(clock=Clock())
            self.windows.join(GRAPH, "knowledge-graph", "Knowledge Graph")
            self.windows.join(STORY_UI, "story-ui", "Story UI")
        with and_("the Knowledge Graph app is the parent, and the Story UI is synchronized with it"):
            self.windows.choose_sync(GRAPH, PARENT)
            self.windows.choose_sync(STORY_UI, CHILD)
        with and_("both show the epic Filter All UIs By Format open, with the story Toggle Formats closed"):
            pending(PAGE_OPENED)
        with when("the Person opens the card of the story Toggle Formats and folds the lane of the epic Keep Chosen Formats Across Actions in the Story UI, then pauses"):
            self.windows.publish(STORY_UI, OPENED, OPENED_IN_STORY_UI)
        with then("the Knowledge Graph app shows the story Toggle Formats open and the epic Keep Chosen Formats Across Actions closed"):
            # A child's nodes opened and closed are followed by the parent too: opening is followed both ways.
            expect(openings(self.windows, GRAPH)).to(equal([OPENED_IN_STORY_UI]))
        with and_("the Story UI tells the session and the hub once each, after the pause, and the tree is not read again"):
            pending(PAGE_OPENED)
    with scenario("A pane turned off keeps the nodes it opens and closes to itself"):
        with given("the guidance panel is open on the repo abd-cdd, with the Story UI and the Knowledge Graph app on"):
            self.windows = Windows(clock=Clock())
            self.windows.join(GRAPH, "knowledge-graph", "Knowledge Graph")
            self.windows.join(STORY_UI, "story-ui", "Story UI")
        with and_("the Knowledge Graph app is the parent, and the Story UI's toggle shows Off"):
            self.windows.choose_sync(GRAPH, PARENT)
            self.windows.choose_sync(STORY_UI, OFF)
        with when("the Person presses Collapse All in the Story UI"):
            self.windows.publish(STORY_UI, OPENED, OPENED_IN_STORY_UI)
        with then("the Knowledge Graph app shows its nodes open and closed as before"):
            expect(openings(self.windows, GRAPH)).to(equal([]))
