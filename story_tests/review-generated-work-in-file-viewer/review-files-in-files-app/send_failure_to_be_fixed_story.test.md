---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Review Files In Files App <!-- id:ep-0dw0vn -->

Map: [story-map.md](../../../.context/story-map.md#e-review-files-in-files-app). Acceptance tests: `tools/error_display/failure_spec.py` for what a failure answers (its kind's causes and its fix command); `harness/files_app/app/files/failure-fixes.spec.ts` for what only the page shows; `send-failure-to-be-fixed.story.ui_e2e_spec.py` beside this file for the page on its real server. The other scenarios of this epic are in [review_files_in_files_app_story.test.md](review_files_in_files_app_story.test.md).

### Domain terms

- failure: something a person ran that did not work, as a person sees it: what failed with the reason it gave, and the context it failed in (`tools/error_display/failure.py` *Failure*).
- failure kind: the kind of failure a page or an action met, which holds the causes that kind most often has, the likeliest first: a file that cannot be shown, a link to a file or heading that is not there, a graph view that fails, a render action that fails, a generate action that fails, session roots that are wrong or missing (*FailureKind*, `FAILURE_KINDS`).
- fix command: what Fix sends to the chat, the debug session command with the fix chosen and, as its details, the failure, its context and its kind's causes to check first (`Failure.fix_command`, `space/session` `debug_session`).
- Send fixes directly: the repository's one switch, in the CDD Kanban's header and the Files app's, for how a fix or a comment reaches a chat: off, as it is until someone turns it on, it goes into the chat's prompt for the person to edit and send; on, it is sent to the chat (`space/session/fix_sending.py` *FixSending*, `board.set_sends_fixes_directly`).
- failure band: the band under the Files page's head that keeps each failure the page met, with Fix and its dismiss, until a person dismisses it (`harness/files_app/app/files/failure-band-view.tsx`, `failure-fixes.ts` *FailureFixes*).

## Story: Send Failure To Be Fixed <!-- id:st-vbvba7 -->

Requested 2026-11-20, the person: "error in display or rendering / generation action or session roots --> fix button with most common causes listed to send to ai to fix".

#### Scenario: Send a file that cannot be shown to be fixed <!-- id:sc-8xqi8r -->

*Given* the session of ticket bookshop lists `.context/thin-slice.md`, and the chat lens-chat opened the Files app on it <!-- id:st-r9y5lm -->
*And* `.context/thin-slice.md` was deleted on disk after the page listed it <!-- id:st-nr3r5l -->
*When* the Person opens `.context/thin-slice.md` <!-- id:st-mt78ri -->
*Then* the failure band shows the failure with the context it failed in, opening `.context/thin-slice.md`, and a Fix button <!-- id:st-piaqe9 -->
*When* the Person asks for the failure to be fixed <!-- id:st-o2d6tj -->
*Then* the failure band lists the most common causes of a file that cannot be shown, the first that the file was moved, renamed or deleted after the page listed it <!-- id:st-9ynbjj -->
*And* the fix command, whose details hold the failure, its context and each of those causes, is put in the prompt of the chat lens-chat, since the repository does not send fixes directly <!-- id:st-3zqm4w -->
*And* the failure band says the fix waits in the chat's prompt to edit and send <!-- id:st-0yf3fc -->

#### Scenario: Send links that lead nowhere to be fixed <!-- id:sc-kbj7s1 -->

*Given* the story map `.context/story-map.md` of ticket bookshop links to `returns-policy.md`, which is not there <!-- id:st-uj1855 -->
*When* the Person opens `.context/story-map.md` <!-- id:st-and1cg -->
*Then* the failure band shows that `.context/story-map.md` has a link that leads nowhere, `.context/returns-policy.md` is not there, with a Fix button <!-- id:st-ugq3it -->
*When* the Person asks for the failure to be fixed <!-- id:st-0kur2o -->
*Then* the failure band lists the most common causes of a link to a file or heading that is not there <!-- id:st-r12na3 -->
*And* the fix command with those causes is put in the prompt of the chat lens-chat <!-- id:st-tagr7c -->

#### Scenario: Send the fix straight to the chat while fixes send directly <!-- id:sc-p8wqra -->

*Given* the Person turned Send fixes directly on, in the Files app's head or the CDD Kanban's <!-- id:st-9es8xm -->
*And* the failure band shows that `.context/story-map.md` has a link that leads nowhere <!-- id:st-c92tgk -->
*When* the Person asks for the failure to be fixed <!-- id:st-qgmni3 -->
*Then* the chat lens-chat is sent the fix command with those causes, to run without editing <!-- id:st-b2ww31 -->
*And* the failure band says the fix was sent to the chat <!-- id:st-odzfb0 -->

#### Scenario: Show the causes on a page no chat opened <!-- id:sc-r0gzs6 -->

*Given* the Files app is opened by no chat on the files of a session that is not there, so the files did not list <!-- id:st-919jxr -->
*When* the Person asks for the failure to be fixed <!-- id:st-7di8ju -->
*Then* the failure band lists the most common causes of session roots that are wrong or missing <!-- id:st-ab4q9w -->
*And* it shows the fix command and says to copy it into a chat, since no chat opened the page <!-- id:st-dierkp -->
*And* nothing is sent <!-- id:st-hg68zt -->

#### Scenario: Say why a fix did not reach the chat <!-- id:sc-ef5eu0 -->

*Given* the chat that opened the Files app is no longer connected <!-- id:st-6u6nvb -->
*When* the Person asks for a failure to be fixed <!-- id:st-n3pa21 -->
*Then* the failure band lists the causes and says the fix did not reach the chat, with the reason the chat gave <!-- id:st-li6d3w -->
*And* the Person can ask for the fix again <!-- id:st-qu4qne -->

#### Scenario: Dismiss a failure <!-- id:sc-so1ilr -->

*Given* the failure band shows a failure <!-- id:st-ucnfhv -->
*When* the Person dismisses it <!-- id:st-0kc6nx -->
*Then* the failure band no longer shows it <!-- id:st-5rfxtv -->
*And* reading the same file again does not bring it back <!-- id:st-mmhh2o -->

#### Scenario: Refuse a kind no failure has <!-- id:sc-1v92sc -->

*Given* the failure kinds are a file that cannot be shown, a missing link, a graph view, a render, a generate and the session's roots <!-- id:st-ac2ktz -->
*When* a failure is described with the kind weather <!-- id:st-02v732 -->
*Then* the failure is refused, naming weather and the kinds there are <!-- id:st-l1r7kv -->
*But* a failure described with no kind lists no causes, and its fix command still holds the failure and its context <!-- id:st-pf1y22 -->
