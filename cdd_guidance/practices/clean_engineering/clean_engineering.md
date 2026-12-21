## Overview

Structure the problem into independent modules with small public interfaces, substantial hidden functionality, and one-way dependencies. Implement those modules with rigorous object-oriented and clean-code practices. When boundaries hold, a change stays inside one module; when they blur, callers depend on internal decisions and must change with them.

## Guidance

Partition first, then type the objects, then implement. Keep the same names in language, modules, model, and code — in prose, diagrams, and source.

## Shared rules

```yaml
alwaysApply: false
globs: "**/*-sketch.md"
```

Use these rules whenever you name a concept, draw a dependency, or write a public seam — in prose, a diagram, or source.

- **`vocabulary-traces-to-source`** — Take every term from the source. The English term and the code name are the same word: *shopping cart* is `ShoppingCart`. When the code says a different word than the domain, every reader keeps a translation in their head, and the two names drift until they mean different things.
- **`do-not-invent-terms`** — Do not invent a second noun or a parallel vocabulary. A second noun for the same thing becomes a second class, and then the same rule has to be written and fixed in both. Never invent a metaphor for something the domain already names, such as rules *owed* and *paid* for the rules not yet run on a node and running them: a word nobody gave means nothing to the next person who reads the code. Write each name in plain language, never the shortest thing that can be written: `RulesNotRun`, `RulesBatchNotYetRun`, not `RulesOwed`, `OwedPayment`. When the domain gives no word for something, propose one and have the person review it before it goes into a module, a model or code.
- **`do-not-invent-parallel-object-models`** — Keep one object model. Follow the nouns and verbs the rest of the graph already uses for that concept. A class that joins types the rest of the graph keeps apart is a second model — a big ball of mud — and every rule then has to be written and fixed in both. When data or behavior already belongs to an object, extend that object and hand callers the object itself: `ticket.session.practices["stories"].fidelities["story_map"].files()`, not `ticket.files(["stories-story-map"])`. A second model is rarely a whole class family; more often it is a small copy beside the owner: a dict holding one field from each member (`fidelity_states`, `violation_counts`), a `*_name` copy of a reference (`column_name`), a helper class that does the owner's job (`TicketFiles`), a bag of a few of the owner's answers (`Workspace`), or a `*Model` / `*Entry` family scraped from live objects. A copy hides that the owner is missing the behavior, so the next caller builds another copy and a fix to the owner never reaches it. **Checking it:** this rule spans modules, and the copy looks fine in the file that holds it. For every property, data field, dict, and helper class the changed code adds, name the class that already owns that data and read it; the rule fails when the owner holds it or should, and the change copies it instead of returning or extending the owner. Count the members of a class that delegates: dozens of members on a class that only reads its collaborators means it is copying them. A second registry is the same copy at the scale of a list: a list, tuple or dict in one file naming {{fewest.classes_registered_twice}} or more of the classes, and at least {{least.share_registered_twice}} of them, that a collection in another file already names, so a class added to one is missing from the other. It runs over the whole code whatever paths a validate is given, because the problem only shows when files are compared. {{decided.do_not_invent_parallel_object_models}}

---

## Language

When asked to express output using language, write the same names, definitions, and rules in a conversational format that we do in modules, model, and code. Shared rules `vocabulary-traces-to-source` and `do-not-invent-terms` apply here.

**Follow the object-oriented thinking in modules and model, then write it in English.** Use a **root** to group terms, then **concept**, **property**, **instance**, and **invariant**. At **model**, add **subtype** (`*is a type of*` / `Child : Parent`). At **modules**, every concept is `### {Name}` with no is-a heading. Express them as short definitions, verb-led behaviour bullets, and italicized domain terms rather than typed class blocks. Keep identity on the concept and move member details onto the members as the model and code deepen. Update the existing prose under `{session}/{module}/` rather than creating a parallel description.

**Put the language where its class is.** At **modules** it is the first lines of each `# {path}` card. At **model** each class's language is the top of its own class card, under its heading and above its members, and in code it is the class's doc comment: a short story told from the class, then one bullet per responsibility, as the model fidelity's Guidance (*Open each class card with its language*) writes it. Never collect it into a `## Language` section above the cards, because a glossary kept apart from the classes drifts from them, and a reader changing a class does not see the words that define it.

**Lead with why a caller would use it.** The opening sentence of a concept, Purpose, or seam term is the job it does for someone — what they get that they did not have before. A decorator, merge, annotation, flag, or storage choice is *how*; it never opens the definition. `@agent_toolset` is not the definition of *AgentToolSet*; the definition is that an ordinary class becomes a set of operations an agent can list, run as Python, or follow as **instructions**. If the first line only says “decorate / merge / mark,” the reader still does not know why they would.

If the user asks for language while generating **modules** or **model**, use this Language section and stop before the fidelity Guidance and Rules.

---

## Fidelities

### modules

```yaml
current: markdown
stage: discovery
default_master: diagram
outputs:
  markdown: "{module}/.context/module-context.md"
  drawio: ".context/modules.drawio"
  claude_artifact: ".context/modules.whiteboard"
example: "model/fixtures/bookshop/ordering-module-context.md"
```

**Diagram format:** `drawio` (modules view with blue boxes, public-interface bullets, and one-way dependency arrows; template `templates/modules.drawio`). **Markdown:** `module-context.md` uses template `templates/modules.md`. Programming-language channels are for **model** and later.

#### Overview

Partition a problem into independently understandable units — name each unit, its public seam, and its one-way dependencies.

Each **module** is a named structural boundary that groups closely related classes — and optionally smaller modules — into a single cohesive unit. Modules can be composed of other modules; a highly complex and nested module can be thought of as a sub-system.

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask what the work is trying to accomplish, in a sentence, so each module can be checked against it.
- Ask which existing modules it affects most, and read their module cards before anything is drawn.
- Ask what is new and what already exists: which jobs an existing module already does, so the map extends that module rather than adding a second one for the same thing.
- Ask which modules are really the same thing under two names, because they share behaviour or state.
- Ask which way the dependencies must run between the modules it touches, and what must not depend on what.

#### Sketch

- Ask what the major subsystems of the solution are, and what a caller is hiring each one to do.
- Ask how users in other parts of the system interact with it, and which states, transitions, and operations are visible to them.
- Ask for the most important concepts exposed by subsystem, and which other part of the solution it depends on.
- Ask when two parts are really the same thing because they share behavior or share state.
- Ask how business / domain concepts will be implemented in the solutopn? what technical buiilding blocks are required to implement domain state, operations, services, UI these form technical modules often required to create a solution
- what dependencies will Technical modules have on 3rd party libraries Apis or products?
- Write the module names and seams from those answers.
- Do not ask the user to draw the dependency arrow.

#### Language

When language sits in `module-context.md`, write it as the first lines under each `# {path}` card and follow `templates/modules.md`. Do not add a `## Language` or `## Modules` section above the cards.

Lead with the job a caller hires it for; then the annotation they type (`@markdown`, `@agent_toolset`). Name the cases they hit (file vs section), not an internal verb (`extract`, `expand`, `invoke`).

**Pass**

- `@markdown` on a property loads prose from a matching document: **file** `{name}.md` beside the class, or **section** `## Name` in `{slug}.md`.

**Fail**

- Keep the prose next to the class; **extract** by label (folder, file, or section).
- `@agent_toolset` merges *AgentToolSet* onto the class.
- Live instance: **operations**, **instructions**, **tools**.

#### Guidance

**Create deep modules.** Group closely related classes around one domain concept. Give each module a narrow public interface with substantial implementation behind it so callers can understand the interface without reading the implementation. Avoid shallow modules that add another call without hiding a decision.

**Do not mint a module per class.** One package per class is the same mistake as one bounded context per aggregate — folder noise without a real seam. When a bounded context (especially a new consolidated view) has only a handful of collaborating types, keep **one module** for the whole context and place the classes inside it. Split into separate modules only when change rate, team ownership, or coupling genuinely diverges; several public classes in one module is normal.

**Arrange dependencies one way.** Code that changes often may depend on code that changes rarely, but the stable module must not import its volatile caller. Break a cycle by moving the genuinely shared concept to a module both sides may depend on. Split a module that attracts unrelated callers along domain lines.

**Make every dependency explicit.** Use direct, visible references rather than globals, configuration magic, side effects, shared mutable state, or convention-based wiring. An implicit dependency is difficult to identify, replace in a test, or change safely.

Document only the **public seam** — why a caller would use it, how to use it, what they must honor, how to extend it, and what it depends on. Write like you are introducing a new concept: succinct, explanatory, job first. **Purpose** is the outcome a caller hires the module for, not that the folder has an empty `__init__.py` or that a decorator merges a class. One name per concept on the seam (prefer the type name — `Ability`, not `Ability, Abilities`). Give each italicized term one meaning across all cards: when this module's class shares its name with another module's class, name the annotation or path the caller types, because a reader of both cards cannot tell which one is meant. Write language for the terms you name. Follow `templates/modules.md` for the `module-context.md` headings and cards. Do not emit scan reports, session notes, or `_private` names.

The seam is what a caller **types** (`@agent_toolset`, `@agent_tool`, `@agent_instructions`, `@mcp`, `@markdown`, `tools(...)`). A runtime name nobody writes (`expand`, `invoke`, `install_to`, `destinations`, `extract`) is an internal — leave it out. Destination is the annotation (`@mcp`, `@skill`, `@hook`), not a property list. `@agent_instructions` *is* the **instructions** the agent follows at the end, not an `expand` call. `@markdown` is a **file** named after the property or a **section** titled after the property — say those two cases; do not say “extract by label.”

Do not inventory names with no job (“Live instance: operations, instructions…”). If you cannot say what a term *is* for a caller, omit it. Do not put **Sources / context** that only lists files inside this module folder — those are the subject, not a source. Cite **Sources / context** only for upstream evidence outside the folder (stories, grill, another module).

Never document internals in module-context. The caller-facing contract is the only thing that should survive into documentation; implementation details live in source code and session notes. If someone needs to read the internals to use the module, the interface is too shallow.

Write each module's card once, in that module's own `.context/module-context.md`; a folder that only groups modules is carded in its parent's card file, and no card is copied into a second file, because two copies drift apart. Write the dependencies the imports actually have, cycles included, and name the cycle rather than the intended direction, because a card that hides a cycle tells the next reader the module can change on its own when it cannot.

**When you correct `module-context.md`.** Every mistake found in that file — this pass or a later one — is a gap in this fidelity. Name the prohibition in modules Guidance or Rules in the **same turn** as the file fix. Do not patch only the artifact.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use Guidance or Module rules below.

Rough module index for a **partition** pass or first cut — module paths, chunk files, seam terms, and thin dependency notes only. Formal one-way graph and full `module-context.md` wait for **modules** generate.

Key rules: `one-way-deps` — dependencies between modules flow one direction only; no cycles (the files and packages inside one module are not judged); `domain-nouns-only` — module names are domain nouns or paths, never action verbs or `*Model`/`*Runtime` suffixes. Use **abd-code-research** (not raw file scraping) when the corpus is code.

**Stop reading this skill when scaffolding.**

#### Rules

```yaml
alwaysApply: false
globs: "**/module-context.md,**/*modules*.drawio,**/*-sketch.md"
```

Whenever you create, alter, or delete object-oriented boundaries and public seams across modules. Follow these rules.

**Form the module**

- `domain-nouns-only` — Name modules after domain concepts or paths, never action verbs or generic `*Model` and `*Runtime` suffixes. A technical container name does not tell callers which business knowledge it owns. {{decided.domain_nouns_only}}
- `named-seam-and-constraint` — Name **Seam (terms)** and **Constraint** (what callers must or must not do). At modules do not require a Public API heading — that member dump is **model**. {{decided.named_seam_and_constraint}}
- `high-cohesion` — Group classes that share one purpose and the same domain concept, or else unrelated work will keep landing in the same module and every feature ends up editing it.
- `no-module-per-class` — A module groups multiple cohesive classes. One folder or package per class is an anti-pattern unless each class is a genuinely independent subsystem. When sketching with DDD, a small bounded context is usually **one module** with several entities inside — not one module per aggregate root. {{decided.no_module_per_class}}
- `single-boundary` — Do not let another module hold, mutate, or duplicate this module’s concept. The two modules will drift, and every rule change has to be found and made in both.

**Shape the seam**

- `deep-module` — Keep a module's interface small against what it hides: at most **{{most.seam_share}}** of a module's methods may be its seam. A module's interface is the methods callers can call; a deep module hides much behind a small interface, and every seam method is a signature you cannot change without editing every caller. A module is a folder that owns `.context/module-context.md`; a folder without one is a package. A module is measured over its whole subtree: its own files, its packages, and the modules nested in it. Each nested module is also measured on its own, over its own subtree. Its **methods** are every operation of its counted classes and every module function of its production files, getters, setters and constructors included. Its **seam methods** are the public methods of its public classes, constructors aside: in Python a name without a leading `_` (a dunder is not public); in a language with a visibility keyword, one not marked `private` and not starting with `#`. A class is public for a module when it leaves the subtree by any of three routes: it is **named** — production code outside the subtree imports it, re-exports it, or reaches it as `module.Class`, each import resolved to the one class definition it names, through the module it is imported from (a Python module path, relative or absolute, a script's relative path, or a generated language adapter `@cdd/...`, which names the Python class it is generated from), following a package's `__init__.py` or a script's `index.ts` that re-exports it; it is **registered** with a framework registry (`PRACTICE_CATALOGUE`, `ACTION_CATALOGUE`, `REGISTERED_PATTERNS`); or it is **published** as a toolset the installer installs (`@agent_toolset`, or a member published as a tool), unless it is `@hosted_only` (its host is the toolset) or `@noDeploy`. An import that names no class of the repository — a standard or third-party module, a function, a constant or type alias, a star import, an import built at run time — makes nothing public. A class named only inside the subtree — package to package, or nested module to parent — or only by specs, is private, and a name starting with `_` is never public. A private record with no behaviour is not counted, and tests, test fixtures, examples (an `examples` or `_examples` folder), and test doubles (`mock_*`, `fake_*`) neither count nor make a class public. The limit is {{most.seam_share}} of the subtree's methods, rounded down; a module with more seam methods fails. A module with fewer than 10 methods is not measured: it cannot hide much behind any interface. Methods are counted where they are declared, so a class whose interface it inherits from another module, such as a practice or a builder deriving from *PracticeGuidance*, adds that interface to the module that declares it. Class exposure is recorded beside the methods as context, a secondary sign of exposed design: the share of a module's classes that are public, and the route that reaches each. It never fails a module on its own. {{decided.deep_module}}
- `abstraction-focus` — Name *what* the module does for callers, not internal steps or storage. A seam named after its implementation has to be renamed, with every caller updated, whenever the implementation changes.
- `language-opens-the-card` — Language is the first lines under `# {path}`. Do not add `## Language` or `## Modules`. A section above the cards splits the words from the module they name.
- `purpose-before-mechanism` — Open each concept, Purpose, and seam term with the job a caller hires it for. A decorator, merge, annotation, or storage choice is how — it never leads. Either say what the caller uses each concept for, or omit them.
- `public-seam-only` — Document only the public seam and dependencies on other modules. The seam is what a caller types (`@agent_instructions`, `tools(...)`). A runtime name nobody writes (`expand`, `invoke`, `install_to`) is an internal — leave it out. Do not document tests, scan reports, or session dumps. Do not put **Sources / context** that only lists files inside the module folder — those are the subject, not a source. Documented internals are misunderstood as public promises, and callers start writing code against them. {{decided.public_seam_only}}
- `use-typed-signatures` — Use typed public signatures. Do not put vanilla `dict`, `Any`, or untyped lists on them — an untyped bag moves every shape error to runtime and leaves the caller guessing which keys are required. {{decided.use_typed_signatures}}
- `general-purpose-surface` — Do not shape the seam for one caller’s UI or workflow. The second caller then either needs a near-duplicate operation or has to reshape its data to look like the first caller’s.
- `temporal-independence` — Leave the module valid after every public operation. Do not require a call order unless you document it, because an undocumented order fails on the first untested path.
- `seam-names-current-code` — Every class, operation, constructor parameter, decorator, and module path a card names exists in the code today; when code is renamed or removed, the card changes in the same pass. A card that cites a removed name sends callers to code that is gone. Name an MCP operation or slash command only when its member carries the annotation that installs it; a `@noDeploy` member is called from Python only, so listing it as `toolset.operation` sends a chat to a tool that was never published. The graph compares each card with its module's code: a seam term written as one class or function name that no class or function in the module's folder or the folders inside it declares, a dependency that names a folder the module's code does not import or that is no folder at all, and a module the code imports that the card's dependencies do not name. A seam term written as a phrase is a concept the card explains, which only a reader can match to the code. It runs over the whole code whatever paths a validate is given, because the problem only shows when files are compared. {{decided.seam_names_current_code}}

**Define dependencies**

- `one-way-deps` — Make dependencies between modules flow in one direction without cycles. A module is a folder that owns `.context/module-context.md`; a folder without one is a package, and packages only organize the inside of the module above them. So an import between two files of one module, between a module and one of its packages, or between two of its packages, is never reported, cycles included: the module changes and is tested as one unit, so a cycle inside it stops nothing from changing on its own. An import from any of its files or packages into another module counts as the module's own, so a cycle between two modules that runs through a package is still reported, naming the two modules. An import inside a function or through `importlib` is still an import, so moving it out of sight does not remove the cycle; move the shared code to the module that owns it. An import under Python's `if TYPE_CHECKING:` names a type for an annotation and never runs, so it is not a dependency. A cycle prevents either module from changing or being tested independently. {{decided.one_way_deps}}
- `depend-toward-stability` — Have a module import only modules that at least as many modules import as import it. How much others rely on a module is counted as the number of modules that import it, read from the import edges the graph records. A module is a folder that owns `.context/module-context.md`; a folder without one is a package, a part of the module above it. Every file in a module's folder and in its packages counts as the module's own, so what any of them imports counts as the module's import. An import of anything outside the module counts as an import of the module that holds it, and so does an import into one of the module's child modules, a folder below it with its own module context; an import between the module's own files and packages does not count. A module many others import that imports one few others import changes whenever that one does, and everything relying on it changes too. The rule compares two modules with each other, so it holds at any size of system. It is judged from the candidates the graph lists, each naming both modules and both counts, because some such imports are deliberate, such as a small helper that seldom changes. {{decided.depend_toward_stability}}
- `extensions-live-with-the-domain` — Domain extensions of a framework belong in the domain module — a nested package under that domain is fine. Do not host them in the base framework package. `GraphEpic` lives with Stories, not in Knowledge Graph; otherwise the framework depends on every practice and cannot stay generic. {{decided.extensions_live_with_the_domain}}
- `low-coupling` — Depend only through other modules’ seams. Keep sibling imports few. Reaching past a seam freezes that module’s internals — it can no longer change them without breaking you. {{decided.low_coupling}}
- `layer-separation` — keep dependent modules at different levels of abstractions. Collapse pass-through modules — a module that only forwards turns every signature change into an edit in three files instead of one. {{decided.layer_separation}}

---
### model

```yaml
current: markdown
stage: specification
default_master: markdown
judged_on: graph
outputs:
  python: ["{module}/", "{module}/{module}.py"]
  typescript: ["{module}/", "{module}/{module}.ts"]
  javascript: ["{module}/", "{module}/{module}.js"]
  markdown: "{module}/.context/{module}-model.md"
  drawio: "{module}/.context/{module}-model.drawio"
  claude_artifact: "{module}/.context/{module}-model.whiteboard"
example: "model/fixtures/bookshop/ordering-model.md"
leaves_out:
  python: "the document's front matter, title and Module line, the module's description, and the groups its classes are filed under with their descriptions. They stay in the model's markdown file"
  typescript: "the document's front matter, title and Module line, the module's description, and the groups its classes are filed under with their descriptions, and the model's spelling of a name or type TypeScript spells its own way, such as customer_id (customerId) and str (string). They stay in the model's markdown file"
  javascript: "the document's front matter, title and Module line, the module's description, and the groups its classes are filed under with their descriptions, the model's spelling of a name JavaScript spells its own way, the type of every property, parameter and return, and the notes written under a property. They stay in the model's markdown file"
```

#### Overview

Design the classes of the code before any body is written: each class's public operations, the state it holds, and how classes relate.

**Other formats:** markdown for a language model and `drawio` through `model/drawio` for a class diagram. The same classes, operations, and relationships must appear in every selected representation.

Design the object model — the classes, what they remember and do, and how they relate.

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask which modules and classes the work changes, and which it only reads.
- Ask what is new and what already exists: classes that already hold this behaviour or state, so it goes on them rather than on a parallel class.
- Ask which stories and scenarios the model must serve.

#### Sketch

- Verify with the user what the major concepts are from a business lens, and how they are currently implemented from a systems perspective.
- Ask what the major subsystems of the solution are, how users in other parts of the system interact with each, which states, transitions, and operations are visible to them, and the most important concepts in each.
- Ask about the valid states, the operations that cause transitions into those states, and the invariants that must stay true in each state.
- Ask who is allowed to act, and what they look at before they act.
- Ask when two things are really the same thing because they share behavior or share state.
- From those answers write what the class remembers, what it does, and whether it owns, collects, or only knows the other thing.
- Do not ask the user to pick class, property, or subtype.

#### Language

**When the user asks for language** rather than full generation at this fidelity, apply the top-level Language section. Do not use Guidance or Rules. **Stop reading this skill when writing language.**

#### Guidance

Analyze the source context to identify the concepts and operations the domain already names. Group concepts with their own identity, state, and behavior into **classes**. Model them **behaviors first and data second**: **properties** are noun phrases describing what an object remembers or derives from the state it already owns, and **operations** are verb phrases describing what it does. A derived property recalculates internally when read but still looks like a field to its caller; it takes no owner or state parameters. An `Order` calculates its own total; a `Cart` checks itself out. Do not invent a `Manager`, `Service`, `Helper`, or `Processor` to perform behavior owned by another object. A Service or Gateway that names a real external system is different: it represents that system's operations rather than holding displaced domain logic.

**Localize behavior to the object that owns the invariant.** Each object accesses its own state and enforces its own rules; do not write objects that manipulate another object's internal state. A route name, the actor in a Story, or the object named in Given does not determine ownership. Ask which object has the state and rule needed to complete the behavior. A customer route may still call `cart.checkout()` when Cart owns checkout; moving that operation to Customer or a `CheckoutManager` separates the rule from its state.

**Give each class one clear, focused responsibility.** When a class accumulates operations spanning different concerns, it reveals missing classes — split by the data each group of operations works with; that split surfaces the concept you had not named yet. Keep the public surface narrow: a few well-named operations that express intent, not a long list of methods covering every concern the system touches. A class that does everything is a class that changes for every feature, and a long seam forces every caller to pick from methods that were not written for their job.

**Open each class card with its language.** Under the class's heading and above its members, and in code as the class's doc comment, write what the class is in English. Generate writes it, validate reads it, and the whiteboard and the story explorer show the card it heads.
- *Shape.* First a story of two or three short paragraphs: what the class is for, how it works at a high level, which classes it works with, and the states it moves through. Then one list, one bullet per responsibility, named in bold (for a Cart: **Lines.**, **Price.**, **Voucher.**, **Steps.**, **Placing the Order.**); behaviour that serves the same responsibility goes in the same bullet. Never write a bullet per property or operation, and list no members: no ids, display strings, labels or flags. The properties and operations follow below.
- *Voice.* Tell every sentence from the class: "The Cart calculates the first bill by…". A sentence that cannot start with this class describes behaviour that belongs to another. Where classes work together, say who does what to whom: "The Cart asks the AppliedVoucher to redeem itself against the plans of its lines." Write plain English, not compressed jargon.
- *Scope.* Only this class's own, significant behaviour, not mechanics such as renumbering, and not where something came from. Name the other class and the request, then stop: the Cart tells the Line it has left the order, and the Line does its own releasing. Say where a value the class calculates goes once it is done with it: the first bill becomes the ProductOrder's up-front payment.
- *Structure.* A group of related members is another class: name it as something this class has and say what it is calculated from ("The Cart has a FamilyDiscount, calculated from how many of its Lines pay"), and tell its details in that class's own story. Reuse a class the model already has rather than inventing one. Be exact about lifecycles: what an object is created from, its starting status, and each way it ends.
- *Invariants.* An invariant is a `//` line under the member it governs, and one no single member governs goes in the card's **Invariants** list. A domain model written after the DDD model template states its rules in the summary instead, each in italics under the responsibility bullet it governs and the class's own at the summary's end, and writes no **Invariants** list (DDD's *State each business rule in the summary*). Under an operation its `//` notes come first and its `->` interaction lines after them, the order every format writes them in, so a model read and written again returns its lines as they were. The language carries none as bold **Invariant:** bullets; `write-interactions` reports them.

**Write each class card under its heading.** In markdown a card's heading names the class in bold with its stereotypes (`### **Cart** <<Aggregate Root>>`), under the heading of the group it belongs to, under the module's. A domain model written after the DDD model template, which extends this one, names the class plainly one level deeper (`## context`, `### aggregate`, `#### Cart <<Aggregate Root>>`), and is read the same. A repository a root's card holds is a `**CartRepository** «Repository»` block below the card's **Invariants**, with its own properties and operations: it is a class of its own, drawn as its own card and written as its own class in code. A card that writes no constructor line is written back without one.

**Gather a class's members by the concept they serve, when it has more than one.** Under `------`, write one section for each concept the class's responsibility bullets name: a `// Lines` line at the start of a line, then that concept's properties and its operations, with no `----` between them (`// Lines`, `+ << composition >> lines: Line[]`, `+ addLine(plan: Plan): Line`). Name each section as its bullet names the responsibility, in title case: each word starts with a capital, except a short word such as `the`, `of`, `a`, `and`, `to` or `in` after the first, which stays small (`// Placing the Order`, not `// Placing the order` or `// Placing The Order`), so every concept line reads alike and a reader can tell a concept from a note. Write each concept once: every format reads `// stock` under `// Stock` as the one concept Stock, written first, so its members gather in one group. Keep the class's own identity first under its own name. A class whose members serve one concept writes no concept line at all, not even its own name: one heading over every member tells a reader nothing. A member that serves none of the concepts goes with the class's identity, above the first concept line; one written after a concept's members, below a `----` or an empty `//`, stays where it is written in every format and is reported, since a reader cannot tell which part of the class it serves. A blank line stands before every concept line, the first one too. A reader sees everything about one concept in one place, rather than its properties in one list and its operations in another; every format keeps the sections, since a drawing, a board and code write a `concept: Lines` comment above the first member of each concept and read it back; in code the comment heads the member below it even with a blank line between them, as a heading comment often stands. A board's card and a drawing's card also keep a blank line between one concept's members and the next concept's comment, so the sections read apart on every card rather than as one unbroken list.

**Find the operations.** Walk the source for the verbs this concept already performs — what a user or system asks it to do. An operation belongs on the class that owns the data it needs. Parameters are only what the object does not already hold; the return is what the caller must observe, not internals — parameters that duplicate state mean callers assemble what the object should already know, and returns that expose internals let callers depend on how you store things. Inside an operation, name **interactions** with other classes — specifically in other modules. Use the existing public seam named in those modules or create new ones that respect module boundaries. Add **invariants** — things that must stay true when the operation runs; an invariant you do not name here is a bug you only find once the body is written. 

**Get typing right.** Write a **property** when variation is data: a `type` field, not a new class. Write a **base class** when two or more types share identity, state, and operations. Write a **subtype** when a variant changes what the thing does, and record only the difference. Anywhere the base is used, the subtype must work in its place. Write an **interface** when multiple implementations share one public contract or when a domain object must describe an external dependency without importing its implementation.

**Make dependencies explicit.** Pass publicly accessible and swappable collaborators through the constructor — never reach for a global. A dependency you cannot see in the constructor cannot be swapped for a test double, and a global hides what the class actually needs to run.

**Name the relationships.** Add kind and cardinality. Choose kind by **ownership** and **identity**. **Write composition** when the owner completely owns the part and the part has no identity outside it — an airplane is composed of its wings, cockpit, and engine; the cockpit has no identity outside the plane. **Write aggregation** when the collector has no meaning without its members, but members keep their own identity — a fleet is an aggregate of planes. **Write association** when both sides are independent — a plane is driven by a pilot; the pilot has complete independence from the plane. The kind you pick here becomes the lifecycle in code — composition deletes the part with the owner, association does not — so the wrong kind means rewriting constructors, delete paths, and every caller that assumed the wrong ownership.

Extend module level **public seam** documentation — what callers invoke, what they must or must not do, and how to extend — plus **dependencies**: every other-module class or operation this module calls. See `@clean-engineering-modules`. Refresh the language for new or updated terms now on the public API. Do not document internal design, private participants, or implementation notes — documented internals read as promises, and callers write against them.

#### Interfaces

Use an interface when the model requires more than one implementation, when a caller must depend on a stable contract owned by another module, or when the domain describes access to an external system. Default to the concrete class when none of these conditions exists. A domain wrapper may name and represent the external type it wraps, but the external-system type must not import the domain wrapper or expose domain types; knowledge points from the domain toward the external contract, not back into the domain.


#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance or Rules below.

Rough class index for a **partition** pass or first cut — under each module of the module index, the classes it holds, each with its stereotype where the source says it and a one-line responsibility. No operations, properties, or interactions yet: those are written when the model is generated.

#### Rules

```yaml
alwaysApply: false
globs: "**/*-model.md,**/*-model.py,**/*example_factory*,**/*-sketch.md"
```

Whenever you create, alter, or delete types and how they relate, or change production code that those types support. Follow these rules.

If this change will not stay here, follow `practices/clean-engineering/clean-engineering-modules.mdc`.

**Shape classes**
- `model-modules-follow-the-partition` — Use the module names and boundaries established by the partition artifact as the model's top-level modules. Change the partition before moving a model boundary, because otherwise the two artifacts describe different designs.
- `class-not-property-instance-or-subtype` — Before you write a new class, check property, instance, then subtype. Write a class only when none of those three fit. Multi-step work inside one operation usually belongs in private fields on the class that owns the operation, not in another class. Every new class is another type to construct, pass around, and keep in step with the rest; a property or subtype reuses one that already works.
- `keep-classes-single-responsibility` — Give each class one reason to change. {{decided.keep_classes_single_responsibility}}
- `gather-members-by-concept` — Gather a class's members under one `// Lines` line for each concept its responsibility bullets name, when it has more than one, and name each concept as its bullet names the responsibility, in title case with its short words small (`Placing the Order`), once. Write no concept line for a class whose members serve one concept: one heading over every member tells a reader nothing. Put at least one member under every concept line, since an empty heading promises a part of the class that is not there. The members written before the first concept are the class's identity and serve none; put no member after a concept's members under a `----` or an empty `//`, since a reader cannot tell which part of the class it serves. Every format reads two concept lines whose names differ only in case as one concept, so a reader looking for one part of the class finds it in one place. The graph reports a class with exactly one concept, a concept that groups no member, a concept written in a second spelling, a concept name not in title case, and a member written outside every group after a concept, and lists, for a judge, a concept whose name is none of its class's responsibility bullets. {{decided.gather_members_by_concept}}
- `write-members-under-the-divider` — Write a class card's members below its `------`: above it a card writes only the class's language and its constructor, the signature named after the class (`+ Cart(customer: Customer)`), and every property and operation, a factory such as `+ {static} load(id: str): Cart` included, stands below it, the operations under a `----`. A member line written above `------`, as on a card that writes no `------`, is read as no member, so no format, drawing or code shows it and nothing tells the reader it is gone. The graph reports each class whose card writes one, naming the lines. {{decided.write_members_under_the_divider}}
- `shape-classes-around-resources` — Model a class around the concept that owns the state and the rule, not a doer, handler, or service that acts on a data bag. A Payment has transactions, a source, and a destination, and it moves the money; it is not a `PaymentService` that takes a `PaymentData` object. A service-plus-bag pair splits the rule from its memory, so every change has to be found in two types and the bag cannot enforce anything. Two resources may collaborate — a model that loads a Module is not a service-plus-bag split. {{decided.shape_classes_around_resources}}
- `put-logic-on-the-owning-resource` — Put logic on the object that owns the invariant. Do not infer ownership from a route name, Story actor, or Given subject: `client.accounts[id].transactions.last.validate()`, not `client.validateLastTransactionForPrimaryAccount()`. Logic placed away from its state gives two objects authority to change the same rule. A class that builds another on each call from strings or dicts, or looks it up by name, is the usual sign: the two are not independent, so the class should own the other as a part it builds once and keeps (composition), or hold one it is handed (association), and the data the strings carried belongs on that object. A class handed the other, holding it, or building it once in its constructor already has that relationship. It runs over the whole code whatever paths a validate is given, because the problem only shows when files are compared. {{decided.put_logic_on_the_owning_resource}}
- `hide-inner-details` — Expose behavior through named operations. Do not let callers see how the class stores or arranges its data — once they read the storage directly it becomes a public contract you cannot change. Private fields on the same class hide implementation; you do not need a second class for that. {{decided.hide_inner_details}}
- `use-property-not-accessor` — Use a named property for stored or derived state. A derived property recalculates from state and collaborators the object already holds, takes no owner or state parameters, and looks like a field to callers through the language's property mechanism. Use an operation only when behavior coordinates several values, collaborators, or lifecycle steps and cannot be represented truthfully as a property. Callers should not need `getX`, `setX`, or storage knowledge. Read-only to callers can mean return a copy or immutable view from a property — it does not require a frozen class or a second type to hold build steps. {{decided.use_property_not_accessor}}
- `prefer-class-operations` — Put factory, lifecycle, and helpers used from one class on that class. Do not export them as module-level functions — a free function holds no state, so it takes the object as a parameter and reaches into it to do the work. A file of hanging functions is the same miss: those operations belong on a type, not on the package. {{decided.prefer_class_operations}}
- `use-explicit-dependencies` — Pass every collaborator through the constructor. Do not reach for a global or construct a collaborator inside construction. A collaborator the class fetches or builds itself cannot be swapped, so the class can only ever run against that one implementation. A part the class builds once from nothing outside itself and keeps, such as an index of its own nodes, is not a collaborator: nothing a caller could hand it differs from it. A repository, service, client, file, or other external system is, and always comes in through the constructor. {{decided.use_explicit_dependencies}}
- `external-system-interface-is-one-way` — Let a domain wrapper or collaborator depend on the named external-system contract. Keep the external type independent of domain wrappers and domain types, because a reverse dependency makes the external boundary depend on one caller's model.


**Define operations**
- `keep-operations-single-responsibility` — Give each operation one job. Separate orchestration, from calculation, calculation from I/O and mutation, etc. When an operation does two things, split it or find the missing class. Two jobs mean two reasons to change, often pulling in opposite directions — every change to one can tangle with the other, so the operation breaks for twice as many reasons and stays brittle. {{decided.keep_operations_single_responsibility}}
- `limit-operation-parameters` — Have callers pass intent, not setup. A parameter that carries state the object already holds fails `hold-state-on-the-object-not-in-parameters` even when the count is small. Prefer 0-{{shipped_limit.parameters_taken}} parameters for domain operations (`self` not counted), unless the project's `.context/config.json` sets another limit for `parameters_taken` in its `code_measures`; when several values form one domain concept, promote them to an object. Count each value a caller supplies: a packed tuple, `*args`, or `**kwargs` that carries four values counts as four parameters, because packing them hides the same setup instead of removing it. An external-system operation may accept the explicit record or fields required by its verified contract when combining them would hide that contract. Express's error handler is one: Express knows it only by its four parameters (failure, request, response, next), so it takes all four. Creation and mapping factories are exempt (`create`, `fromFields`, `fromXxx`, `from_*`, `load` / `loadXxx`, `fromRequest`) — they may take a record or the full field set needed to construct the object. An operation published as an MCP tool (`@mcp` or `@agent_tool` in Python) is exempt too, because its parameters are the tool's published argument schema, which its callers fill by name. {{decided.limit_operation_parameters}}
- `hold-state-on-the-object-not-in-parameters` — Keep what an object knows on the object, and let its operations read it there. A session holds its practices, a practice holds its fidelities and its current fidelity, a fidelity holds its actions and the format it last used, and an action is made for its session: `session.practices.stories.fidelities.story_map.actions.generate(format="drawio")`, not `Generate.commands_for(session, fidelities, formats)`. A value the caller supplies once, such as a format, is saved on the object that owns it, so the next operation on that object reads it instead of being handed it again. The rule fails when an operation takes, as a parameter, state its own object holds or should hold: the same argument handed down through several layers; a session, guidance, or ticket passed to every call on an object made for it; a name or slug passed so the receiver can look up an object the caller already holds; state written into a string (`session=...`) and parsed back; or a field set on a shared object for one call and restored afterwards. Every layer that passes the value is another place to pass the wrong one, and a call started from inside another, which nobody hands the value to, falls back to a global such as the current session and acts on the wrong object. The graph lists an operation that hands a parameter on, unchanged, to {{fewest.classes_handed_to}} or more other classes in turn, and a class with {{fewest.operations_taking_one_parameter}} or more operations that every one takes the same parameter. It runs over the whole code whatever paths a validate is given, because the problem only shows when files are compared. {{decided.hold_state_on_the_object_not_in_parameters}}
- `avoid-vague-parameter-names` — Do not name parameters `data`, `options`, `info`, or other placeholders that could mean anything. A vague name hides what the caller must supply and what the operation does with it. A parameter whose type names it, such as `payload: HookPayload`, already says which one it is. {{decided.avoid_vague_parameter_names}}
- `errors-out-of-existence` — Tell three cases apart, because each has a different right answer. **Nothing is there** (an empty cart, a search with no matches, a missing optional field): answer an empty result or do nothing, because raising puts a `try` at every call site for something that is not a failure. **What is there cannot be read or has the wrong shape** (a settings file that will not parse, a saved record with a field of the wrong type): refuse with a failure that names the file or record, and never read it as empty, because the caller then writes over what it could not read; `refuse-unreadable-input` checks this. **The call cannot do what was asked** (a commit asked for with no paths to commit, a move to a column the board does not have): refuse with a failure the program declares and names (`CommitPathsRequiredError`), which `domain-exception-carries-context` then asks to carry the rejected value, and never answer success, because the caller goes on as if the work was done. {{decided.errors_out_of_existence}}
- `refuse-unreadable-input` — When a read catches a failure to parse or decode what it read (`json.JSONDecodeError`, `UnicodeDecodeError`, a `ValueError` around `json.loads`, a `catch` around `JSON.parse`), raise a failure that names the file or record. Do not answer `{}`, `[]`, `""` or `None` from that catch: the caller cannot tell the empty value from a file with nothing in it, so the next save replaces the file nobody could read. A file that is not there is the first case of `errors-out-of-existence`, and may answer empty. Source code that does not parse is not stored data: a code reader may skip it, since `source-parses` reports the file. {{decided.refuse_unreadable_input}}
- `state-change-returns-record-or-named-failure` — When an operation coordinates a state change that cannot be one property assignment, return the resulting record or a failure named after the rejected rule. Decide at code fidelity whether that failure is a result type or domain exception, because callers need one explicit outcome contract. {{decided.state_change_returns_record_or_named_failure}}
- `domain-exception-carries-context` — Use a typed exception for a broken aggregate or repository operation. One exception type may cover that aggregate's operations when it carries the failed operation, the domain object or input already in hand, the user-facing message, and the underlying cause; do not return bare strings or untyped error objects because callers cannot handle them safely.. {{decided.domain_exception_carries_context}}
- `limit-comments` — write comment in operations and properties only when the signature cannot say a constraint or explain why the code behaves the way it does. Do not narrate a line that already names what it does. {{decided.limit_comments}}

**Invariants, interactions, and comments**

- `write-invariants` — Name a rule the object itself must keep true whenever it acts — a must, never, always, before, or after about its own state. Write one a caller can break by using the object wrong. Do not restate a type, a name, or a single operation’s happy path.
- `write-interactions` — Collaborate when this object cannot finish its job from its own state — another object owns the data or the next act. Ask that object to do the work so each keeps its own invariants; do not reach into its internals or steal its job. Ask through a named public operation on a collaborator you hold or are given. Do not point at a type, and do not invent a third object to mediate a conversation two objects can have. {{decided.write_interactions}}
- `no-redundant-relationship-paths` — Before you add an association, walk the paths already in the cluster. Each real participant gets one canonical link — not parallel wires through types that collapse to the same thing (`Client` and `ClientIdentity`, or `OfferChannel` on **Offer** and again on an event the offer just emitted). In-process payloads reach a participant through the aggregate that owns the act; outbound events carry the identity or routing fact downstream systems need, not a duplicate of context the publisher already holds.

**Names and reuse**

- `use-intention-revealing-names` — Name each class, property, operation, and parameter so it answers why it exists. Do not abbreviate. {{decided.use_intention_revealing_names}}
- `use-consistent-naming` — Use one word per concept. Pick one verb and use it everywhere (`fetch_`, not a mix of `fetch_`, `get_`, and `retrieve_`). Two words for one concept is how the same logic gets written twice — nobody searching for `fetch_` finds the `retrieve_` that already does the job. The graph lists a class whose operations mix two naming styles, and operations of different classes that name the same target with different verbs for getting it (`get_order` and `fetch_order`). It runs over the whole code whatever paths a validate is given, because the problem only shows when files are compared. {{decided.use_consistent_naming}}
- `eliminate-duplication` — Give repeated logic one canonical function. Every copy is another place the fix has to be repeated, and the copy you miss is the bug. A body copied word for word, or nearly, is a violation. The graph also lists, as one group and as a candidate for a judge, the operations in different files whose bodies are the same statements once the names each gives its own values are set aside, when they hold {{fewest.shared_statements}} or more statements: a copy whose author renamed every local is still a second place the same fix has to go, while two such bodies can still be two behaviours that will change apart, so a reading decides; shorter bodies, such as getters, read alike without being one behaviour. It runs over the whole code whatever paths a validate is given, because a copy only shows when files are compared. {{decided.eliminate_duplication}}
- `one-canonical-model-document` — Keep all modules for one model artifact in one canonical model document. Link diagrams and code to it rather than restating its classes in another design document, because parallel models become inconsistent.

**Used and connected**

Each of these asks how the classes of the model and the files of the code use one another, so validate runs it over the whole working copy whatever paths it is given, and reports what it finds outside them, marked. It judges a class at the model fidelity as it judges one at the code fidelity, whatever format each is written in, since a class the model draws that nothing uses or holds is as much a design to fix as code nobody calls. Use is an edge between two classes (one extends, holds, is handed, creates, calls or reads the other), a call into a member from another class or from a module's function, or a way the project reaches code besides calls and imports, which its `.context/config.json` names under `code_reach`: publishing decorators, registries, base classes a framework finds subclasses by, entry points, naming conventions, generated adapters, and instruction files, such as a practice's recipes, that tell an agent to call an operation by name. A call from a spec or test code is no use, because code only its own spec keeps alive is deleted with that spec.
- `delete-unused-classes` — Delete a production class no other class uses, which uses no other class, which nothing calls into, and which none of the project's ways of reaching code reaches, with its specs. A class with no use is code every reader has to understand for nothing. {{decided.delete_unused_classes}}
- `delete-unused-operations` — Delete an operation, private or public, or a property of a used class that nothing calls or reads, on its class or on a class it extends or is extended by, and that none of the project's ways of reaching code reaches, with its specs; and a module's function nothing calls, while one its own file calls is in use. An operation nobody calls is a seam nobody uses, and it still has to be kept working. {{decided.delete_unused_operations}}
- `check-use-the-graph-cannot-see` — Before deleting a class or an operation nothing the graph sees uses, read the calls near it made on values no type says, and delete it only when none of them reaches it. The graph cannot tell where such a call goes, so it lists the class or operation instead of reporting it, because deleting code an unseen call reaches breaks the program. {{decided.check_use_the_graph_cannot_see}}
- `make-module-only-operations-private` — Make an operation of a class the module shows other modules private when only code inside the module calls it, or name the other module that should call it. A public operation is a promise to every other module, and one nobody outside uses widens the seam for nothing. {{decided.make_module_only_operations_private}}
- `connect-disconnected-classes` — Give a class joined to other classes only by inheritance, or by nothing, and reached by none of the project's ways of reaching code, the relationship it is missing (a class a registry or a publishing decorator reaches is held by its framework, so it stands alone by design): name the class that owns it, and make it a part (composition) or a held collaborator (association), or say why it stands alone. A class nothing holds is a helper callers hand data to, and the data it works on then has two homes. {{decided.connect_disconnected_classes}}
- `merge-one-class-packages` — Merge a package that holds one class into the package or module it belongs with, delete it when nothing uses it, or model the classes it is missing. A package groups cohesive classes, and a folder per class adds a level every reader walks through for nothing. {{decided.merge_one_class_packages}}




### code

```yaml
current: code
stage: implementation
default_master: code
judged_on: graph
outputs:
  python: ["{module}/", "{module}/{module}.py"]
  typescript: ["{module}/", "{module}/{module}.ts"]
  javascript: ["{module}/", "{module}/{module}.js"]
example: "model/fixtures/bookshop/code/ordering/cart.py"
leaves_out:
  typescript: "the file's imports and its own doc comment, each operation's doc comment, the Python spelling of a name and a type (customer_id comes back customerId, int comes back float), and each operation's statements as running code: they are carried as a comment to translate. They stay in the Python file"
  javascript: "the file's imports and its own doc comment, each operation's doc comment, the Python spelling of a name (customer_id comes back customerId), the type of every property, parameter and return, and each operation's statements as running code: they are carried as a comment to translate. They stay in the Python file"
```

#### Overview

Write working production code — real persistence, services, and UI behind the public seams.

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask which classes and operations the change touches, and which tests already cover them.
- Ask what is new and what already exists in the code, so existing operations are changed rather than copied.
- Ask which other modules call the code being changed.

#### Sketch

Ask what the caller can do now that they could not do before, what they see when it works, and what they see when the ordinary case is empty. Write the behavior from those answers.

#### Guidance

Follow the idioms in [`cdd_guidance/references/language-tools.md`](../../references/language-tools.md).

Start by **Implementing the public surface.** Where the model asked for an interface, the class implements it in the same file and the interface stays public-only. Where it did not, continue to implement the class. Implement public properties and operations first; write out private members next — the seam the model named is the contract, and privates follow from what those operations need, not the other way around. Relationships keep the kind and cardinality already named. 

Make sure to **Implement real behavior.** Fill every empty body — a stub ships as a silent no-op and hides that the seam was never finished. Wire real persistence, services, and other-module seams — not stand-ins as the shipping path. Add helpers, named constants, and domain exceptions only when the implementation needs them; speculative helpers become APIs nobody asked for. Keep an existing interface as the seam; otherwise treat the class as the seam. 

When writing out code take care to **Fill out all interactions with real code.** Turn `-> collaborator.operation` notes into actual calls — have the object ask its collaborators to do the work; do not reach into their internals. A placeholder left in place means the module boundary was never exercised; reaching past the seam couples you to another module's internals. Drop the placeholder once the call is real.

**Honor invariants in the implementation.** Turn `// remaining budget never goes negative` comments into methods where you can; replace comments with explicit code. A comment-only invariant runs only if someone read it — explicit code runs on every path.

**Keep the code clean.** Give each operation one thing to do; keep it short and at one level of abstraction — do not mix orchestration with raw I/O, or a storage change drags through business logic. Name things so they say why they exist. Handle the failing or empty cases first and return — then write the main path flat. Do not bury the real work inside nested ifs. Name exceptions after the failure; never swallow them. Give magic numbers names. Keep the public surface the seam already designed: short, caller-facing, with substantial implementation behind it, still in the module folder.

**Skip the model only for a very small change** — fill a body, rename, extract a helper, honor an invariant already named. The language is already there; keep it current. When you start needing to model — a new class, a new responsibility, a new relationship, a new public seam, or a new concept — stop and go to **model**. See `@clean-engineering-model`. Then return to code and implement what the model now names. Do not grow a shadow model only in the implementation — code-only design drifts from the language and module-context, and the next reader cannot find what you decided.

**Refresh the language and the seam.** Keep class identity in the docstring; put member bullets on the members. Edit the same public-seam module-context — how to use it, what callers must honor, what it depends on. Never internals. Never a parallel file — two documents drift, and documented internals read as promises callers build against.



#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance or Rules below.

Rough source index for a **partition** pass or first cut — under each module, the source files it will hold and the classes each file declares, with the public operations the source names. No bodies, tests, or wiring yet.

#### Rules

```yaml
alwaysApply: false
globs: "**/*.py,**/*.ts,**/*.tsx,**/*.js,**/*-sketch.md"
```

Whenever you create, alter, or delete production behavior — bodies, constructors, call sites — including code supported by a model or module map. Follow these rules.

A rule stated here and at no other fidelity judges bodies, so the graph runs it only on a class read at the code fidelity: a class one of whose operations has a body. A body that is only `pass`, `...`, a doc comment, or the line that fails until it is written (`raise NotImplementedError`, `throw new Error('not implemented')`) is no body, and neither is a constructor's that only stores each parameter on the property of its name and hands its parameters to the base class's constructor, since a render of the model writes that from the signature alone. A class with no bodies is at the model fidelity, whether it is written in code, in a model document or in a drawing, and the rules stated at the model fidelity judge it, because a rule about bodies has nothing to read there and would report a design for code nobody has written.

If this change will not stay here, follow `practices/clean-engineering/clean-engineering-model.mdc`.

**Change the code through its node tools first**
- `node-tools-first` — Make every change to what the knowledge graph holds of the code through Clean Engineering's node tools, listed under this fidelity's Node tools, before writing a line by hand: a class added, renamed, moved or removed (`module.new_class` or `package.new_class` in a file of its own or one that declares none yet, `ooad-class.new_class_after` beside another, `ooad-class.rename`, `ooad-class.move_before`, `ooad-class.move_to` another file or module, `ooad-class.remove`), a member added, renamed or removed (`ooad-class.new_member`, `ooad-class.rename_member`, `ooad-class.remove_member`), a class's bases, stereotypes and description (`ooad-class.set_bases`, `ooad-class.set_stereotypes`, `ooad-class.edit_description`), a module added, in a module or a package, renamed or moved with its folder, or removed (`module.new_module` or `package.new_module`, `module.rename`, `module.move_under`, `module.remove`), a package, a folder of code with no module card, added, renamed, moved or removed (`module.new_package`, `package.rename`, `package.move_under`, `package.remove`), and a module's purpose, dependencies and stereotypes (`module.edit_description`, `module.set_dependencies`, `module.set_stereotypes`, which writes each `<<Mark>>` after the name on its card's heading); send several together in one `graph.batch`. Write by hand only what no node tool writes, such as a body, its flow control and the calls it makes. When no tool makes a change, or a tool fails or refuses, report the call as `mcp-fail-loud` says, then make that one change by hand. A node tool writes the change to the graph, the model card, the drawings and the code at once; a hand edit leaves the model and the drawings behind until the next whole read, and hides the tool that is missing.

**Implement the model**
- `hide-inner-details` — Expose behavior through named operations. Do not let callers see how the class stores or arranges its data — once they read the storage directly it becomes a public contract you cannot change. Private fields on the same class hide implementation; you do not need a second class for that. Read-only to callers can mean return a copy or immutable view from a property — it does not require a frozen class or a second type to hold build steps. {{decided.hide_inner_details}}
- `hold-state-on-the-object-not-in-parameters` — Keep what an object knows on the object, and let its operations read it there. A session holds its practices, a practice holds its fidelities and its current fidelity, a fidelity holds its actions and the format it last used, and an action is made for its session: `session.practices.stories.fidelities.story_map.actions.generate(format="drawio")`, not `Generate.commands_for(session, fidelities, formats)`. A value the caller supplies once, such as a format, is saved on the object that owns it, so the next operation on that object reads it instead of being handed it again. The rule fails when an operation takes, as a parameter, state its own object holds or should hold: the same argument handed down through several layers; a session, guidance, or ticket passed to every call on an object made for it; a name or slug passed so the receiver can look up an object the caller already holds; state written into a string (`session=...`) and parsed back; or a field set on a shared object for one call and restored afterwards. Every layer that passes the value is another place to pass the wrong one, and a call started from inside another, which nobody hands the value to, falls back to a global such as the current session and acts on the wrong object. The graph lists an operation that hands a parameter on, unchanged, to {{fewest.classes_handed_to}} or more other classes in turn, and a class with {{fewest.operations_taking_one_parameter}} or more operations that every one takes the same parameter. It runs over the whole code whatever paths a validate is given, because the problem only shows when files are compared. {{decided.hold_state_on_the_object_not_in_parameters}}
- `keep-operations-small-focused` — Keep each operation short enough to read as one thought — {{most.statements}} statements or fewer. A multi-line call, list, or string initializer is one statement. When it grows, extract a private helper whose name says why that slice exists. {{decided.keep_operations_small_focused}}
- `prefer-instance-operations` — Keep operations on the instance. Do not annotate them `@staticmethod` or `@classmethod`. Creation and mapping factories may stay static: `instance`, `create`, `from_*`, camelCase `fromXxx` (e.g. `fromRequest`), `load` / `loadXxx`, `now` (a new value for this moment), and `every` (each value the class allows). A global accessor such as `current` or `shared` is not a factory: it hands every caller the same object from class-level state, so it stays an instance operation on the object that holds that state, or goes. {{decided.prefer_instance_operations}}
- `keep-operations-single-responsibility` — Give each operation one job. Separate orchestration, from calculation, calculation from I/O and mutation, etc. When an operation does two things, split it or find the missing class. Two jobs mean two reasons to change, often pulling in opposite directions — every change to one can tangle with the other, so the operation breaks for twice as many reasons and stays brittle. {{decided.keep_operations_single_responsibility}}
- `simplify-control-flow` — Handle the failing or empty cases first and return. Keep the main path flat. Do not nest more than {{most.nested_levels}} levels — deeper than that you cannot tell which conditions hold on a given line without reading back up, and that is where the unhandled branch hides. {{decided.simplify_control_flow}}
- `errors-out-of-existence` — Tell three cases apart, because each has a different right answer. **Nothing is there** (an empty cart, a search with no matches, a missing optional field): answer an empty result or do nothing, because raising puts a `try` at every call site for something that is not a failure. **What is there cannot be read or has the wrong shape** (a settings file that will not parse, a saved record with a field of the wrong type): refuse with a failure that names the file or record, and never read it as empty, because the caller then writes over what it could not read; `refuse-unreadable-input` checks this. **The call cannot do what was asked** (a commit asked for with no paths to commit, a move to a column the board does not have): refuse with a failure the program declares and names (`CommitPathsRequiredError`), which `domain-exception-carries-context` then asks to carry the rejected value, and never answer success, because the caller goes on as if the work was done. {{decided.errors_out_of_existence}}
- `refuse-unreadable-input` — When a read catches a failure to parse or decode what it read (`json.JSONDecodeError`, `UnicodeDecodeError`, a `ValueError` around `json.loads`, a `catch` around `JSON.parse`), raise a failure that names the file or record. Do not answer `{}`, `[]`, `""` or `None` from that catch: the caller cannot tell the empty value from a file with nothing in it, so the next save replaces the file nobody could read. A file that is not there is the first case of `errors-out-of-existence`, and may answer empty. Source code that does not parse is not stored data: a code reader may skip it, since `source-parses` reports the file. {{decided.refuse_unreadable_input}}
- `no-prototype-swapping` — An object keeps the class it was built as. Do not change it afterwards with `Object.setPrototypeOf`, `__proto__ =`, or `__class__ =`. When a subclass needs to make its own instances, give the base an overridable factory (`blank()`) or build the right class directly. A swapped object skips its constructor, so fields the subclass sets up are missing and nothing tells you. {{decided.no_prototype_swapping}}

**Names and reuse**
- `use-intention-revealing-names` — Name each class, property, operation, and parameter so it answers why it exists. Do not abbreviate. {{decided.use_intention_revealing_names}}
- `use-consistent-naming` — Use one word per concept. Pick one verb and use it everywhere (`fetch_`, not a mix of `fetch_`, `get_`, and `retrieve_`). Two words for one concept is how the same logic gets written twice — nobody searching for `fetch_` finds the `retrieve_` that already does the job. The graph lists a class whose operations mix two naming styles, and operations of different classes that name the same target with different verbs for getting it (`get_order` and `fetch_order`). It runs over the whole code whatever paths a validate is given, because the problem only shows when files are compared. {{decided.use_consistent_naming}}
- `provide-meaningful-context` — Give a number or literal a name that says why it is there (`SECONDS_PER_DAY`, not `86400`). Do not number variables (`item1`). {{decided.provide_meaningful_context}}
- `eliminate-duplication` — Give repeated logic one canonical function. Every copy is another place the fix has to be repeated, and the copy you miss is the bug. A body copied word for word, or nearly, is a violation. The graph also lists, as one group and as a candidate for a judge, the operations in different files whose bodies are the same statements once the names each gives its own values are set aside, when they hold {{fewest.shared_statements}} or more statements: a copy whose author renamed every local is still a second place the same fix has to go, while two such bodies can still be two behaviours that will change apart, so a reading decides; shorter bodies, such as getters, read alike without being one behaviour. It runs over the whole code whatever paths a validate is given, because a copy only shows when files are compared. {{decided.eliminate_duplication}}
- `no-legacy-api-after-refactor` — When you rename or reshape a public seam, update every caller — tests, dependencies, and adjacent modules — to the new API. Do not keep compatibility aliases, re-exports, or thin wrappers that preserve the old name.
- `increase-reuse-per-story` — Make the code grow more slowly than the stories it delivers. Two facts measure reuse: the stories on the story map for every thousand lines of production code, and the stories for every module. Each change that adds a story should raise both. Reuse the classes, modules, tools and libraries already there before writing new ones, follow the structure already there rather than starting a parallel one, and remove the code that new code replaces in the same change. When a change lowers either fact, look for the reuse it missed: an existing class or module that could carry the story, a missing abstraction that two stories now share, a tool or library already in use, and old code left beside its replacement. Code that grows as fast as the stories is written again for each one, so every later change has more places to make. The graph lists both facts, counted over the whole working copy, for a judge to compare with the same facts before the change. {{decided.increase_reuse_per_story}}

**Errors / comments**
- `use-exceptions-properly` — Raise a domain exception that names the failure (`CartAlreadyCheckedOut`, not `Error` or a bare string). Catch the specific type you can handle. Do not use a bare `except`, and do not catch `Exception` (or `BaseException`) to return a default or substitute a fallback value: that turns every failure, including a bug, into the ordinary answer. A generic exception cannot be caught selectively, so the caller has to handle everything or nothing. {{decided.use_exceptions_properly}}
- `never-swallow-exceptions` — Do not catch and ignore. Log and re-raise, or convert to a domain exception that still names the failure. An `except Exception` that returns, `pass`es, or substitutes a fallback (an empty dict, `None`, the input unchanged) is swallowing too: the caller reads the fallback as a real answer, so a broken invariant reaches the next step unseen. {{decided.never_swallow_exceptions}}
- `limit-comments` — write comment in operations and properties only when the signature cannot say a constraint or explain why the code behaves the way it does. Do not narrate a line that already names what it does. {{decided.limit_comments}}
- `source-parses` — Keep every source file valid in its language. A file that does not parse is read into no classes, so every other rule passes it without looking, and its problems stay hidden until it runs. {{decided.source_parses}}

**Measured limits**

Each of these is a graph rule like the others, checked at the code fidelity, since each reads what bodies hold. It reads one fact on the function, class or module. A function's lines and parameters and a class's methods are facts every read of the code keeps. The other measures are supplied by the tool the project's `.context/config.json` chooses for that measure in the file's language (`code_measures`), for the code files a validate is given. As shipped, lizard takes the paths through a function, its readability score, a class's total complexity and the lines of a module's longest file, in Python, TypeScript and JavaScript; radon takes the maintainability index of Python files; and the practice's own reader counts from the graph the classes a class depends on, the methods one call into it can set off, the modules that import a module, and the average total complexity of a module's classes, and compares the text of every production file the graph holds for the blocks of code a module repeats from another file. A module is a folder with a module card, and its measures are taken over all its files and the packages inside it, so one fact answers for the whole module: its longest file and its least maintainable file, named in the violation, the average of its classes, and its copied blocks. A check measures only the files it names, so a module's longest file, least maintainable file and class average are taken once each of its files has been measured, as a validate of the module's folder does; until then they show as not measured yet, unless the files measured already put the module past the limit, which it then reports. That config is the one of the session's project, never one in a folder above the code read, so code kept inside another project, such as a sample, is not measured by that project's choices. The limits below are the shipped ones; a project sets its own there, beside the tools. A measure no tool could take, because none is chosen for the language or the chosen tool is not installed, is reported by its rule as a violation whose text says the fix: install the tool the config names, with the command, or choose a tool for that measure and language, record it in the config's `code_measures`, and install it. A project with no `code_measures` section holds its code to none of these limits. The explorer tree shows each of these facts under a node's `metrics`, with its limit. The parameters a function takes are shown there too, held to the limit `limit-operation-parameters` states at the model fidelity, which applies to code as well. Under a module the group also shows the modules it imports, with no limit, since no rule reads it. Shadow models, one class name in several modules or unrelated classes holding the same fields, stay judged under `do-not-invent-parallel-object-models`, not measured, since whether two such classes are one concept is read from what they mean.
- `limit-paths-through-a-function` — Keep a function to {{shipped_limit.paths_through}} paths through it or fewer (cyclomatic complexity: one path, plus one for each branch, loop, and condition). Every path is a case someone has to test, and past that some case always goes untested. {{decided.limit_paths_through_a_function}}
- `keep-functions-readable` — Keep a function's readability score at {{shipped_limit.readability_score}} or lower (cognitive complexity, which counts each branch and adds more for each level it is nested inside). A deeply nested function is the one a reader misjudges, even when it has few paths. {{decided.keep_functions_readable}}
- `limit-function-lines` — Keep a function to {{shipped_limit.code_lines}} lines or fewer. A function longer than a screen does several things, and a change to one of them is made without seeing the others. {{decided.limit_function_lines}}
- `limit-class-complexity` — Keep a class's total complexity at {{shipped_limit.total_complexity}} or lower (the paths through all its methods, added up). A class past that is doing a second job, and every change to one job risks the other. {{decided.limit_class_complexity}}
- `limit-class-methods` — Keep a class to {{shipped_limit.method_count}} methods or fewer. A longer list hides which methods belong together, so the class grows by whatever is added next. {{decided.limit_class_methods}}
- `keep-class-methods-sharing-data` — Keep the methods of a class in one group, where each method shares a field with another or calls it (lack of cohesion: more than one group). A group that uses none of the fields the rest use is a second class kept inside the first, and it changes for different reasons. {{decided.keep_class_methods_sharing_data}}
- `limit-class-coupling` — Keep a class depending on {{shipped_limit.classes_depended_on}} other classes or fewer (coupling between objects: each class it extends, holds, is handed, creates, calls or reads). Every class it depends on is one more whose change can break it, and past that a change anywhere nearby reaches it. {{decided.limit_class_coupling}}
- `limit-class-response` — Keep the methods one call into a class can set off at {{shipped_limit.methods_set_off}} or fewer (response for a class: its own methods, plus each method of another class they call). A class that runs that many methods for one request does the steps of its collaborators itself, so testing it means setting all of them up, and each of them changing changes it. {{decided.limit_class_response}}
- `limit-module-file-lines` — Keep every file of a module to {{shipped_limit.longest_file_lines}} lines of code or fewer, blank lines and comments left out; the violation names the longest file. A file that long holds several jobs, and a reader looking for one of them reads all the others. {{decided.limit_module_file_lines}}
- `keep-module-files-maintainable` — Keep every file of a module at a maintainability index of {{shipped_limit.least_maintainability}} or higher (0 to 100, from the file's size, the paths through its functions and the variety of its names and operators; higher is easier to change); the violation names the least maintainable file. A file under it is one people avoid changing, so fixes go around it and it gets worse. {{decided.keep_module_files_maintainable}}
- `limit-average-class-complexity` — Keep the average total complexity of a module's classes at {{shipped_limit.average_class_complexity}} or lower. One complex class is reported by `limit-class-complexity`; a module whose classes are complex on average puts its logic in branches instead of in small classes, and every change in it is a change to a branching method. {{decided.limit_average_class_complexity}}
- `limit-copied-code-blocks` — Keep the blocks of code a module repeats from another file at {{shipped_limit.copied_code_blocks}}: a run of five or more lines of code, holding fifty or more tokens, written the same in another file (as jscpd counts a clone); the violation names where the first block is and where its copy is. `eliminate-duplication` finds a copied operation; this finds a copied run inside operations or between them, which no single operation shows. A copy is found only by comparing every production file, so the blocks are counted only by a validate that names the whole working copy, the repository's top folder, as hardening runs it; any narrower check shows them as not measured yet, since a count of the copies among the files it named would change with what was checked. Every copy is one more place a fix has to be made, and the copy nobody remembers is the one left broken. {{decided.limit_copied_code_blocks}}
- `limit-modules-importing` — Keep the modules that import a module to {{shipped_limit.modules_importing}} or fewer (incoming coupling). A module that many others import cannot change its seam without changing all of them, so split it by what its importers each use, and keep in it only the stable seam they share. {{decided.limit_modules_importing}}

---

## Common mistakes still being made

Scratch pad — mistakes people still make against this practice. Each entry: the mistake, an example, what should have happened instead. (Disposition TBD.)

- **State passed down as parameters instead of held on objects.** A command builder writes `session=` into every command string for the action to parse back; an action takes the guidance and the session's folders on each call; the chosen format is passed through six layers instead of being saved on the fidelity that owns it. Instead, the session, practice, fidelity, and action each hold their own state, and operations read it from there (`hold-state-on-the-object-not-in-parameters`). The 37 places found on 2026-11-06 are area P of `.sessions/ensure-domain-orientation-refactor/domain-orientation-analysis.md`.

---

