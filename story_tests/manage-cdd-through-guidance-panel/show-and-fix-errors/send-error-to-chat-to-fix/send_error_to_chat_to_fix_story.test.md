---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

Map: [story-map.md](../../../../.context/story-map.md#e-show-and-fix-errors). Acceptance tests: `tools/error_display/failure_spec.py` for what a failure answers (its kind's causes and its fix command); `panel/apps/guidance_panel/shared/files/failure-fixes.spec.ts` for what only the page shows; `send-failure-to-be-fixed.story.ui_e2e_spec.py` beside this file for the page on its real server. The other scenarios of this epic are in [review_files_in_files_app_story.test.md](../../work-in-a-session/list-session-files/list_session_files_story.test.md).

### Domain terms

- failure: something a person ran that did not work, as a person sees it: what failed with the reason it gave, and the context it failed in (`tools/error_display/failure.py` *Failure*).
- failure kind: the kind of failure a page or an action met, which holds the causes that kind most often has, the likeliest first: a file that cannot be shown, a link to a file or heading that is not there, the Knowledge Graph app that fails, a render action that fails, a generate action that fails, a session's workpath that is wrong or missing (*FailureKind*, `FAILURE_KINDS`).
- fix command: what Fix sends to the chat, the debug session command with the fix chosen and, as its details, the failure, its context and its kind's causes to check first (`Failure.fix_command`, `space/session` `debug_session`).
- Send fixes directly: the repository's one switch, on the guidance panel's last line and in the CDD Kanban's header, for how a fix or a comment reaches the chat chosen for messages: off, as it is until someone turns it on, it goes into the chat's prompt for the person to edit and send; on, it is sent to the chat (`space/session/fix_sending.py` *FixSending*, `fix-sending.send_directly`).
- failure band: the band under the Files page's head that keeps each failure the page met, with Fix and its dismiss, until a person dismisses it (`panel/apps/guidance_panel/shared/files/failure-band-view.tsx`, `failure-fixes.ts` *FailureFixes*).

## Story: Send Error To Chat To Fix

Requested 2026-11-20, the person: "error in display or rendering / generation action or session roots --> fix button with most common causes listed to send to ai to fix".

#### Scenario: Send a file that cannot be shown to be fixed

*Given* the session of ticket bookshop lists `.context/thin-slice.md`, and the chat lens-chat opened the Files app on it
*And* `.context/thin-slice.md` was deleted on disk after the page listed it
*When* the Person opens `.context/thin-slice.md`
*Then* the guidance panel's error icon turns red, and the error list it opens shows the failure with the context it failed in, opening `.context/thin-slice.md`, and a Fix button, while the Content Viewer draws no failure
*When* the Person asks for the failure to be fixed
*Then* the error list lists the most common causes of a file that cannot be shown, the first that the file was moved, renamed or deleted after the page listed it
*And* the fix command, whose details hold the failure, its context and each of those causes, is put in the prompt of the chat lens-chat, since the repository does not send fixes directly
*And* the error list says the fix waits in the chat's prompt to edit and send

#### Scenario: Send links that lead nowhere to be fixed

*Given* the story map `.context/story-map.md` of ticket bookshop links to `returns-policy.md`, which is not there
*When* the Person opens `.context/story-map.md`
*Then* the error list the guidance panel's error icon opens shows that `.context/story-map.md` has a link that leads nowhere, `.context/returns-policy.md` is not there, with a Fix button
*When* the Person asks for the failure to be fixed
*Then* the error list lists the most common causes of a link to a file or heading that is not there
*And* the fix command with those causes is put in the prompt of the chat lens-chat

#### Scenario: Send the fix straight to the chat while fixes send directly

*Given* the Person turned Send directly on in the guidance panel
*And* the error list the guidance panel's error icon opens shows that `.context/story-map.md` has a link that leads nowhere
*When* the Person asks for the failure to be fixed
*Then* the chat lens-chat is sent the fix command with those causes, to run without editing
*And* the error list says the fix was sent to the chat

#### Scenario: Show the causes on a page no chat opened

*Given* the Files app is opened by no chat on the files of a session that is not there, so the files did not list
*When* the Person asks for the failure to be fixed
*Then* the error list the guidance panel's error icon opens lists the most common causes of a session's workpath that is wrong or missing
*And* it shows the fix command and says to copy it into a chat, since no chat opened the page
*And* nothing is sent

#### Scenario: Say why a fix did not reach the chat

*Given* the chat that opened the Files app is no longer connected
*When* the Person asks for a failure to be fixed
*Then* the error list the guidance panel's error icon opens lists the causes and says the fix did not reach the chat, with the reason the chat gave
*And* the Person can ask for the fix again

#### Scenario: Send a failure met while no chat was chosen once one is

*Given* the guidance panel was opened by no chat, and no chat is chosen for messages  
*When* a pane of the guidance page fails  
*Then* the error list the guidance panel's error icon opens shows the failure, and that the chat was not told: Pick the chat to send to in the chat list first.  
*When* the Person chooses lens-chat in the guidance panel's chat list  
*Then* the failure is sent to lens-chat, once  
  *And* the error list no longer says the chat was not told

#### Scenario: Dismiss a failure

*Given* the error list the guidance panel's error icon opens shows a failure
*When* the Person dismisses it
*Then* the error list no longer shows it
*And* reading the same file again does not bring it back

#### Scenario: Refuse a kind no failure has

*Given* the failure kinds are a file that cannot be shown, a missing link, the Knowledge Graph app, a render, a generate and the session's workpath
*When* a failure is described with the kind weather
*Then* the failure is refused, naming weather and the kinds there are
*But* a failure described with no kind lists no causes, and its fix command still holds the failure and its context
