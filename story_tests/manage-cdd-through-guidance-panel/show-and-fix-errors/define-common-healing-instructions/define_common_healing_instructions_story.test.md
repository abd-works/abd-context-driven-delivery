---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Define Common Healing Instructions

### Domain terms

- ++common healing instructions++ — what the chat is told to do to heal any error, whatever its type, written by the Person.
- ++`.cdd/` folder++ — the repository's own CDD folder, which already keeps the robot briefs (`.cdd/robot-brief.md`, `.cdd/global-robot-brief.md`), so every chat on the repository reads the same instructions.
- ++error++ — something a person ran that did not work: what failed with the reason it gave, and the context it failed in (`tools/error_display/failure.py` *Failure*).

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Define Common Healing Instructions | Requested 2026-12-10, "when any error happens, do these instructions; saved in the cdd repo .cdd/" |
| `.cdd/robot-brief.md`, `.cdd/global-robot-brief.md` | the repository's `.cdd/` folder already keeps instructions every chat on the repository reads |
| Not built (checked 2026-12-10) | nothing keeps or reads healing instructions today; these scenarios are Intended |

#### Scenario: Write the common healing instructions into the repository's .cdd folder

*Given* the repository of ticket bookshop has a ++`.cdd/` folder++  
  *But* it keeps no ++common healing instructions++ yet  
*When* the Person writes the common healing instructions *Read the cdd server's log first, then fix the cause and add a test that fails without the fix*  
*Then* the repository's `.cdd/` folder keeps those instructions, beside its robot briefs  
  *And* every chat on the repository heals an ++error++ with those same instructions

#### Scenario: Change the common healing instructions for every chat at once

*Given* the repository's `.cdd/` folder keeps the ++common healing instructions++ *Read the cdd server's log first, then fix the cause and add a test that fails without the fix*  
  *And* lens-chat and atlas-chat both work on the repository  
*When* the Person changes the common healing instructions to *Read the session's log first, then fix the cause*  
*Then* the `.cdd/` folder keeps the new instructions in place of the old  
  *And* the next error lens-chat or atlas-chat heals is healed with the new instructions
