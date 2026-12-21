from __future__ import annotations

import tempfile
from pathlib import Path

from expects import contain, equal, expect

from tools.error_display.failure import Failure
from tools.error_display.failure_fix import FIXING, FailureFixes
from story_test import and_, but_, given, pending, scenario, story, then, when

# The failure the chat bar holds, as tools/error_display keeps it: Failure.describe gives its words, context and the
# command Fix sends to the chat, and FailureFixes (failure-fix.report and failure-fix.of) the stage the chat reports of
# its fix, in a folder of the test's own. What the status row, the icon and the failure's message draw is the chat bar's.
CHAT_BAR_DRAWS = (
    "The chat bar's (harness/chat-ui, deferred until it stands alone): what its status row, failure icon and failure "
    "message draw is tested through the mounted pane by `claude plugin test harness/chat-ui/pane` "
    "(hooks/error-display/failure-icon.test.tsx and failure.test.tsx), which runs only the tests inside the mod's folder."
)
NO_DASHBOARD = (
    "Not built in the chat bar: it holds one failure at a time and opens it as one message above the bar (FailureView), "
    "with Fix and ✕. The failure dashboard of FailureDashboardView.dc.html, every failure a row with Send, is drawn today "
    "only by the guidance panel's error icon (List Every Error From Error Icon)."
)
NO_PANE_BAR = (
    "Not built: the chat bar draws no pane bar, and the guidance panel's pane bar shows no dot of a pane's app, so no "
    "dot there can turn red."
)
CUT_AT_LINE_END = (
    "Not so today: the chat bar's failure message cuts the failure's words at the end of its one line "
    "(harness/chat-ui/pane/hooks/error-display/failure-view.tsx, wrap truncate-end)."
)


# Epic: Check CDD Server And Apps In Chat Bar
# Orders: 0.1.1.0.0.6

# Story: Show Failure Icon In Status Row
# Actor: Chat Bar
with story("Show Failure Icon In Status Row"):
    with scenario("Show a failure nobody sent to be fixed as a red icon"):
        with given("the chat bar holds the failure \"The Story UI did not open\" with the context \"Pressing the Story UI on the health panel\""):
            self.failure = Failure.describe('The Story UI did not open', 'Pressing the Story UI on the health panel')
            self.home = tempfile.TemporaryDirectory()
            self.fixes = FailureFixes(Path(self.home.name))
        with but_("nobody has sent the failure to the chat to be fixed"):
            pending(CHAT_BAR_DRAWS)
        with when("the chat bar shows its status row"):
            pending(NO_DASHBOARD)
        with then("the failure icon shows in red in the top right corner of the screen, with no words beside it"):
            pending(CHAT_BAR_DRAWS)
        with and_("the dot before the Story UI in the pane bar shows red too"):
            pending(NO_PANE_BAR)
        with but_("no ++failure dashboard++ shows until the Person opens it"):
            pending(NO_DASHBOARD)
        with when("the Person points at the ++failure icon++"):
            pending(CHAT_BAR_DRAWS)
        with then("the failure icon's tooltip says \"The Story UI did not open\""):
            pending(CHAT_BAR_DRAWS)
    with scenario("Show a failure the chat is fixing as a yellow icon"):
        with given("the chat bar holds the failure \"The Story UI did not open\" with the context \"Pressing the Story UI on the health panel\""):
            self.failure = Failure.describe('The Story UI did not open', 'Pressing the Story UI on the health panel')
            self.home = tempfile.TemporaryDirectory()
            self.fixes = FailureFixes(Path(self.home.name))
        with and_("the chat reports it is fixing the failure"):
            self.fixes.report(self.failure.failure, FIXING, "", "")
        with when("the chat bar shows its status row"):
            pending(NO_DASHBOARD)
        with then("the failure icon shows in yellow in the top right corner of the screen, with no words beside it"):
            pending(CHAT_BAR_DRAWS)
        with and_("the dot before the Story UI in the pane bar shows yellow too"):
            pending(NO_PANE_BAR)
        with when("the Person points at the ++failure icon++"):
            pending(CHAT_BAR_DRAWS)
        with then("the failure icon's tooltip says \"The Story UI did not open\""):
            pending(CHAT_BAR_DRAWS)
    with scenario("Pulse the failure icon and change its colour when a new failure happens"):
        with given("the failure icon shows in yellow in the top right corner of the screen while the chat fixes \"The Story UI did not open\""):
            pending(CHAT_BAR_DRAWS)
        with when("the Person opens the File Explorer and it fails with the failure \"The File Explorer did not load\""):
            pending(CHAT_BAR_DRAWS)
        with then("the failure icon pulses"):
            pending(CHAT_BAR_DRAWS)
        with and_("it changes from yellow to red, still with no words beside it"):
            pending(CHAT_BAR_DRAWS)
        with and_("the dot before the File Explorer in the pane bar shows red"):
            pending(NO_PANE_BAR)
        with when("the Person opens the ++failure dashboard++ from the ++failure icon++"):
            pending(NO_DASHBOARD)
        with then("the failure icon stops pulsing"):
            pending(CHAT_BAR_DRAWS)
        with and_("the ++failure dashboard++ lists \"The File Explorer did not load\" on top with the red ▲ raised icon, above \"The Story UI did not open\" with the yellow ⋯ fixing icon"):
            pending(NO_DASHBOARD)
    with scenario("The failure icon goes once the chat bar holds no failure"):
        with given("the chat bar holds one ++failure++, \"The Story UI did not open\", nobody has sent to the chat to be fixed"):
            self.failure = Failure.describe('The Story UI did not open', '')
            self.home = tempfile.TemporaryDirectory()
            self.fixes = FailureFixes(Path(self.home.name))
        with and_("the ++failure icon++ shows in red in the top right corner of the screen"):
            pending(CHAT_BAR_DRAWS)
        with when("the Person dismisses the ++failure++"):
            pending(CHAT_BAR_DRAWS)
        with then("no ++failure icon++ shows in the status row"):
            pending(NO_DASHBOARD)
