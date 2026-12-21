---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Define Error Specific Healing Instructions

### Domain terms

- ++error specific healing instructions++ — what the chat is told to do to heal one kind of error, an entry named by its exception or error type, written by the Person.
- ++error type++ — the exception or error type that names an entry, such as `StoryMapEditRefused`, the refusal a story map edit raises (`cdd_guidance/practices/stories/model/opened_story_map.py`).
- ++common healing instructions++ — what the chat is told to do to heal any error (Define Common Healing Instructions).
- ++add or replace++ — the setting of an error type's entry that says whether its instructions are sent after the common ones (add) or in their place (replace); add unless the Person changes it.
- ++send right away++ — the setting of an error type's entry that says whether an error of that type is sent to the chat as soon as it is raised; off unless the Person turns it on.
- ++`.cdd/` folder++ — the repository's own CDD folder, which keeps the robot briefs and the common healing instructions.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Define Error Specific Healing Instructions | Requested 2026-12-10, "same place but an entry by exception / error type": an error of that type is healed with its own instructions as well as the common ones |
| The person, 2026-12-10 | "send fixes on should be configured by exception type ... sent right away or not; default is off" |
| The person, 2026-12-10 | "be specific on whether error specific healing instructions add or override common; it can be edited, default add" |
| `.context/story-map.md`, Define Common Healing Instructions | the common instructions are kept in `.cdd/`, the same place |
| Not built (checked 2026-12-10) | nothing keeps or reads healing instructions today; these scenarios are Intended |

#### Scenario: Write the healing instructions of one error type

*Given* the repository's ++`.cdd/` folder++ keeps the ++common healing instructions++ *Read the cdd server's log first, then fix the cause and add a test that fails without the fix*  
  *But* it keeps no entry for the ++error type++ `StoryMapEditRefused`  
*When* the Person writes the healing instructions of `StoryMapEditRefused`: *Read the rule the refusal names, fix the story map under the story map rules, then call graph.synch*  
*Then* the `.cdd/` folder keeps an entry named `StoryMapEditRefused` holding those instructions, beside the common ones  
  *And* its instructions are set to ++add or replace++: add, so they follow the common ones  
  *And* ++send right away++ is off for `StoryMapEditRefused`  
  *And* the common healing instructions are kept as they were

#### Scenario: Keep each error type's instructions in an entry of its own

*Given* the repository's ++`.cdd/` folder++ keeps an entry for the ++error type++ `StoryMapEditRefused`  
*When* the Person writes the healing instructions of `FileCommentNoLongerOnItsLinesError`: *Find the comment's lines again by its text and move the comment there*  
*Then* the `.cdd/` folder keeps an entry named `FileCommentNoLongerOnItsLinesError` holding those instructions  
  *And* the entry for `StoryMapEditRefused` is kept as it was

#### Scenario: Send an error type's fixes to the chat right away

*Given* the repository's ++`.cdd/` folder++ keeps an entry for the ++error type++ `StoryMapEditRefused`, with ++send right away++ off  
*When* the Person turns ++send right away++ on for `StoryMapEditRefused`  
*Then* the entry for `StoryMapEditRefused` keeps ++send right away++ on, beside its instructions  
  *And* every other error type's entry keeps its own setting

#### Scenario: Set an error type's instructions to replace the common ones

*Given* the repository's ++`.cdd/` folder++ keeps an entry for the ++error type++ `StoryMapEditRefused`, set to add to the common healing instructions  
*When* the Person sets the instructions of `StoryMapEditRefused` to replace the common ones  
*Then* the entry for `StoryMapEditRefused` is set to ++add or replace++: replace  
  *And* the common healing instructions are kept as they were, for every other error type
