from __future__ import annotations

import json

from expects import equal, expect

from harness.windows.windows import CHILD, PARENT, SELECTION, Windows
from story_test import and_, but_, given, pending, scenario, story, then, when

# The windows hub of the repo abd-cdd, harness/windows Windows, as the cdd server keeps it: each step makes the call a
# pane's page makes (join, choose_sync for a press on its Parent, Child and Off toggle, publish for a selection, since_each
# for what it follows) and reads what the hub answers. What a pane draws is the page's.
GRAPH = "knowledge-graph-1"
FILE_EXPLORER = "file-explorer-1"
CONTENT_VIEWER = "content-viewer-1"
TOGGLE_STAGES = json.dumps({"path": ["stories", "Filter All UIs By Stage And Fidelity", "Toggle Stages"]})
PAGE_MARKS_PARENT = (
    "The page's: a press on WindowSyncBar's toggle makes its pane the parent of the layout or a parent no longer "
    "(pane.make_parent) once the hub answered the press, proven by "
    "harness/installation/templates/typescript/harness/windows/window-sync-bar.test.tsx ('should make its pane a parent no longer in the layout'); "
    "the hub follows the layout (Windows.lead), proven by harness/panes/panes_spec.py."
)
PAGE_SHOWS = (
    "The page's: what each child draws of the parent's selection; the board, the Story UI and the mockup are no windows of "
    "the hub (WINDOW_KINDS). The hub's part, a child following the parent's selection, is proven by Choose how a window is "
    "synchronized with its one toggle ('the file explorer follows') in Enable Or Disable Synchronization Across UIs."
)
INTENDED_CHILD_MOVES = (
    "Intended: the hub follows the parent's selections alone (Windows.since_each), so a selection made in a child moves no "
    "other window today."
)


class Clock:
    """The hub's clock, which stands still: no window goes quiet."""

    def __call__(self) -> float:
        return 0.0


def selections(windows: Windows, window: str) -> list[str]:
    """The selections of other windows window follows, as it asks the hub from the start."""
    return [message.payload for message in windows.since_each({window: 0})[window] if message.topic == SELECTION]

# Epic: Drive Child Windows From A Parent
# Orders: 0.9.8.2

# Story: Select Parent UI To Drive Synchronization
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("Select Parent UI To Drive Synchronization"):
    with scenario("Make a pane the parent"):
        with given("the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            self.windows = Windows(clock=Clock())
        with and_("that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on"):
            # The windows hub keeps no session: the panes follow each other whatever session is open.
            self.session = "graph-fixes"
        with and_("the File Explorer pane is on"):
            self.windows.join(FILE_EXPLORER, "file-explorer", "File Explorer")
        with and_("the Content Viewer is on"):
            self.windows.join(CONTENT_VIEWER, "content-viewer", "Content Viewer")
        with and_("the Knowledge Graph app is on"):
            self.windows.join(GRAPH, "knowledge-graph", "Knowledge Graph")
        with and_("the File Explorer is the parent"):
            self.windows.choose_sync(FILE_EXPLORER, PARENT)
        with and_("the Content Viewer is synchronized with it"):
            self.windows.choose_sync(CONTENT_VIEWER, CHILD)
        with and_("the Knowledge Graph app is synchronized with it"):
            self.windows.choose_sync(GRAPH, CHILD)
        with when("the Person chooses Parent on the Parent, Child and Off toggle in the Knowledge Graph app pane's header"):
            self.windows.choose_sync(GRAPH, PARENT)
        with then("the Knowledge Graph app pane's toggle shows Parent, and every other pane's toggle shows Child"):
            expect({each.window: each.sync for each in self.windows.windows}).to(equal({FILE_EXPLORER: CHILD, CONTENT_VIEWER: CHILD, GRAPH: PARENT}))
        with and_("the File Explorer and the Content Viewer follow the Knowledge Graph app"):
            self.windows.publish(GRAPH, SELECTION, TOGGLE_STAGES)
            expect([selections(self.windows, window) for window in (FILE_EXPLORER, CONTENT_VIEWER)]).to(equal([[TOGGLE_STAGES], [TOGGLE_STAGES]]))
        with but_("the File Explorer's pane is no longer marked the parent"):
            pending(PAGE_MARKS_PARENT)
    with scenario("A following pane shows what the parent selected"):
        # examples: example-1, example-2, example-3, example-4, example-5, example-6, example-7, example-8, example-9, example-10
        # outline-examples: {"example-1": {"parent": "the Knowledge Graph app", "child": "the Content Viewer", "selected": "the class GuidancePanel", "shown": "`space/guidance_panel/.context/guidance-panel-model.md` at the heading GuidancePanel"}, "example-2": {"parent": "the File Explorer", "child": "the Content Viewer", "selected": "the file `.context/story-map.md`", "shown": "`.context/story-map.md` from its title, Story Map — Context-Driven Delivery Framework"}, "example-3": {"parent": "the Knowledge Graph app", "child": "the Node Editor", "selected": "the scenario Turn a pane on from the panel", "shown": "the scenario Turn a pane on from the panel, to edit as the Stories practice edits it"}, "example-4": {"parent": "the File Explorer", "child": "the Node Editor", "selected": "the story Toggle Formats", "shown": "the story Toggle Formats, to edit as the Stories practice edits it"}, "example-5": {"parent": "the Knowledge Graph app", "child": "the Content Viewer", "selected": "the step \"the session's selection holds the story Toggle Formats\"", "shown": "`space/session/.context/session-model.md` at the heading Session, the class the step names"}, "example-6": {"parent": "the Knowledge Graph app", "child": "the Story UI", "selected": "the story Toggle Formats", "shown": "the epic Filter All UIs By Format at Toggle Formats, beside Keep Chosen Formats Across Actions"}, "example-7": {"parent": "the Knowledge Graph app", "child": "the File Explorer", "selected": "the story Toggle Formats", "shown": "`.context/story-map.md` marked at line 1785, the file that holds Toggle Formats"}, "example-8": {"parent": "the File Explorer", "child": "the Knowledge Graph app", "selected": "the story Toggle Stages", "shown": "Toggle Stages, marked, under the epic Filter All UIs By Stage And Fidelity"}, "example-9": {"parent": "the File Explorer", "child": "the Knowledge Graph app", "selected": "the file `.context/story-map.md`", "shown": "the epics `.context/story-map.md` holds, marked, under the Story Map opened to them"}, "example-10": {"parent": "the Story UI", "child": "the Content Viewer", "selected": "the story Toggle Formats, by a press on its card", "shown": "`.context/story-map.md` at the story Toggle Formats"}}
        with given("the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            pending(PAGE_SHOWS)
        with and_("that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on"):
            pending(PAGE_SHOWS)
        with and_("${parent} is on, showing the story Toggle Formats"):
            pending(PAGE_SHOWS)
        with and_("${child} is on, showing the story Toggle Formats"):
            pending(PAGE_SHOWS)
        with and_("${parent} is the parent"):
            pending(PAGE_SHOWS)
        with and_("${child} is synchronized with it"):
            pending(PAGE_SHOWS)
        with when("the Person selects ${selected} in ${parent}, the parent [pane](../../../harness/panes/.context/panes-model.md#pane)"):
            pending(PAGE_SHOWS)
        with then("the [session](../../../space/session/.context/session-model.md#session)'s selection holds ${selected}"):
            pending(PAGE_SHOWS)
        with and_("${child}, following ${parent}, shows ${shown}"):
            pending(PAGE_SHOWS)
    with scenario("A synced pane moves the parent and every other synced pane"):
        with given("the [guidance panel](../../../space/guidance_panel/.context/guidance-panel-model.md#guidancepanel) is open on the [repo](../../../space/repo/.context/repo-model.md#repo) abd-cdd"):
            pending(INTENDED_CHILD_MOVES)
        with and_("that repo's [session](../../../space/session/.context/session-model.md#session) [graph-fixes](#interact-with-generated-content-using-guidance-panel/drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/graph-fixes) is open, with Stories and Clean Engineering on"):
            pending(INTENDED_CHILD_MOVES)
        with and_("the Knowledge Graph app [pane](../../../harness/panes/.context/panes-model.md#pane) is on, showing the story Toggle Formats"):
            pending(INTENDED_CHILD_MOVES)
        with and_("the Story Explorer is on, showing the story Toggle Formats"):
            pending(INTENDED_CHILD_MOVES)
        with and_("the Story UI is on, showing the story Toggle Formats"):
            pending(INTENDED_CHILD_MOVES)
        with and_("the Knowledge Graph app is the parent"):
            pending(INTENDED_CHILD_MOVES)
        with and_("the Story Explorer is synchronized with it"):
            pending(INTENDED_CHILD_MOVES)
        with and_("the Story UI is synchronized with it"):
            pending(INTENDED_CHILD_MOVES)
        with when("the Person selects the story Toggle Stages in the Story Explorer, a [pane](../../../harness/panes/.context/panes-model.md#pane) synchronized with the parent"):
            pending(INTENDED_CHILD_MOVES)
        with then("the [session](../../../space/session/.context/session-model.md#session)'s selection holds Toggle Stages"):
            pending(INTENDED_CHILD_MOVES)
        with and_("the Knowledge Graph app, the parent, shows Toggle Stages"):
            pending(INTENDED_CHILD_MOVES)
        with and_("the Story UI, synchronized with the parent, shows Toggle Stages"):
            pending(INTENDED_CHILD_MOVES)
        with and_("the sync row still marks the Knowledge Graph app as the parent"):
            pending(INTENDED_CHILD_MOVES)
    with scenario("The pane made the parent stays the parent after the cdd server starts again"):
        with given("the Person made the Knowledge Graph app pane the parent, and the Content Viewer follows it"):
            # The layout the hub reads (PaneLayout.parent, registered with OPEN_WINDOWS.lead_by), as the person left it.
            self.layout_parent = "knowledge-graph"
        with when("the cdd server starts again, and the Content Viewer's window joins the windows before the Knowledge Graph app's"):
            # A server started again holds a new hub, with no window in it.
            self.windows = Windows(clock=Clock(), leading_kind=lambda: self.layout_parent)
            self.windows.join(CONTENT_VIEWER, "content-viewer", "Content Viewer")
            self.windows.join(GRAPH, "knowledge-graph", "Knowledge Graph")
        with then("the Knowledge Graph app's toggle shows Parent and the Content Viewer's Child, and the pane layout still marks the Knowledge Graph app the parent"):
            expect([(each.window, each.sync) for each in self.windows.windows]).to(equal([(CONTENT_VIEWER, CHILD), (GRAPH, PARENT)]))
            expect(self.layout_parent).to(equal("knowledge-graph"))
        with and_("a node the Person presses in the Knowledge Graph app shows in the Content Viewer"):
            # The hub's part: the Content Viewer follows the Knowledge Graph app's selection; the page shows it while
            # the Knowledge Graph app drives (ChosenInPanes.chooseIn).
            self.windows.publish(GRAPH, SELECTION, TOGGLE_STAGES)
            expect(selections(self.windows, CONTENT_VIEWER)).to(equal([TOGGLE_STAGES]))
