## Overview

Behavior-driven development turns domain vocabulary into passing tests. Every BDD artifact is an indented hierarchy. Sketch that shape first (`templates/bdd-sketch.md`).

**Tooling & Idioms:** Refer to [`cdd_guidance/references/language-tools.md`](../../references/language-tools.md) for language-specific tool recommendations and idiomatic patterns.

## Guidance

Design the tree hierarchy by building a flowing sentence. Build every hierarchy so that reading from the outermost `describe` through every nested `that`/`with` down to the `it should` produces a clean, flowing English sentence — spoken aloud, it describes the behavior naturally. When it does not read as a sentence, the nesting is grouping tests for convenience instead of following the conditions the behavior depends on — and you can no longer reason about all the possible behaviors and alternate behaviors that require coverage. At development fidelity, scan production source for coverage gaps before filling signatures.

**Always start with the subject:** place the baseline entity type, class, or user mode at the outermost `describe` — everything below inherits it, so the wrong subject at the top misplaces every behavior under it. **Then nest layers in any order** — choose whichever sequence produces the most natural spoken sentence. Nesting means each condition is set up once and everything inside adds to it — easier to follow, and no rebuilding the same state in every test. Select from these three layer types and arrange them to flow: 

* **Structure:** the content configuration or data shape of that identity. `with items in the cart`, `with no billing address`, `with a linked payment method`
* **Event:** the static system state *after* an action has been finalized. `that has been submitted`, `that has been cancelled`, `that has been approved` — express lifecycle events as past-participle states only
* **Environmental Variance:** external factors, temporal rules, or inputs applied to that state. `during a flash sale weekend`, `outside of promotional periods`, `on a public holiday`

Arrange these in whatever sequence makes the sentence read naturally. `"with items in the cart, that has been submitted, during a flash sale"` flows. Always let the sentence guide the nesting order.

> *"a ShoppingCart, for a premium member account, with items in the cart, that has been submitted, during a flash sale weekend, it should apply an automatic double-points multiplier"*

**Branch** when the system behaves entirely differently based on a change. Make sibling `describe` blocks mutually exclusive.
```
describe a user
  that is authenticated
    [Behaviors exclusive to logged-in state]
  that is an anonymous visitor
    [Behaviors exclusive to logged-out state]
```

**Nest** when a sub-state inherits everything from its parent but introduces another behavior — a nested block only makes sense if the parent state has to hold for the behavior to happen.
```
describe an account
  that is premium
    with a linked payment method
      [Behaviors for fully active premium users]
      that belongs a minor
      [Behaviors for minors linked premium users account]
```

**Share** when multiple channels or implementations produce the same observable behavior but each has a few unique behaviors of its own. Define the shared behaviors once, include them per channel, add only the deltas.
```
shared_examples "onboarding a new mobile customer"
  that selects a plan
    it should display the selected plan details
    it should show the monthly cost
  that provides identity verification
    it should validate the customer's ID
    it should create a pending account
  that completes payment
    it should activate the mobile line
    it should send a welcome confirmation

describe onboarding through the web
  it_behaves_like "onboarding a new mobile customer"
  that uploads a selfie for verification
    it should match the selfie against the ID photo

describe onboarding through voice
  it_behaves_like "onboarding a new mobile customer"
  that speaks the verification code
    it should confirm identity via voice match

describe onboarding through the retail store
  it_behaves_like "onboarding a new mobile customer"
  that scans the physical ID at the counter
    it should verify the document in real time
```

**Promote** when a condition repeated inside many areas is actually a core state that other behaviors sit inside. Pull it to the outermost boundary and nest everything under it.
```
before:                                     after:
describe a Payment                          describe a Payment
  that is submitted                           with an expired token       *promoted
    with an expired token  ←repeated            that is submitted
    with a valid token                            it should reject
  that is refunded                              that is refunded
    with an expired token  ←repeated              it should reject
    with a valid token                          that is disputed
  that is disputed                                it should reject
    with an expired token  ←repeated            that checks balance
    with a valid token                            it should reject
  that checks balance                           that generates statement
    with an expired token  ←repeated              it should reject
    with a valid token                        with a valid token
  that generates statement                      that is submitted
    with an expired token  ←repeated              it should process
    with a valid token                          that is refunded
                                                  it should process
                                                ...
```

Start from an agreed sketch and deepen toward green tests and production code. Each level **adds** artifacts and **extends** the previous — do not fill in details from a more detailed fidelity.

| Fidelity | Output |
|---|---|
| **behavior** | describe/it hierarchy with `BDD: SIGNATURE` markers in each `it` |
| **realization** | Same hierarchy; each `it should` carries the domain call graph (`->` / `<-`) for Act and observable side effects |
| **development** | Implemented tests + production code |

## Shared rules

```yaml
alwaysApply: false
globs: "**/*spec.py,**/*_spec.py,**/*spec.ts,**/*.spec.shared.ts,**/*spec.js,**/*.spec.shared.js,**/*-sketch.md"
```

Whenever you write or reshape describe / that / with / it-should specs, or code that is supported by these specifications. Follow these rules.

- **`observable-behavior`** — Prove what a stakeholder can verify without reading code (return value, state, public effect). Never internals. Assertions on internals break when the code is refactored and still pass when the behavior is wrong. {{decided.observable_behavior}}
- **`domain-practice-alignment`** — Describe names must match domain language / model exactly, so the business, the spec, and the code all use the same words.
- **`usage-order-behaviors`** — Order describes, contexts, and examples as a **usage story** or operational sequence (what happens first → next). Do not order by implementation layer, package, or internal type. In usage order a missing step is obvious; ordered by layer, nobody can tell what is not covered.
- **`describe-is-subject-not-internal`** — A `describe` is a domain subject, state, or observable condition — never a manager, hub, runner, service, or other internal (`SessionLog`, `ToolsetRunner`, …). A spec named after a class has to be rewritten when that class is replaced, even though the behavior did not change. {{decided.describe_is_subject_not_internal}}
- **`describe-is-plain-english`** — Full English phrases (e.g. "an action that is annotated with log", "an action that is not annotated"). Never symbol/mechanism names (`"@log marker"`) as the subject. {{decided.describe_is_plain_english}}
- **`shared-describe-subject`** — Keep **one** outermost `describe` per domain subject. When two top-level describes share the same opening phrase and only diverge in a trailing qualifier (`registered for deploy` vs `with mcp-published operations`, `context guidance registered for` vs `context guidance with`, `a context tool module with fidelity sections` vs `with fidelities and assembly`), that divergence is a **branch** — promote the shared phrase to the single describe and nest each qualifier as a sibling `with` / `that` context. Do not repeat the shared setup string in a second top-level describe; scan the spec file for repeated top-level `describe` prefixes before adding another subject line. {{decided.shared_describe_subject}}
- **`state-not-when`** — Never name a nested state with `when`. Use `that …` for events/conditions on the subject and `with …` for standing conditions. Ask: what event or condition must already be true for this observation? {{decided.state_not_when}}
- **`nest-by-enabling-events`** — Each nested `that` / `with` must be a real precondition or event required for the nested `it should` — not a test-file grouping convenience.
- **`context-setup-expresses-state`** — Any `before.each`, `before.all`, or Arrange nested directly under a `that`/`with` must establish the state named in that label. Read label and setup together: if the label says the subject is annotated, configured, or classified a certain way, the setup must make that true — not merely boot the host, wire paths, or call a factory. Put host boot, browser launch, and construction plumbing in a parent context whose label says the host is started, loaded, or running (`that is hosted on…`, `that the server has started…`). At development fidelity `before.each` is the Arrange step, and the same holds.
- **`full-surface-coverage`** — Full coverage means the behavior tree is complete — every observable outcome has an `it should` in the right branch. Walk the describe/`that`/`with` tree for missing subjects, states, and outcomes; do not add one `it` per public method just because the member exists.
- **`scan-fixture-pair`** — A mechanical mistake spec checks the failing example and its repaired example against one rule with the rule examples in that practice's `rules/rule_examples.py`: `assert_rule_pair` (Clean Engineering), `assert_bdd_source_pair` (BDD), `assert_ddd_example_pair` (DDD), or `assert_stories_example_pair` (Stories). The rule examples run the same graph rule validate runs, so the spec cannot pass while validate fails; a checker the spec writes for itself drifts from the rule.

## Fidelities

### behavior

```yaml
current: code
stage: discovery
default_master: diagram
clean_engineering: model
outputs:
  python: "**/*_spec.py"
  typescript: "**/*.spec.ts"
  javascript: "**/*.spec.js"
example: "_examples/examples.py"
leaves_out:
  typescript: "nothing of the describe tree or the test bodies; a line comes back as the spec format spells it, with double quotes and a nested description as a context"
  javascript: "nothing of the describe tree or the test bodies; a line comes back as the spec format spells it, with double quotes and a nested description as a context"
```

#### Overview

Define BDD signatures — describe/it names for every observation, no test bodies.

#### Guidance

- Sketch nesting (subjects → `with`/`that`/events → `it should`) is agreed
- **Confirm framework** — ask if not stated. Default: Mamba/Python; Jest or Vitest in TypeScript or JavaScript when the project uses those. These are the three languages the practice reads, renders, and checks.
- Convert every sketch hierarchy line to its framework equivalent (see Framework syntax).
- Process in batches of ~18 describe blocks when the hierarchy is large.

Fill the **behavior** (SIGNATURE) section of `templates/bdd.py`, `templates/bdd.ts`, or `templates/bdd.js`.

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask what the work is trying to accomplish, and which subjects its behaviour belongs to.
- Ask which specs already describe those subjects, so they are extended rather than written again.
- Ask which modules the behaviour touches most, and which states and events a caller can see.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance or Rules below.

Rough behavior index for a **partition** pass or first cut — the subjects under test, each with its plain-English `describe` name, the `that` and `with` states the source describes, and the `it should` observations under each. Names only: no `BDD: SIGNATURE` bodies yet.

#### Rules

```yaml
alwaysApply: false
globs: "**/*spec.py,**/*_spec.py,**/*spec.ts,**/*.spec.shared.ts,**/*spec.js,**/*.spec.shared.js,**/*-sketch.md"
```

Whenever you name or re-nest describe/it signatures, change code that relies on those signatures, or change specifications that need this kind of rename. Follow these rules.

If this change will not stay here, follow `practices/bdd.mdc`.

- **`no-implementation`** — No assertions, mocks, production imports, helpers, or `beforeEach` / shared setup. The rule judges a spec still at behavior fidelity: once development has replaced every `BDD: SIGNATURE` marker with a test body that asserts, the spec is a finished test and its bodies belong there. {{decided.no_implementation}}
- **`framework-syntax`** — Refer to [`cdd_guidance/references/language-tools.md`](../../references/language-tools.md) for the target language's syntax. One confirmed framework throughout. Do not mix Jest and Mamba constructs. Mark each signature with `BDD: SIGNATURE` until development replaces it; a finished spec carries none. {{decided.framework_syntax}}

**Pass:**
```typescript
it('should apply a percentage discount to eligible items', () => {
  // BDD: SIGNATURE
});
```

**Fail:** any assertion, mock, import of production code, or helper inside the body.

---

### realization

```yaml
current: markdown
stage: specification
default_master: markdown
clean_engineering: model
outputs:
  python: "**/*_spec.py"
  typescript: "**/*.spec.ts"
  javascript: "**/*.spec.js"
  markdown: ".context/{scope}-bdd-realization.md"
example: "_examples/examples.py"
leaves_out:
  typescript: "nothing of the describe tree or the test bodies; a line comes back as the spec format spells it, with double quotes and a nested description as a context"
  javascript: "nothing of the describe tree or the test bodies; a line comes back as the spec format spells it, with double quotes and a nested description as a context"
  markdown: "everything but the describe tree. Imports, helpers and test bodies stay in the spec file"
```

#### Overview

Expand each agreed `it should` into the domain call graph that executes that observation — sketch fidelity only (signatures and collaborator calls, no bodies). Notation matches `@clean_engineering` **model** interactions (`->` outbound, `<-` return). This fidelity does not restate GWT scenarios; it traces the describe/`that`/`with` tree already fixed at **behavior**.

The BDD realization is not the scenario realization. A scenario realization (`@stories` `#scenarios`, `{scope}-scenario-realization.md`) follows the story map: each Scenario's Given/When/Then. The BDD realization follows the spec files: each `it should` under its `describe`, `that`, and `with`. Keep them in separate files, because both use the same notation and name the same operations, and a reader has to know which one a graph realizes.

#### Scope

Ask these before writing anything at this fidelity, then say back in plain English what you understood and wait for the person's yes, because work started without its context is work thrown away.

- Ask which specs and observations the realization is for.
- Ask which of their call graphs already exist, so they are extended.
- Ask which modules and outside systems the calls reach.

#### Sketch

Ask which public operation on the subject under test each observation exercises, which collaborators participate, and what crosses an external-system boundary. Answer from the knowledge graph and the Clean Engineering model, not from a fresh read of the code.

#### Guidance

- **Default on** after **behavior** signatures exist, unless the user says **no realizations**.
- **Render it from the graph.** The realization is drawn, not written by hand, so it says exactly what the graph and the model say:
  1. Load the knowledge graph for the spec files, the code they test, and the module's model (`graph.load_files` with `bdd` and `clean_engineering`, files naming the module folder). The load reads each folder's `.context/*-model.md` with the code.
  2. Save it (`graph.save_json`). The save answers with the path of the file it wrote, the session's own `graph.json`.
  3. Render it: `render` on this guidance with `format=markdown`, `source=graph`, and `paths` naming that path, so the render draws the graph just loaded and not an older one saved elsewhere. The render saves it as `.context/{scope}-bdd-realization.md`, its scope named for what the graph was read from: the one spec's own name (`cart` for `cart_spec.py`), else the folder that holds every spec.
  4. Read the result for the gaps below, fix the model or the specs where they are wrong, and render again. Do not edit the rendered file by hand, because the next render replaces it.
- **The tree comes from the graph.** The graph's `Spec`, `Description`, `Context`, and `Observation` nodes are the behavior tree, in each spec file's order, with every heading and `it should` as the spec writes it; one graph per observation, none added or dropped.
- **Each observation's entry operations come from its `invokes` edges.** The graph links an observation to the operations and properties it reaches: first what its nearest enclosing setup calls (`before.each`, `beforeEach`, `before`), which is the event the observation follows, then what its own body calls or reads. A tool called by name, `call("ticket.move_next", …)`, is that toolset's operation. Spec files and test helpers are never entries, so the graph already shows the domain call a helper delegates to.
- **The calls under each entry come from the Clean Engineering model.** Under each entry operation come the `->` interactions the model (`{module}/.context/*-model.md`) lists for it, then each of those operations' interactions in turn, with the return type from the model's signature as `<-`. A property's interactions count too (`Board.active` asks `Sessions.saved`). The graph stops at an operation the model gives no interactions. When the code makes a call the model does not list, or calls an operation the model does not describe, add it to the model and render again, because a realization that disagrees with the model leaves two descriptions of one design. Label an external system's operation `[ExternalSystem]` in the model, so the realization stops at it.
- **An observation with no `invokes` edge says so.** Its block holds `// the graph holds no operation this observation calls` rather than a guessed graph. That happens when it drives only a browser page, or calls something the graph does not load; the note tells the reader where the realization stops.
- Keep Arrange surface lines (`-> subject = new …`, property sets) separate from the nested call graph under the Act that the observation proves.
- Store graphs on observations in the BDD model: fenced blocks in `templates/bdd-sketch.md`, round-tripped through `practices/bdd/model` (same call-graph conversion as stories and clean engineering).

Fill the **realization** section of `templates/bdd.py`, `templates/bdd.ts`, or `templates/bdd.js` — call-graph comments or structured `realization` data beside each `BDD: SIGNATURE` until **development** replaces them with real Arrange / Act / Assert.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance or Rules below.

Rough realization index for a **partition** pass or first cut — under each `it should` observation of the behavior index, the domain operations it calls, in the order the observation runs them. No call-graph detail beyond the operation names yet.

#### Rules

```yaml
alwaysApply: false
globs: "**/*spec.py,**/*_spec.py,**/*spec.ts,**/*.spec.shared.ts,**/*spec.js,**/*.spec.shared.js,**/*-sketch.md,**/*-bdd-realization.md"
```

Whenever you add or change call graphs on BDD observations, or change production code those graphs describe. Follow these rules.

If this change will not stay here, follow `practices/bdd/bdd-behavior.mdc`.

- **`strip-helpers-to-domain-calls`** — Same rule as story realizations: show the domain call the helper delegates to.
- **`full-call-graph-per-observation`** — Follow every named domain or external-system collaborator from the entry operation through returns; do not stop at the first hop.
- **`external-systems-at-their-boundary`** — Label `[ExternalSystem]` at the seam; do not recurse inside vendor code.
- **`no-typescript-internals`** — Omit framework and language-native steps unless the observation is entirely infrastructure.
- **`sketch-fidelity`** — Signatures and interaction arrows only; no assertions, mocks, or production imports in the realization artifact.
- **`hierarchy-preservation`** — One graph per `it should`; do not add or remove observations when deepening to realization.

**Pass:** an `it` whose body is only call-graph comments (or `BDD: SIGNATURE` plus `# ->` lines) naming real domain operations.

**Fail:** assertions, mocks, or invented collaborators not traced to source.

---

### development

```yaml
current: code
stage: implementation
default_master: code
clean_engineering: code
outputs:
  python: "**/*_spec.py"
  typescript: "**/*.spec.ts"
  javascript: "**/*.spec.js"
example: "_examples/examples.py"
leaves_out:
  typescript: "nothing of the describe tree or the test bodies; a line comes back as the spec format spells it, with double quotes and a nested description as a context"
  javascript: "nothing of the describe tree or the test bodies; a line comes back as the spec format spells it, with double quotes and a nested description as a context"
```

#### Overview

Implement BDD tests with production code.

#### Guidance

**Procedure:** Follow the **Test shape ladder** in `@clean_engineering` `## code` § Procedure — real conditions first, then stub TDD, then e2e swap on request.

**Tooling & Idioms:** Refer to [`cdd_guidance/references/language-tools.md`](../../references/language-tools.md) for language-specific tool recommendations and idiomatic patterns for tests.

1. **Confirm framework** — inherit from the behavior file.
2. **Scan markers** — list all `it` blocks still containing `BDD: SIGNATURE`; report count.
3. **Identify shared setup** — extract to `beforeEach` / `with before.each:` or a factory when three or more siblings share arrangement.
4. Pick **one** marker. Use the **realization** call graph for Act when present; otherwise derive Act from the observation label and domain model. Fill Arrange-Act-Assert from the DEVELOPMENT TESTS section of `templates/bdd.py`, `templates/bdd.ts`, or `templates/bdd.js`.
5. Run the test — confirm RED for the right reason.
6. Write the **minimum** production code until GREEN (PRODUCTION CODE section of the same template).
7. Refactor only while green. Move to the next marker.
8. Repeat until zero markers remain, then run **validate**.

#### Coverage check (existing module)

When generating or satisfying against a module that already exists, check the behavior tree before touching the spec:

1. Walk the describe/`that`/`with` tree for subjects, states, branches, or outcomes with no `it should`.
2. Compare against the usage story and observable behaviors the module is meant to support.
3. Add hierarchy and `it should` entries for missing behaviors — not one entry per public member on the class.
4. Then proceed with RED-GREEN-REFACTOR.

#### The RED-GREEN-REFACTOR cycle

**RED** — fail for the right reason before production code exists.  
**GREEN** — least production code that makes this assertion pass.  
**REFACTOR** — clean up while green. One test, one production change, one green — do not batch all bodies first.

#### Arrange-Act-Assert

Label Arrange / Act / Assert; one observable outcome per `it` (`observable-behavior` above). Split unrelated expects. Shared construction → `beforeEach` / factory at three sibling dupes.

#### Scaffold

**When scaffolding only** (`/partition` or a names-only first cut, not full generation at this fidelity), follow this subsection. Do not use the Guidance or Rules below.

Rough development index for a **partition** pass or first cut — the spec files the behavior index becomes, each with the subject it describes and the production module it tests. No test bodies yet.

#### Rules

```yaml
alwaysApply: false
globs: "**/*spec.py,**/*_spec.py,**/*spec.ts,**/*.spec.shared.ts,**/*spec.js,**/*.spec.shared.js,**/*-sketch.md"
```

Whenever you create, alter, or delete production code supported by BDD specs, or the specs themselves. Follow these rules.

If this change will not stay here, follow `practices/bdd/bdd-behavior.mdc`.

- **`node-tools-first`** — Make every change to a spec's tree through BDD's node tools, listed under this fidelity's Node tools, before writing a line by hand: a `that` or `with` added, renamed, moved or removed (`description.new_context`, `context.new_context`, `context.rename`, `context.move_before`, `context.move_under`, `context.remove`), an `it should` added, renamed, moved or removed (`description.new_observation`, `context.new_observation`, `observation.rename`, `observation.move_before`, `observation.move_under`, `observation.remove`), a top describe added (`spec.new_description`), a spec file added, moved, renamed or removed (`spec.new_spec`, `spec.move_to`, `spec.rename`, `spec.remove`), the class a describe is about (`description.link` with `alignsWith`) and the scenario an `it should` makes executable (`observation.link` with `specifies`); send several together in one `graph.batch`. Write by hand only what no node tool writes, such as a test's arrange, act and assert and the setup under a context, and the production code they reach through Clean Engineering's node tools first (`clean-engineering-code`). When no tool makes a change, or a tool fails or refuses, report the call as `mcp-fail-loud` says, then make that one change by hand. A node tool keeps the tree the graph holds, and the realization drawn from it, the same as the spec; a hand edit leaves them behind and hides the tool that is missing.
- **`hierarchy-preservation`** — 1:1 from sketch nesting to code. Nothing added, removed, or flattened. Same depth, same `it` count. Changing the tree during implementation drops behaviors that were agreed on, or adds ones nobody specified.
- **`red-then-green`** — Fix code by writing the test first, then watching it fail, then making production code changes.
- **`minimum-green`** / **`code-minimalism`** — Least production code that makes this assertion pass. Refactor only while green.
- **`one-signature-at-a-time`** — Implement and test one `BDD: SIGNATURE` at a time — get it passing before moving to the next. Do not fill in every test body first and try to make them all pass together.
- **`one-assertion-per-test`** — One outcome per `it` — two outcomes in one test and a failure does not tell you which behavior broke. {{decided.one_assertion_per_test}}
- **`layer-isolation`** — Mock only at architecture boundaries; never the subject under test. Mocking the subject tests the mock, not your code. {{decided.layer_isolation}}
- **`context-sharing`** — Shared construction in `beforeEach` / factory at three sibling dupes. Repeated setup in every test hides what actually differs between them.
- **`oo-api-design`** — Ask-don't-tell: construct fully; own state on the object; operations on the closest domain concept. Tests that assemble state through getters or pass setup bags couple to how you built it, not what it does.
- **`honors-documented-surface-contracts`** — Public API must match documented surface contracts; if a spec fights the contract, fix the spec.

---

### hardening

```yaml
stage: hardening
default_master: code
```

#### Overview

Make the release ready for production: run every BDD spec as a regression, test by hand where the specs are thin, and turn each defect found into a spec.

---

## Common mistakes still being made

Scratch pad — mistakes people still make against this practice. Each entry: the mistake, an example, what should have happened instead. (Disposition TBD.)

### Not nesting contexts properly

**Mistake:** Repeating the same top-level `describe` subject with only a trailing qualifier, or nesting `that` / `with` layers that do not read as one enabling sentence (setup grouped for file convenience instead of state).

**Example:** Two top-level describes in one spec file: `a bare agentic toolset registered for deploy` and `a bare agentic toolset with mcp-published operations registered for deploy`, each with its own install `before.each`. Or a configuration branch *outside* install while a sibling repeats the same `that has been deployed to Cursor` wrapper.

**What should have happened:** One outer `describe` for the shared subject (`an agent toolset registered for deploy`). Branch with sibling contexts (`that has been installed … from operations not annotated mcp` vs `… annotated mcp`). Shared subject promotion is also what **`shared-describe-subject`** flags.

### Treating results of install as install configuration

**Mistake:** Naming an **outcome on the tree** (assembled artifacts, deployed skill files, MCP enrollment) in a `with` context that sits **above** the context whose `before.each` runs install — so the label sounds like a precondition or fixture choice instead of something true **after** install.

**Example:**

```python
with context("with fidelity artifacts assembled in one install pass"):
    with context("that has been deployed to Cursor"):
        with before.each:
            Installer.create(ide="Cursor", path=self.tree).install([SamplePracticeWithFidelities()])
```

**What should have happened:** Install state first; outcome contexts nested under it:

```python
with context("that has been installed to Cursor from practice guidance with fidelity markdown sections"):
    with before.each:
        Installer.create(ide="Cursor", path=self.tree).install([SamplePracticeWithFidelities()])
    with context("with fidelity artifacts assembled in one install pass"):
        with it("should emit the practice skill, practice rules, fidelity skills, and fidelity rules in one pass"):
            ...
```

Read the parent label and `before.each` together: **`context-setup-expresses-state`** — the setup must establish the state the label names; observables on the install tree belong under `that has been installed …`, not as a peer that implies a second way to “configure” the same subject.

### Missing the core subject under test

**Mistake:** Naming the actor, the mechanism, or one part as the subject. The tree then hangs contexts off the installer, the annotation, or the path, and you never see the thing the examples are actually about.

**Example:** Installer specs kept opening `an installer deploying to an IDE path`, and a Guidance context that listed skill, MCP, and rules annotations. The subject under test is the installed CDD toolset. Guidance is one part of that toolset. Instructions and rules are parts of Guidance. Installed, and to a path, are states of the toolset.

**What should have happened:** Name the core subject first. Then name its subcomponents. From each subcomponent, derive the nested contexts (what it is made of), the events (what has already happened to it), and the expectations (what you can observe).

```
an agent toolset                          ← subject
  with operations annotated for installation   ← subcomponent
    that are annotated as skills and commands
      it should write a skill file for each of them
  that is a Guidance toolset              ← subcomponent
    with instructions
    with rules
  that has been installed                 ← event on the subject
    to a path                             ← where that event landed
      that has been cleansed
        it should remove the published skill
```

Do not open a new describe for the installer, the path, or the annotation when those are a state or a part of the same subject.

---
