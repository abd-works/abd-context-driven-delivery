---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Heal Errors With Healing Instructions

### Domain terms

- ++heal++ — send an error to the chat with the healing instructions that apply to it: the common ones, then those of its error type when the `.cdd/` folder keeps an entry for it; or its type's alone, when that entry is set to replace the common ones.
- ++add or replace++ — the setting of an error type's entry: add (the default) sends its instructions after the common ones, replace sends them in their place (Define Error Specific Healing Instructions).
- ++error++ — something a person ran that did not work: what failed with the reason it gave, the context it failed in, and its error type (`tools/error_display/failure.py` *Failure*).
- ++error list++ — every error of every window, each on its own line, which the error icon expands to (List Every Error From Error Icon).
- ++common healing instructions++, ++error specific healing instructions++ — kept in the repository's `.cdd/` folder (Define Common Healing Instructions, Define Error Specific Healing Instructions).
- ++Send fixes directly++ — the repository's one switch for how a fix reaches the chat: off, it waits in the chat's prompt; on, it is sent (`space/session/fix_sending.py` *FixSending*).
- ++chosen chat++ — the chat every message, fix and comment from any window goes to (Choose Chat For Messages).

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Heal Errors With Healing Instructions | Requested 2026-12-10, "run the instruction on all errors, any error": heal one error from its line in the error list, or every error at once; the chat is sent each error with the common healing instructions and those of its type |
| `.context/story-map.md`, Define Error Specific Healing Instructions | an error of a type with an entry is healed with its own instructions as well as the common ones |
| The person, 2026-12-10 | "be specific on whether error specific healing instructions add or override common; it can be edited, default add" |
| `.context/story-map.md`, Send To Chat Directly Or To Prompt First | every message a window sends to the chat waits in its prompt while Send fixes directly is off |
| Not built (checked 2026-12-10) | nothing heals with healing instructions today; these scenarios are Intended |

### Background

*Given* the repository of ticket bookshop keeps in its `.cdd/` folder the ++common healing instructions++ *Read the cdd server's log first, then fix the cause and add a test that fails without the fix*  
  *And* it keeps the ++error specific healing instructions++ of `StoryMapEditRefused`: *Read the rule the refusal names, fix the story map under the story map rules, then call graph.synch*, set to add to the common ones  
  *And* lens-chat is the ++chosen chat++  
  *And* the ++error list++ holds the ++error++ "The move of Ship Order was refused: verb-noun-format", of type `StoryMapEditRefused`, raised in the Story UI  
  *And* it holds the error "`.context/thin-slice.md` could not be shown", of type `FileNotFoundError`, raised in the Content Viewer

#### Scenario: Heal one error with the common instructions and those of its type

*Given* ++Send fixes directly++ is on  
*When* the Person heals "The move of Ship Order was refused: verb-noun-format" from its line in the error list  
*Then* lens-chat is sent that error, its context, the common healing instructions and then the healing instructions of `StoryMapEditRefused`  
  *And* that error shows yellow, as sent to the chat  
  *But* "`.context/thin-slice.md` could not be shown" is not sent and stays red

#### Scenario: Heal every error at once

*Given* ++Send fixes directly++ is on  
*When* the Person heals every error in the error list  
*Then* lens-chat is sent "The move of Ship Order was refused: verb-noun-format" with the common healing instructions and those of `StoryMapEditRefused`  
  *And* it is sent "`.context/thin-slice.md` could not be shown" with the common healing instructions alone, since `FileNotFoundError` has no entry of its own  
  *And* both errors show yellow, as sent to the chat

#### Scenario: Heal an error into the chat's prompt while fixes wait there

*Given* ++Send fixes directly++ is off  
*When* the Person heals "`.context/thin-slice.md` could not be shown" from its line in the error list  
*Then* the error, its context and the common healing instructions are put in lens-chat's prompt for the Person to edit and send  
  *And* the error list says the heal waits in the chat's prompt

#### Scenario: Heal an error whose type's instructions replace the common ones

*Given* ++Send fixes directly++ is on  
  *And* the entry for `StoryMapEditRefused` is set to ++add or replace++: replace  
*When* the Person heals "The move of Ship Order was refused: verb-noun-format" from its line in the error list  
*Then* lens-chat is sent that error, its context and the healing instructions of `StoryMapEditRefused`  
  *But* it is not sent the common healing instructions
