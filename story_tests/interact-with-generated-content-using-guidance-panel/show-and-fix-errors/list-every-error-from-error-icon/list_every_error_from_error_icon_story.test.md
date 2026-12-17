---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: List Every Error From Error Icon

### Domain terms

- ++error icon++ — the one icon that stands for the errors of every window, coloured as the chat bar's failure icon is: red while an error is raised, yellow once it is sent to the chat, green once it is fixed.
- ++error list++ — what the error icon expands to: every error, each with its colour, its words and its window.
- ++error++ — something a person ran that did not work: what failed with the reason it gave, and the context it failed in (`tools/error_display/failure.py` *Failure*).
- ++window++ — the pane the error happened in, such as the Content Viewer, the Story UI or the KG App; every failure reaches the panel naming the pane it happened in (`space/guidance_panel/.context/guidance-panel-model.md`, tools/error_display Constraint).
- ++fix stage++ — how far the chat has come fixing an error: fixing, then fixed, reload or reinstall (`tools/error_display/failure_fix.py` *FailureFix*). Fixed means the fix is already served and nothing is left to do; reload means the fix is in but the page must be reloaded to get it; reinstall means CDD must be installed again to get it, because the fix changed what the installer writes.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, List Every Error From Error Icon | Requested 2026-12-10, "display error like chat ui: red raised, yellow to chat, green fixed, but it should expand to see list of all" |
| `harness/chat-ui/pane/hooks/error-display/failure-view.tsx` `colourOf` | Observed on the chat bar: red while nobody sent the failure to be fixed, yellow while the chat reports it fixing, green once it reports it fixed, reload or reinstall |
| `space/guidance_panel/.context/guidance-panel-model.md`, tools/error_display | every failure lands under the panel, naming the pane it happened in |
| Show Failure Icon In Status Row, Open Failure From Its Icon | the chat bar's icon shows and opens only the one failure; this icon lists them all |
| The person, 2026-12-10 | "shouldn't fixed and ready be different colours and different icons": an error that waits on the Person to reload or reinstall is shown apart from one that is done |
| Not built (checked 2026-12-10) | no window lists every error today; these scenarios are Intended |

#### Scenario: Expand the error icon to list every window's errors

*Given* the session of ticket bookshop holds the ++error++ "`.context/thin-slice.md` could not be shown", raised in the Content Viewer  
  *And* it holds the error "The Story UI did not open", raised in the Story UI  
  *And* it holds the error "The Knowledge Graph app did not load", raised in the KG App  
*When* the Person expands the ++error icon++  
*Then* the ++error list++ shows all three errors, each in the colour of its fix stage  
  *And* it names the Content Viewer beside "`.context/thin-slice.md` could not be shown"  
  *And* it names the Story UI beside "The Story UI did not open"  
  *And* it names the KG App beside "The Knowledge Graph app did not load"

#### Scenario Outline: Each error in the list takes the colour of how far its fix has come

*Given* the session of ticket bookshop holds the ++error++ "{error}", raised in the {window}  
  *And* its ++fix stage++ is {fix stage}  
*When* the Person expands the ++error icon++  
*Then* the ++error list++ shows "{error}" in {colour}, with the icon {icon}  
  *And* the ++error icon++ on the guidance panel is {colour} too, since "{error}" is the newest error

##### Examples

| error | window | fix stage | colour | icon |
| --- | --- | --- | --- | --- |
| `.context/thin-slice.md` could not be shown | Content Viewer | not sent to the chat | red | ▲ raised |
| The Story UI did not open | Story UI | sent to the chat, fixing | yellow | ⋯ fixing |
| The Knowledge Graph app did not load | KG App | fixed | green | ✓ fixed |
| The Story UI did not open | Story UI | reload | blue | ↻ reload the page |
| The Story UI did not open | Story UI | reinstall | blue | ⬇ reinstall CDD |

#### Scenario: An error raised in a window shows on the error icon alone

*Given* the session of ticket bookshop holds no ++error++, and the KG App is open  
*When* the KG App raises the error "The Knowledge Graph app did not load"  
*Then* the ++error icon++ on the guidance panel turns red, with no words beside it  
  *And* the KG App and every other window draw no error, and no ++error list++ is open  
*When* the Person rests the pointer on the ++error icon++  
*Then* a card beside the icon says "The Knowledge Graph app did not load"  
*When* the Person presses the ++error icon++  
*Then* the ++error list++ opens at the right of the windows and shows "The Knowledge Graph app did not load"  
*When* the Person closes the ++error list++  
*Then* the error list is gone and the ++error icon++ stays red, since the error is still raised

#### Scenario: The error list opens only when the Person presses the error icon

*Given* the KG App raised the ++error++ "The Knowledge Graph app did not load", and the Person opened the ++error list++ from the ++error icon++  
*When* the Person takes the error off the ++error list++ with its ✕  
*Then* the ++error icon++ and the ++error list++ are gone, since no error is left  
*When* the KG App raises the error "The Knowledge Graph app did not load" again  
*Then* the ++error icon++ turns red, and no ++error list++ is open until the Person presses the error icon

#### Scenario: Copy an error for the chat from the error list

*Given* the KG App raised the ++error++ "The Knowledge Graph app did not load", and the Person opened the ++error list++ from the ++error icon++  
*When* the Person presses Copy for AI beside "The Knowledge Graph app did not load"  
*Then* the clipboard holds "The Knowledge Graph app did not load", for the Person to paste to a chat

#### Scenario: Reach the error icon card from the keyboard

*Given* the KG App raised the ++error++ "The Knowledge Graph app did not load"  
*When* the Person moves the keyboard focus to the ++error icon++  
*Then* a card beside the icon says "The Knowledge Graph app did not load"  
*When* the Person moves the keyboard focus off the ++error icon++  
*Then* the card is gone
