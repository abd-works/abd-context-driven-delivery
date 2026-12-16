# Principles our tools and guidance already follow

**Status:** draft for review, 2026-12-15.

This document starts from the evidence. It sets aside the practices and principles we have already written down and asks what the guidance and the code show we believe. A principle is here only if something in the repository acts on it.

## The short version

| | Principle | In one line |
|---|---|---|
| **Who does what** | 1. AI orchestrates, tools execute | AI decides what to do; ordinary code does it |
| | 2. Compute what you can, judge the rest | A program checks facts; AI or a person judges meaning |
| | 3. Match the mind to the work | Code first, then a cheaper model, then the strongest one |
| | 4. AI proposes, people decide | Some decisions belong to a person |
| | 5. People and AI use the same tools | One set of operations, whoever is working |
| **What we work on** | 6. Change the model, not the text | Edit a story or a class, not lines in a file |
| | 7. Everything has an address and a link | Connections are recorded, never guessed |
| | 8. One model, many views | Everyone sees the same thing in their own form |
| | 9. Work out the context, don't remember it | Links decide what a change touches |
| **How we work** | 10. One grammar for all work | Action × lens × depth |
| | 11. Think in conversation, then commit | Discuss a rough shape before making the real thing |
| | 12. Guidance arrives when it is needed | Rules come with the step they apply to |
| | 13. Work outlives the chat | State is kept outside the conversation |
| **How we trust it** | 14. Evidence, not claims | Done means something recorded it as done |
| | 15. Refuse clearly, and say what to do next | Stop on a problem, with a way forward |
| | 16. Never lose a person's work | Tools add to what people made; they don't replace it |
| | 17. Treat the method as software | Guidance has source, tests, releases and fixes |

---

## Who does what

### 1. AI orchestrates, tools execute

AI is good at understanding what someone wants and choosing the next step. It is unreliable at doing the same mechanical thing a hundred times. So AI reads, asks, decides and calls tools, and ordinary code converts, renames, links, draws, measures and checks.

**What shows it:**
- Each operation is marked as one of two kinds: `@agent_tool`, code that runs now, or `@agent_instructions`, a recipe AI follows. A recipe names the tools AI may call along the way.
- `generate` is a recipe that hands AI the `render` and `validate` tools.
- AI can rename a story or add a class with one call, and the code works out which lines to write.

**In practice:** when AI keeps getting a repeated step wrong, build a tool for it before writing a longer prompt.

### 2. Compute what you can, judge the rest

If a program can decide something, let it. Keep AI's judgement for questions of meaning, such as whether a name says what its story does.

**What shows it:**
- Every rule checked in code declares which kind it is. A **checked** rule reports a violation. A **judged** rule only lists candidates for AI or a person to read.
- There are about 175 rule checks in code, and around 40 are marked for judgement.
- When screens are compared between releases, code finds the pairs whose pixels changed, and AI judges only those.

**In practice:** for each rule, ask "could a program decide this?" If it could only narrow the list, let it do that first.

### 3. Match the mind to the work

Use the least powerful thing that does the job well: code, then a cheaper model, then the strongest model, then a person.

**What shows it:**
- The strategic robot runs on the strongest model, for new designs and work that crosses practices.
- The tactical robot runs on a cheaper one, for research, reviews and mechanical changes.
- The code handles the routine, and people get the decisions that need them.

**In practice:** plan who or what does each step, not just the steps.

### 4. AI proposes, people decide

AI recommends, with its reason. A person settles what the work is for, what is in scope and what is good enough.

**What shows it:**
- Each question in a sketch comes with a recommended answer and why.
- Every fidelity begins by agreeing the scope and waiting for a yes.
- A delivery strategy is suggested and the person chooses.
- The person accepts the screens the next release is compared with, and only they can relax a performance target.

**In practice:** name the decisions AI may not make before the work starts.

### 5. People and AI use the same tools

There is no private route for AI and no separate one for people. Both act through the same operations, so both meet the same rules and leave the same record.

**What shows it:**
- The change log records whether a change came from a page, a chat or a hand edit, and keeps them all in one history.
- Board buttons and chat commands call the same operations.
- The same guidance is installed for Claude, Cursor, VS Code and Kilo.

**In practice:** when you add a button for people, give AI the same operation, and the other way round.

---

## What we work on

### 6. Change the model, not the text

A story map is stories, not lines of markdown. Changes are made to the thing itself, such as *add a scenario* or *move this class*, and the files follow.

**What shows it:**
- Stories, steps, classes, screens and controls each have their own operations: add, rename, move, link, remove.
- An edit is checked before it is written, so one that would break the model is refused.
- Many edits can go in one batch, with each file written once at the end.

**In practice:** give AI operations in the language of the work. "Rename this story" is safer than "edit this file".

### 7. Everything has an address and a link

Each story, step, class and screen has a path that identifies it, and connections between them are written down. Nothing is joined because two names look alike.

**What shows it:**
- A step links to the operation it calls, an example to the concept it shows, and a story to the screens it appears on.
- A comment on a board carries the path of what it is about, so it reaches the right thing even after the wording changes.

**In practice:** this is what makes "what does this affect?" a question with an answer.

### 8. One model, many views

Text, diagrams, whiteboards, clickable screens and code are views of the same model. People choose the form that suits them without creating a second version of the truth.

**What shows it:**
- `render` converts between formats. Drawings are made from the source, which stays the authority.
- The explorer, the board and the story canvas show the same work from different sides.
- A drawing can be changed by a person, and alignment finds where formats disagree and asks for a decision where code cannot settle it.

**In practice:** a picture is how a person checks AI's understanding. Show the shape first, and the detail when asked.

### 9. Work out the context, don't remember it

What AI needs to know for a change is worked out from the links, not recalled by a person or guessed by AI.

**What shows it:**
- Given what the work will change, `session.work_out_areas` follows the links to find what it affects and what it depends on.
- Generating and validating then stay within those areas.
- Source documents are split into passages kept word for word, so AI searches the original and not a summary.

**In practice:** better context means the right part of the map, not a bigger prompt.

---

## How we work

### 10. One grammar for all work

A command is an action, a lens and a depth: *sketch* the *stories* at *scenarios*; *validate* the *domain model*. Learn each part once and combine them.

**What shows it:**
- The same actions run on every practice.
- Several lenses go in one command.
- Technology patterns are laid over a practice without changing it.

**In practice:** add a lens and every action works on it. Add an action and every lens gets it.

### 11. Think in conversation, then commit

Early work is a discussion with a rough shape on screen. The formal artifact comes after the thinking.

**What shows it:**
- `sketch` draws a shell of names before it asks anything, then takes one theme at a time, three or four questions each.
- `grill` questions an existing plan against what the files say.
- `iterate` has the same conversation inside the real artifact.
- Undecided lines are marked as assumed, so a guess never looks like a decision.

**In practice:** treat a long one-shot prompt as a sign that a conversation was skipped.

### 12. Guidance arrives when it is needed

AI follows a rule best when it sees it at the moment it applies. So rules come with the step, not all at the start.

**What shows it:**
- Each action hands over only the rules of the practice and depth it is working at.
- When `generate` finishes, `validate` hands over the rules again, because AI is now checking and not making.
- Rules apply by file type and folder.

**In practice:** send ten rules that matter now, not six hundred that might.

### 13. Work outlives the chat

A conversation ends, fills up or crashes. The work must not depend on it.

**What shows it:**
- The queue of work is kept by the server, so another chat can pick it up.
- Each piece of work has its own session, branch, log and handoff.
- Lasting facts and decisions are kept in files beside the code.

**In practice:** if the chat vanished now, could someone else carry on? If not, something is kept in the wrong place.

---

## How we trust it

### 14. Evidence, not claims

"Done" is something the tools can show, not something AI says.

**What shows it:**
- A depth of work is complete when its latest validation passes.
- A scenario is proved by a test that runs the same steps, and a screenshot shows what each step looked like.
- A measurement belongs to the commit it was taken on and is never changed afterwards.

**In practice:** ask AI to show you, not to assure you.

### 15. Refuse clearly, and say what to do next

A tool that cannot do something correctly stops and explains. It does not guess, skip or quietly do half.

**What shows it:**
- The code defines several hundred named errors, and many of them say what to do next: "start the next version before generating into it".
- An unclear request is refused, with the choices listed.
- When a tool fails, AI is told to stop and report it, not to work around it.

**In practice:** write errors for AI as you would for a new colleague: what went wrong, and what to try.

### 16. Never lose a person's work

People add things no model holds: a layout, a comment, the body of a function. Generating again must keep them.

**What shows it:**
- Rendering onto existing code adds what is new and keeps the rest. Something no longer in the model stays, under a note that says so.
- Drawings keep the layout people gave them.
- A published design canvas is never overwritten; changes go into a new version.

**In practice:** people will only edit what AI made if they trust it will still be there tomorrow.

### 17. Treat the method as software

Prompts, rules and examples are the source code of how AI behaves. They deserve the same care as any other code.

**What shows it:**
- Guidance has one source and is installed everywhere, never edited in the installed copy.
- Rules have failing and repaired examples that test them.
- Some specs run a real agent to see whether it follows its instructions.
- `repair` finds the cause in the guidance, and `verify_fix` shows the same mistake is now caught.

**In practice:** when AI gets something wrong twice, change the method, not just the answer.

---

## If we only kept five

These five explain most of the design, and they are what makes it different from prompting a chatbot:

1. **AI orchestrates, tools execute.**
2. **Compute what you can, judge the rest.**
3. **Change the model, not the text.**
4. **Think in conversation, then commit.**
5. **Treat the method as software.**

## Where we do not fully live up to them

- **Change the model, not the text (6):** blocking hand edits to model files is optional and off by default, so AI can still edit the text.
- **Compute what you can (2):** the guidance names roughly 600 rules, and about 175 checks exist in code. Some rules will always need judgement, but others are probably waiting for a check.
- **Guidance arrives when it is needed (12):** a hook that repeats the relevant rules straight after each edit is built, but it is switched off.
- **One model, many views (8):** formats are separate files that can drift apart, so alignment has to be run.

## How this was drawn up

I read the guidance for every action and practice, the notes for the main framework modules, and selected code: how operations are published, how rules are decided, how edits are logged, how rendering saves, what the code refuses and how robots are defined. I did not read every file. Counts are approximate and were taken from the code on 2026-12-15. The principle names, the grouping and the choice of five are my judgement.
