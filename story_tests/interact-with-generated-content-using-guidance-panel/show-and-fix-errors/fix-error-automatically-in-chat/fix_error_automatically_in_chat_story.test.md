---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Fix Error Automatically In Chat

### Domain terms

- ++error++ — something a person ran that did not work, as a person sees it: what failed with the reason it gave and the context it failed in (`tools/error_display/failure.py` *Failure*).
- ++fix command++ — what is sent to the chat to fix an error: the debug session command with the error, its context and its kind's causes to check first (`Failure.fix_command`).
- ++error type++ — the exception type that names an error, such as `FileNotFoundError`, and the entry of its own healing instructions (Define Error Specific Healing Instructions).
- ++send right away++ — the setting of an error type's healing instructions that says whether an error of that type is sent to the chat as soon as it is raised; off unless the Person turns it on for that type.
- ++chosen chat++ — the chat every message, fix and comment from any window goes to (Choose Chat For Messages).
- ++healing instructions++ — what the chat is told to do to heal an error: the repository's common ones and those of the error's own type, kept in its `.cdd/` folder (Define Common Healing Instructions, Define Error Specific Healing Instructions).
- ++fix stage++ — how far the chat has come fixing an error: fixing, then fixed, reload or reinstall (`tools/error_display/failure_fix.py` *FailureFix*).

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Display Error In Every UI | Requested 2026-12-07: an error "is fixed by the chat on its own when Send fixes directly is on" |
| The person, 2026-12-10 | "send fixes on should be configured by exception type ... part of that is sent right away or not; default is off": the setting moves from the one repository switch to each error type's healing instructions |
| `.context/story-map.md`, Heal Errors With Healing Instructions | each error is sent with the common healing instructions and those of its type |
| `.context/story-map.md`, List Every Error From Error Icon | yellow once an error is sent to the chat |
| `harness/chat-ui/pane/hooks/error-display/failure-client.ts` `fixFailure`, `fixedStageOf` | Observed: an error already on its way, or one whose fix the chat reported, is not sent again |
| Not built (checked 2026-12-10) | no window sends an error unasked today; these scenarios are Intended |

#### Scenario: An error of a type set to send right away is sent to the chat unasked

*Given* the session of ticket bookshop lists `.context/thin-slice.md`, and lens-chat is the ++chosen chat++  
  *And* the repository's common ++healing instructions++ say *Read the cdd server's log first, then fix the cause and add a test that fails without the fix*  
  *And* the healing instructions of the ++error type++ `FileNotFoundError` say *Find where the file went and list it again*, with ++send right away++ on  
  *But* `.context/thin-slice.md` was deleted on disk after the Content Viewer listed it  
*When* the Person opens `.context/thin-slice.md` in the Content Viewer  
*Then* the Content Viewer raises the ++error++ "`.context/thin-slice.md` could not be shown", of type `FileNotFoundError`, with the context "opening `.context/thin-slice.md`"  
  *And* lens-chat is sent the ++fix command++ for that error with the common healing instructions and those of `FileNotFoundError`, without the Person asking  
  *And* the error shows yellow, as sent to the chat

#### Scenario: An error of a type not set to send right away waits for the Person

*Given* lens-chat is the ++chosen chat++  
  *But* the ++error type++ `FileNotFoundError` has no healing instructions of its own, so ++send right away++ is off for it  
  *And* `.context/thin-slice.md` was deleted on disk after the Content Viewer listed it  
*When* the Person opens `.context/thin-slice.md` in the Content Viewer  
*Then* the error "`.context/thin-slice.md` could not be shown" shows red, with Fix  
  *But* nothing is sent to lens-chat or put in its prompt

#### Scenario: An error the chat already reported fixed is not sent again

*Given* the healing instructions of the ++error type++ `StoryUiNotOpened` have ++send right away++ on  
  *And* lens-chat reported the ++fix stage++ reload for the error "The Story UI did not open", of type `StoryUiNotOpened`  
*When* the Person opens the Story UI again and it fails with the same error  
*Then* the error shows green, saying to reload the page to get the fix  
  *But* lens-chat is not sent its fix command a second time
