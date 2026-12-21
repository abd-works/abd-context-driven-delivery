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

from tools.error_display.failure_examples import raised


# Epic: Check CDD Server And Apps In Chat Bar
# Orders: 0.1.1.0.0.7

# Story: Open Failure From Its Icon
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | ### Domain terms
# |
# | - ++failure++ — something a person ran that did not work: what failed with the reason it gave, and the context it failed in (`tools/error_display/failure.py` *Failure*); the chat bar holds one at a time.
# | - ++failure icon++ — the failure as one icon in the chat bar's status row, coloured as its fix stands (Show Failure Icon In Status Row).
# | - ++failure message++ — the failure shown whole beside the panes: its words, its context, the stage of its fix and its root cause once found, Fix and ✕ (`harness/chat-ui/pane/hooks/error-display/failure-view.tsx` *FailureView*).
# | - ++fix stage++ — how far the chat has come fixing the failure: fixing, then fixed, reload or reinstall, each said in words (`failure-client.ts` `FIX_STAGES_SAID`).
# |
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/story-map.md`, Open Failure From Its Icon | Requested 2026-12-08, "clicking shows the message": the whole message above the bar, with its context, the stage of its fix and its root cause, Fix and ✕; pressing it again closes it |
# | | `harness/chat-ui/pane/hooks/error-display/failure-icon.test.tsx` | Observed (`claude plugin test`): Open the failure's message from its icon; Close the failure's message from its icon; A newer failure shows closed, as its icon alone, after an older one was opened; Open a new failure's message from its icon while it pulses |
# | | `harness/chat-ui/pane/hooks/error-display/failure-client.ts` `toggleFailure`, `openedFailure` | the opened failure is kept by its words, so a newer failure shows closed |
with story("Open Failure From Its Icon"):
    with scenario("Open the failure dashboard from the failure icon"):
        with given("the chat bar holds the ++failure++ \"The Story UI did not open\" with the context \"Pressing the Story UI on the health panel\""):
            self.failure = Failure.describe('The Story UI did not open', 'Pressing the Story UI on the health panel')
            self.home = tempfile.TemporaryDirectory()
            self.fixes = FailureFixes(Path(self.home.name))
        with but_("nobody has sent it to the chat to be fixed"):
            pending(CHAT_BAR_DRAWS)
        with when("the Person opens the ++failure dashboard++ from its ++failure icon++"):
            # What showing a failure asks the server: the stage of its fix (failure-fix.of, watchFix in failure-client.ts).
            self.fix = self.fixes.of(self.failure.failure)
        with then("the ++failure dashboard++ opens on the right, listing every failure the chat bar holds, one row each, the most recent on top"):
            pending(NO_DASHBOARD)
        with and_("the failure's row shows the red ▲ raised icon and the failure's full text \"The Story UI did not open\""):
            pending(NO_DASHBOARD)
        with and_("the row shows the context \"Pressing the Story UI on the health panel\" beneath it"):
            pending(NO_DASHBOARD)
        with and_("the row's status says not sent, and the row offers Send"):
            pending(NO_DASHBOARD)
    with scenario("A failure the chat is fixing shows its root cause in its row"):
        with given("the chat bar holds the ++failure++ \"The Story UI did not open\" with the context \"Pressing the Story UI on the health panel\""):
            self.failure = Failure.describe('The Story UI did not open', 'Pressing the Story UI on the health panel')
            self.home = tempfile.TemporaryDirectory()
            self.fixes = FailureFixes(Path(self.home.name))
        with and_("the chat reports the ++fix stage++ fixing, with the root cause \"the Story UI's start script names a port another app holds\""):
            self.fixes.report(self.failure.failure, FIXING, "the Story UI's start script names a port another app holds", "")
        with when("the Person opens the ++failure dashboard++ from its ++failure icon++"):
            # What showing a failure asks the server: the stage of its fix (failure-fix.of, watchFix in failure-client.ts).
            self.fix = self.fixes.of(self.failure.failure)
        with then("the failure's row in the ++failure dashboard++ shows the yellow ⋯ fixing icon and the failure's full text \"The Story UI did not open\""):
            # The colour, glyph and words are the chat bar's, drawn from the stage the server answers.
            expect(self.fix["state"]).to(equal(FIXING))
        with and_("the row's status says The chat is fixing this."):
            # The colour, glyph and words are the chat bar's, drawn from the stage the server answers.
            expect(self.fix["state"]).to(equal(FIXING))
        with and_("the row shows Root cause: the Story UI's start script names a port another app holds, and the context \"Pressing the Story UI on the health panel\""):
            expect(self.fix["root_cause"]).to(equal("the Story UI's start script names a port another app holds"))
        with but_("the row does not offer Send, since the failure was sent to the chat"):
            pending(NO_DASHBOARD)
    with scenario("Close the failure dashboard from its icon"):
        with given("the ++failure dashboard++ is open on the right, listing \"The Story UI did not open\""):
            pending(NO_DASHBOARD)
        with when("the Person closes the ++failure dashboard++ from the ++failure icon++"):
            pending(NO_DASHBOARD)
        with then("the failure dashboard no longer shows"):
            pending(NO_DASHBOARD)
        with and_("the failure icon still shows in red, with no words beside it"):
            pending(CHAT_BAR_DRAWS)
    with scenario("A newer failure goes on top of the failure dashboard"):
        with given("the chat bar holds the ++failure++ \"The Story UI did not open\", not sent to the chat"):
            self.failure = Failure.describe('The Story UI did not open', '')
            self.home = tempfile.TemporaryDirectory()
            self.fixes = FailureFixes(Path(self.home.name))
        with when("the Person opens the File Explorer and it fails with the failure \"The File Explorer did not load\", with the context \"Reading the File Explorer\""):
            pending(CHAT_BAR_DRAWS)
        with then("the ++failure icon++ shows red, with no words beside it"):
            pending(CHAT_BAR_DRAWS)
        with and_("no ++failure dashboard++ opens until the Person opens it"):
            pending(NO_DASHBOARD)
        with when("the Person opens the ++failure dashboard++ from its ++failure icon++"):
            # What showing a failure asks the server: the stage of its fix (failure-fix.of, watchFix in failure-client.ts).
            self.fix = self.fixes.of(self.failure.failure)
        with then("the top row of the ++failure dashboard++ shows the red ▲ raised icon and the full text \"The File Explorer did not load\", with the context \"Reading the File Explorer\""):
            pending(NO_DASHBOARD)
        with and_("the row below it shows the red ▲ raised icon and \"The Story UI did not open\""):
            pending(NO_DASHBOARD)
    with scenario("A new failure goes on top of the open failure dashboard"):
        with given("the ++failure dashboard++ is open on the right, listing \"The Story UI did not open\""):
            pending(NO_DASHBOARD)
        with when("the Person opens the File Explorer and it fails with the failure \"The File Explorer did not load\", with the context \"Reading the File Explorer\""):
            pending(CHAT_BAR_DRAWS)
        with then("the ++failure dashboard++ stays open, its top row showing the red ▲ raised icon and the full text \"The File Explorer did not load\", with the context \"Reading the File Explorer\""):
            pending(NO_DASHBOARD)
        with and_("the row below it shows \"The Story UI did not open\""):
            pending(NO_DASHBOARD)
        with and_("the ++failure icon++ pulses in red"):
            pending(CHAT_BAR_DRAWS)
    with scenario("Open the failure dashboard while its icon pulses"):
        with given("the Person sent \"The Story UI did not open\" to the chat from its row and the chat did not take the prompt"):
            pending(NO_DASHBOARD)
        with and_("the ++failure icon++ pulses with the new failure \"The fix did not reach the chat\""):
            pending(CHAT_BAR_DRAWS)
        with when("the Person opens the ++failure dashboard++ from its ++failure icon++"):
            pending(NO_DASHBOARD)
        with then("the top row of the ++failure dashboard++ shows the red ▲ raised icon and the full text \"The fix did not reach the chat\""):
            pending(NO_DASHBOARD)
        with and_("the row below it shows \"The Story UI did not open\""):
            pending(NO_DASHBOARD)
    with scenario("Send a failure to the chat from its row"):
        with given("the ++failure dashboard++ is open, listing \"The Story UI did not open\" with the context \"Pressing the Story UI on the health panel\""):
            pending(NO_DASHBOARD)
        with and_("its row shows the red ▲ raised icon, its status says not sent, and the row offers Send"):
            pending(NO_DASHBOARD)
        with when("the Person sends the ++failure++ to the chat from its row"):
            pending(NO_DASHBOARD)
        with then("the chat is sent \"The Story UI did not open\" with its context, to be fixed"):
            pending(NO_DASHBOARD)
        with and_("the row's status says sent to the chat, and its icon turns to the yellow ⋯ fixing icon"):
            pending(NO_DASHBOARD)
        with but_("the row no longer offers Send"):
            pending(NO_DASHBOARD)
    with scenario("Each failure's row shows the icon of how far its fix has come"):
        # examples: raised
        # outline-examples: {"raised": {"example": "raised", "failure": "The Story UI did not open", "fix stage": "not sent to the chat", "colour": "red", "icon": "▲ raised"}}
        with given("the chat bar holds the ++failure++ \"{failure}\", and its ++fix stage++ is {fix stage}"):
            pending(NO_DASHBOARD)
        with when("the Person opens the ++failure dashboard++ from its ++failure icon++"):
            pending(NO_DASHBOARD)
        with then("the failure's row shows the {colour} {icon} icon and the failure's full text \"{failure}\""):
            pending(NO_DASHBOARD)
    with scenario("A failure too long for one line shows its whole words in its row"):
        with given("the chat bar holds the ++failure++ \"The Story UI did not open: its start script names port 5173, which the Board's server holds, so the Story UI stopped before it answered\" with the context \"Pressing the Story UI on the health panel\""):
            self.failure = Failure.describe("The Story UI did not open: its start script names port 5173, which the Board's server holds, so the Story UI stopped before it answered", 'Pressing the Story UI on the health panel')
            self.home = tempfile.TemporaryDirectory()
            self.fixes = FailureFixes(Path(self.home.name))
        with when("the Person opens the ++failure dashboard++ from its ++failure icon++"):
            # What showing a failure asks the server: the stage of its fix (failure-fix.of, watchFix in failure-client.ts).
            self.fix = self.fixes.of(self.failure.failure)
        with then("the failure's row shows the failure's whole words, \"The Story UI did not open: its start script names port 5173, which the Board's server holds, so the Story UI stopped before it answered\", carried on over as many lines as they need"):
            pending(CUT_AT_LINE_END)
        with and_("the context \"Pressing the Story UI on the health panel\" shows beneath them"):
            pending(CHAT_BAR_DRAWS)
