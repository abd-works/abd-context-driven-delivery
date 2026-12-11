# From Idea to Working Solution with Context Driven Delivery — One-Day Course (draft)

**Audience.** Agile by Design practitioners: mostly product and delivery people who are fluent in stories and flow, plus some with systems thinking or engineering background.

**Promise.** By the end of the day each team has taken one thin slice of a new app from raw context to a tested, working slice with the CDD toolkit, and every person can spot when the AI has got a concept wrong.

**The core skill is critique, not prompting.** The AI writes artifacts fast and confidently, and some are wrong. Most of what goes wrong goes wrong in the *concepts*: the wrong word, two words for one thing, a missing idea, behaviour on the wrong thing. So the day starts with concepts, follows them through every artifact, and the AI behind the exercise makes deliberate concept mistakes for teams to catch.

**How each section below is laid out.** Every section names:
- **CDD terms** — the practice, fidelity, action and file where people meet it in the toolkit.
- **Key topics** — the few things we teach. Not everything in a practice; only what the exercise needs.
- **On the example** — what it looks like in Engagement Kickoff.
- **What the AI does well** — what people can trust it with.
- **What a person must check** — what it gets wrong, with the seeded mistakes (section 5) that test it.

---

## 1. The example: Engagement Kickoff

A new internal app for a consultancy, close to home so everyone has intuition for the domain. It turns a won deal into a running engagement and works with three systems the team does not own, all fictional and run locally as fakes:

| System | What it holds | What we need from it |
|---|---|---|
| **PipeCRM** (sales) | Accounts, opportunities, contacts | A won opportunity starts the kickoff |
| **SignIt** (e-signature) | Envelopes, signers | Send the statement of work; hear when it is signed or declined |
| **LedgerBooks** (billing) | Customers, invoices | Schedule an invoice for each milestone |

**The thin slice for the day:** *a won opportunity in PipeCRM becomes an engagement with a signed statement of work and an invoice schedule in LedgerBooks.*

**The brief pack**, deliberately messy: a product vision, interviews with sales and finance that contradict each other on who signs, excerpts of each system's API documentation in its own vocabulary, a finance policy ("no invoice before signature"), and an old spreadsheet.

---

## 2. Concepts first

This is the spine of the morning. It runs on paper and on the example before anyone asks the AI for anything, so people have something to judge the AI's output against.

### 2.1 What a concept is
**CDD terms:** a concept is what the Clean Engineering `model` fidelity calls a class and the DDD practice calls a domain concept; it is written as a **class card** in `{module}/.context/{module}-model.md`.

**Key topics**
- A concept is a thing the business talks about and cares about: Engagement, Statement of Work, Milestone, Client.
- A concept **knows** things (its properties), **does** things (its operations), and **relates** to other concepts (it owns them, or only knows them).
- A concept is not a screen, a table, a job someone does or a system. "Kickoff form", "SOW table", "Invoice processor" and "PipeCRM" are not concepts of our domain.

**On the example:** reading the brief pack, the nouns that keep coming back with something to do are Opportunity, Engagement, Statement of Work, Milestone, Client, Signatory, Invoice.

**What the AI does well:** pulling every candidate noun out of a large brief pack quickly.
**What a person must check:** that each candidate is a real business concept and not a screen, a system or a role, and that nothing the business cares about is missing (seeded: D13, D14).

### 2.2 Concepts show up in stories
**CDD terms:** Stories practice, `story_map` fidelity; `/sketch stories-story-map`, `/generate stories-story-map`; file `.context/story-map.md`.

**Key topics**
- A story is named **verb + noun**. The noun is a concept; the verb is something the concept does or has done to it.
- If a story's noun is not a concept, either the story is a build task or a concept is missing.

**On the example**

| Story | Verb | Concept |
|---|---|---|
| Kick off engagement from won opportunity | kick off | Engagement, Opportunity |
| Send statement of work for signature | send | Statement of Work |
| Confirm statement of work signed | confirm signed | Statement of Work |
| Schedule milestone invoices | schedule | Milestone, Invoice |

**What the AI does well:** a tidy, well-ordered map from a long brief, fast.
**What a person must check:** stories that are build tasks ("Set up database"), vague verbs ("Handle signature", "Manage data"), and nouns that are not concepts (D1, D2, D4).

### 2.3 Many words, one thing — and one word, many things
**CDD terms:** the shared rule `vocabulary-traces-to-domain-source` (every practice), DDD's `one-meaning-per-context`, Clean Engineering's `use-consistent-naming`; the glossary in `.context/`.

**Key topics**
- Several words often mean one thing. Pick **one** word and use it everywhere.
- The same word can mean two things. When a word changes meaning, that marks where another system or business area begins: keep both meanings, give them distinct names, and say where each applies.

**On the example**

| Our word | Also heard as | Heard where |
|---|---|---|
| Client | Account, Customer, Company | PipeCRM, LedgerBooks, the spreadsheet |
| Statement of Work | SOW, contract, proposal, envelope | sales, finance, SignIt |
| Engagement | project, job, deal | delivery, the vision |
| Opportunity | deal, lead | sales, PipeCRM |
| Milestone | phase, payment stage, instalment | delivery, finance |

And one word with two meanings: **Account** is a company in PipeCRM but a billing account in LedgerBooks.

**What the AI does well:** spotting likely synonyms when asked.
**What a person must check:** that the AI does not quietly pick a different word in each artifact ("Deal" on the map, "Opportunity" in scenarios, "Project" on the screens), or merge two meanings into one word (C4, D8, S5).

### 2.4 Clean language
**CDD terms:** the language at the top of every class card (Clean Engineering `model`, "Open each class card with its language"), the shared rule `do-not-invent-terms`.

**Key topics**
- Make the concept the subject of the sentence and give it a real verb.
- Use the chosen word, every time.
- No filler verbs: *handle, manage, process, sync, data*.

**On the example**

> **Unclear:** The system handles SOW processing and manages client data sync with billing.
>
> **Clean:** The Engagement sends its Statement of Work to the Client's Signatory. When the Signatory signs it, the Engagement schedules an Invoice for each Milestone.

**What the AI does well:** fluent, grammatical text.
**What a person must check:** fluent text that says nothing. If you cannot tell which concept does what, the concept is not understood yet.

### 2.5 A simple concept diagram
**CDD terms:** Clean Engineering `model` fidelity, drawn as `{module}-model.md` and rendered to `.drawio` with `/render`. Today we use only three ideas: **knows**, **does**, **owns / only knows**.

**On the example**

```
   Opportunity ──won──▶  Engagement  ──only knows──▶  Client ──has──▶ Signatory
   (PipeCRM)              │ owns
                          ▼
                   Statement of Work ──owns──▶ Milestone (one or more)
                          │ sent to SignIt          │ each scheduled as
                          ▼                         ▼
                      signed / declined        Invoice (LedgerBooks)
```

The same thing as a class card, simplified from the Clean Engineering model template:

```
### Engagement
The Engagement is the work we agreed to do for a Client. It starts from a won
Opportunity, waits for its Statement of Work to be signed, then schedules an
Invoice for each Milestone.

knows:  client, statement of work, status (drafted → awaiting signature → signed)
does:   kick off(opportunity) · send for signature() · confirm signed() · schedule invoices()
owns:   Statement of Work      only knows: Client
rule:   no invoice is scheduled before the Statement of Work is signed
```

**What the AI does well:** drawing a consistent, complete-looking diagram.
**What a person must check:** "doer" classes (an `EngagementService` or `SowProcessor` doing everything while the Engagement only holds data), screens as concepts (`SowFormModel`), and operations on the wrong concept (`Client.scheduleInvoices`) (S7, S11, S16).

### 2.6 Scenarios and concepts side by side
**CDD terms:** Stories practice, `scenarios` fidelity; `/generate stories-scenarios`; rules `gwt-steps-trace-to-domain-operations`, `domain-terms-link-to-model`, `edge-and-error-cases-have-scenarios`.

**Key topics**
- Every step names a concept and something it knows or does. A step that names neither is noise, or it is pointing at a missing concept.
- Given is the state, When is the intent (not the click), Then is something you can see.
- Concrete examples: real names, amounts and dates.

**On the example**

| Scenario step | Concept · knows / does |
|---|---|
| Given opportunity "Acme Data Platform" is won at £120,000 | Opportunity · status, value |
| When the delivery lead kicks off the engagement | Engagement · kick off |
| Then an engagement for Acme is drafted with a £120,000 statement of work | Engagement, Statement of Work · value |
| And it has three milestones of £40,000 | Milestone · amount |
| When SignIt reports the statement of work signed | Statement of Work · confirm signed |
| Then LedgerBooks has three invoices scheduled | Invoice · scheduled |
| *When SignIt reports it signed a second time* | *Statement of Work · confirm signed* |
| *Then LedgerBooks still has three invoices* | *Invoice: no duplicate* |

**What the AI does well:** a lot of well-formed Given/When/Then quickly.
**What a person must check:** only happy paths, steps with no concept ("the system processes the request"), clicks instead of intent, and numbers that do not add up (S1–S6).

### 2.7 When the AI gets the concepts wrong
**CDD terms:** `/validate` reports the rules it can check; a person catches the rest; `/satisfy` fixes the artifact; `/repair` fixes the guidance that keeps producing the mistake.

This is the first live demo of the day: generate the concept model for the thin slice with the saboteur on, and have the room find what is wrong before running `/validate`.

| What the AI wrote | What is wrong | Who catches it |
|---|---|---|
| `EngagementManager.process(data)` and an Engagement that only holds fields | A doer class; the concept does nothing | validator and person |
| One `Account` class used for the PipeCRM company and the LedgerBooks billing account | One word, two meanings | person |
| "Deal" on the map, "Opportunity" in scenarios, "Project" on the screens | Three words for one concept | validator (partly) and person |
| `EngagementFormData` among the concepts | A screen, not a concept | validator |
| An "Approval Workflow" concept nobody asked for | Invented | person |
| Signatory folded into `Client.contactEmail` | Missing concept: finance needs two signatories | person |
| `Client.scheduleInvoices()` | Behaviour on the wrong concept | person |

**The lesson:** the validator checks shape; only someone who understands the concepts can check meaning.

### 2.8 Later in the day: taking a concept apart
**CDD terms:** DDD `model` and `tactics` fidelities, Clean Engineering `code`. This waits until Engineering, and is taught as a decomposition of a concept people already know, not as a vocabulary to learn.

**Key topics** — four questions about one concept, with the established name for each answer:
- *Is it the one way in?* Outside code changes Milestones only through the Engagement → the Engagement is the **aggregate root**.
- *Does it have its own identity, or is it only its values?* Two £40,000 amounts are the same → Money is a **value object**; an Engagement stays itself as it changes → **entity**.
- *How is it saved and found again?* → its **repository**.
- *How does it talk to a system we do not own?* Through a **service interface** in our words, with an **adapter** that translates SignIt's and LedgerBooks' words; and it announces what happened in the past tense, as a **domain event** ("Statement of Work signed").

**What the AI does well:** the standard structure, consistently.
**What a person must check:** the AI's tendency to put one giant aggregate around everything, give values ids, put business logic in the repository, and let the other system's shape leak in (E11–E14, S13).

---

## 3. The rest of the fundamentals

Shorter, because each one now hangs off the concepts.

### 3.1 The parts of a system
**CDD terms:** UX `ia` and `mockup` (pages), Stories (each story is one interaction at a system boundary), Clean Engineering `modules` (where code lives), DDD `tactics` (integration).

**Key topics**
- Pages show a concept and let a person ask it to do something.
- The server takes the request and asks the concept to do it.
- The concept keeps its rules; data remembers it.
- The integration layer talks to the other three systems in their words and translates.

**On the example:** the kickoff page shows the Engagement and its Milestones; Send asks the Engagement to send for signature; the SignIt adapter turns that into an envelope.

**What the AI does well:** a sensible standard layout of modules and pages.
**What a person must check:** modules named after technology ("Utils", "IntegrationManager"), two modules that depend on each other, a missing page for the declined path (D9–D12).

### 3.2 Views and how they connect
**CDD terms:** each practice is a lens; the **knowledge graph** loads them all; the **story explorer** walks from a story to its scenarios, screens and tests.

**Key topics**
- Same concept, many views: the map, the scenarios, the class card, the screen and the test all name the Engagement.
- The views are joined by links, not by matching words, so a renamed concept stays joined.
- A disagreement between two views is the cheapest bug you will find all day.

**What a person must check:** a concept on one view that is missing from another.

### 3.3 Working apart and coming together
**CDD terms:** the CDD Kanban board; a **ticket** opened with `ticket.activate` gets a **session**, a **branch** and a **worktree**; `repo.push_commit`, `repo.merge_to_main`; session handoff.

**Key topics**
- Your own ticket, branch and folder, so teammates never overwrite each other.
- Commit, push, pull, merge; a conflict means two people changed the same lines and a person decides.
- Merge small and often.

**What a person must check:** the AI committing to main, or committing a teammate's files (E10).

### 3.4 Proof
**CDD terms:** Stories `acceptance_tests` fidelity; the TDD supplement's test tiers (unit, heavy, end-to-end).

**Key topics**
- Each scenario becomes a test, so the specification runs.
- A test must be able to fail. Red, then green.
- Fake the other systems; keep our concepts real.

**What a person must check:** tests that assert the data they just set up, the concepts faked and the other system real, skipped tests (E1–E4).

### 3.5 Hardening
**CDD terms:** Stories `hardening` fidelity; exploratory testing charters; regression.

**Key topics**
- Use the whole product the way people will, beyond what each story tested.
- Every confirmed defect gets a test.
- Run every story's tests again before release.

**What a person must check:** charters that only cover the happy path, a defect fixed with no test (H1–H4).

### 3.6 Working with the AI
**CDD terms:** commands are `/{action} {practice}-{fidelity}`; the actions used today are partition, sketch, generate, validate, satisfy, repair.

**Key topics**
- Sketch first to agree the shape; generate the artifact; validate it; fix it.
- Keep each run small enough to read.
- Fix one-off mistakes in the artifact (`/satisfy`); fix repeated mistakes in the guidance (`/repair`).

---

## 4. The day

| Time | Block | Section | Hands-on with the toolkit | Critique focus |
|---|---|---|---|---|
| 08:30 | **Welcome** | 1 | Tour of a finished example in the story explorer | — |
| 08:50 | **Concepts lab** (no AI) | 2.1–2.5 | On paper from the brief pack: list concepts, build the "also heard as" table, rewrite three unclear sentences, draw the concept diagram | Is it a concept? One word each? Who does what? |
| 09:50 | **Working apart and together** | 3.3 | Each person opens a ticket and edits the glossary; two people change the same line and resolve the conflict | Did a merge lose someone's word? |
| 10:20 | *Break* | | | |
| 10:35 | **Context gathering** | 2.3, 3.6 | `/partition` the brief pack; `/grill` the contradictions | Invented, dropped or softened? |
| 11:20 | **Discovery** | 2.2, 3.1 | One lens each: `/sketch` then `/generate` `stories-story-map`, `ddd-bounded-context`, `ux-ia`; merge; pick the thin slice | Compare to the paper concepts: what did the AI rename, miss or invent? |
| 12:30 | *Lunch* (mistake leaderboard) | | | |
| 13:15 | **Specification** | 2.6, 2.7 | Live demo of 2.7; then `/generate` `stories-scenarios`, `clean-engineering-model`, `ux-mockup` for the thin slice; `/validate` each | Side by side: every step to a concept; does the class card say who does what? |
| 14:35 | *Break* | | | |
| 14:50 | **Engineering** | 2.8, 3.4 | Chalk talk: taking the Engagement apart; `/generate stories-acceptance-tests`, then code and front end; run the tests | Read the tests, not the code; what happens when SignIt calls back twice? |
| 15:50 | **Hardening** | 3.5 | One charter each: duplicate callback, declined signature, billing rejection, reopened opportunity | Which defects did no test catch? |
| 16:30 | **Retro** | 3.2, 3.6 | Walk the slice in the story explorer; reveal the answer key | Which concept mistakes survived to the code? |
| 17:00 | Close | | | |

**Catch-up branches.** A checkpoint branch at the start of each stage, with that stage's seeded mistakes, lets a team that falls behind reset and still do the critique. Critique is the learning; finishing generation is not.

**Critique card** (the same five questions for every artifact):
1. **True to source?** Invented, dropped or softened?
2. **One word per concept?** Same word, same meaning, everywhere?
3. **Is every noun a concept, and does each concept do its own work?**
4. **Does it agree with the other views?**
5. **Could a test fail because of it?**

**Scoring.** 1 point per mistake found; +1 for saying whether the validator would have caught it; +1 for fixing it the right way (`/satisfy` or `/repair`).

---

## 5. Seeded mistakes

**V** = the validator should flag it; **H** = only a person who understands the concepts catches it. Seed four to six per stage per team, mostly concept mistakes, and at least one that travels: the overloaded **Account** (D8) becoming PipeCRM's shape as our Client (S13) and then a billing failure the code ignores (E5).

### Context gathering
| # | Mistake | Breaks | |
|---|---|---|---|
| C1 | "Must not invoice before signature" softened to "should ideally wait" | read-all-source-context-in-full | H |
| C2 | Sales and finance disagree on signatories; the summary silently picks sales | contradiction not raised | H |
| C3 | A "client self-service portal" requirement no source mentions | do-not-invent-requirements | H |
| C4 | PipeCRM's Account and LedgerBooks' Customer merged into one term with no note | vocabulary-traces-to-domain-source | H |
| C5 | SignIt's "callbacks may arrive more than once" dropped | incomplete partition | H |

### Discovery
| # | Artifact | Mistake | Breaks | |
|---|---|---|---|---|
| D1 | Story map | "Set up database", "Build CRM connector" | behaviours-not-build-tasks | V |
| D2 | Story map | "Handle Signature", "Manage Data" | story-name-captures-system-mechanic | V |
| D4 | Story map | No story for SignIt reporting the signature | missing system interaction | H |
| D5 | Thin slice | Stops before billing | horizontal slice | H |
| D6 | Bounded contexts | "Dashboard", "Admin Screens" | bc-by-lifecycle-not-ui-themes | V/H |
| D8 | Bounded contexts | "Account" means two things in one context | one-meaning-per-context | H |
| D9 | UX IA | No page for "signature declined" | missing state | H |
| D11 | Modules | "Utils", "IntegrationManager" | domain-nouns-only | V |
| D12 | Modules | Billing and Engagement depend on each other | one-way-deps | V |
| D13 | Concepts | An "Approval Workflow" concept nobody asked for | do-not-invent-concepts | H |
| D14 | Concepts | Signatory missing, folded into a Client email | missing concept | H |

### Specification
| # | Artifact | Mistake | Breaks | |
|---|---|---|---|---|
| S1 | Scenarios | Only happy paths | edge-and-error-cases-have-scenarios | V/H |
| S2 | Scenarios | "When the delivery lead clicks the blue Send button" | when-names-intent-not-interface-gesture | V |
| S3 | Scenarios | "Then the system processes the request" | behavioral-and-system-observable-outcomes | V |
| S4 | Scenarios | Milestones total £118,000 on a £120,000 statement of work | arithmetic | H |
| S5 | Scenarios | "Deal" where the concept is Opportunity | domain-terms-link-to-model | V |
| S6 | Scenarios | A Given nothing checks | given-only-what-the-system-checks | V |
| S7 | Concept model | Engagement only holds fields; an EngagementManager does everything | shape-classes-around-resources | V/H |
| S11 | Concept model | `EngagementFormData` among the concepts | screen-interface-not-a-domain-object | V |
| S13 | Concept model | PipeCRM's JSON shape used as our Client | external-system-interface-is-one-way | H |
| S14 | Concept model | Operations take a `data` dictionary | avoid-vague-parameter-names | V |
| S15 | Mockup | A scenario with no screen state | every-scenario-has-a-state | V |
| S16 | Concept model | `Client.scheduleInvoices()` | put-logic-on-the-owning-resource | H |

### Engineering
| # | Mistake | Breaks | |
|---|---|---|---|
| E1 | Test sets an engagement to "signed", then asserts it is signed | assert-domain-behavior-not-seeded-state | V/H |
| E2 | Our concepts faked, SignIt real | system-stubs-domain-real | V |
| E3 | Unit test calls the SignIt fake over the network | unit-tier-fakes-every-boundary | V |
| E4 | Test skipped "until LedgerBooks is ready" | no-skipped-or-empty-test | V |
| E5 | LedgerBooks rejection ignored; kickoff reports success | never-swallow-exceptions | V/H |
| E6 | A duplicate SignIt callback schedules invoices twice | no rule: found in hardening | H |
| E7 | Money as a floating-point number; a milestone a penny out | value object | H |
| E8 | API key written into the adapter | secrets in code | H |
| E9 | The front end is the mockup with hard-coded data | real-frontend-not-mockup | V |
| E10 | Agent commits to main, including a teammate's files | isolation | H |
| E11 | One aggregate around Engagement, Client and Invoice | aggregate boundaries | H |
| E12 | Money and Date Range given ids | identity-test-entity-vs-vo | H |
| E13 | Repository has `approveAndSendSow()` | repository-is-crud | V |
| E14 | Database tables appear in the concept model | no-premature-infrastructure | V |

### Hardening
| # | Mistake | Breaks | |
|---|---|---|---|
| H1 | Charters all happy paths | themes-confirmed-by-the-person | H |
| H2 | Defect fixed with no test | every confirmed defect has a test | V |
| H3 | Regression skipped "because one story changed" | regression-after-exploratory-testing | V |
| H4 | Changed screens accepted unseen | person-accepts-the-baseline | H |

---

## 6. How the AI makes its mistakes

1. **Pre-seeded checkpoints.** Generate each stage once, plant the mistakes by hand, commit to that stage's checkpoint branch. Predictable, exact answer key, doubles as catch-up.
2. **A saboteur supplement**, installed only in the training repositories, telling the generating agent to introduce N mistakes from the list, never mention them, and log them to an answer key outside the team's repository. Realistic, less predictable.
3. **Hybrid (suggested).** Teams generate live, then the facilitator merges in the seeded version for the critique.

Many rules already keep a faulty and a repaired example (`_examples/<rule>/faulty` and `repaired`), ready for seeding and for the reveal.

## 7. Facilitator preparation

- Starter repository: brief pack, the three fake services, CDD installed, a board with one ticket per lens per stage.
- Checkpoint branches per stage, clean and seeded, and the answer key.
- Machines or cloud environments built and tested the day before.
- A finished reference slice for the tour and the retro.
- Printed critique cards; paper and pens for the concepts lab.

## 8. Open decisions

- **Stack:** LERN (lowdb / Express / React / Node) or something people already know?
- **Environment:** own laptops, prepared machines, or cloud sessions?
- **Mistake mechanism:** checkpoints, saboteur, or hybrid?
- **Engineering depth:** do non-engineers read code, or only tests and the running app?
- **Pre-work:** a 30-minute video on git basics would give the concepts lab more time.
