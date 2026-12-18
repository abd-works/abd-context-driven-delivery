---
name: bdd
description: >-
  Behavior-driven development turns domain vocabulary into passing tests.
---

Guide this action so the output conforms to this schema.

[spec]

spec:
  fidelity: behavior
  identity: string
  name: string
  descriptions: [description]
  where:
    - the outermost describe is the subject
    - order follows the usage story
  rules:
    - observable-behavior
    - domain-practice-alignment
    - usage-order-behaviors
    - shared-describe-subject
    - full-surface-coverage
    - framework-syntax
    - layer-isolation

description:
  fidelity: behavior
  identity: string
  name: string
  sequential_order: number
  belongsTo: spec
  class_links?: [string]
  alignsWith?: [class]
  contexts?: [context]
  observations?: [observation]
  where:
    - plain-English subject, state, or observable condition
    - a describe nested in another is read as a context of it
    - alignsWith is the class it describes, linked on the line under its own, else the imported class its words name
    - sibling describes are mutually exclusive
    - reading this describe through each nested that and with to it should is one sentence
  rules:
    - describe-is-subject-not-internal
    - describe-is-plain-english
    - domain-practice-alignment
    - observable-behavior

context:
  fidelity: behavior
  identity: string
  name: string
  sequential_order: number
  belongsTo: [description | context]
  contexts?: [context]
  observations?: [observation]
  where:
    - its name opens with that or with
    - that names an enabling event or condition already true
    - with names a standing condition
    - a nested context is a precondition of the observations under it
    - setup under the label establishes the state the label names
  rules:
    - state-not-when
    - nest-by-enabling-events
    - context-setup-expresses-state
    - context-sharing
    - describe-is-subject-not-internal
    - describe-is-plain-english
    - observable-behavior
    - no-implementation

observation:
  fidelity: behavior
  identity: string
  name: string
  sequential_order: number
  belongsTo: [context | description]
  demonstrates?: class
  invokes?: [operation | property]
  scenario_links?: [string]
  specifies?: [scenario]
  where:
    - one observable outcome a stakeholder can verify
    - behavior fidelity is a signature with no assertion body
    - demonstrates is the class whose public effect this observation proves
    - invokes is the operation or property the call surface exercises
    - invokes lists what the nearest enclosing setup calls first, then what the observation's own body calls or reads
    - realization fidelity draws invokes, each followed through the clean engineering model's interactions for that operation
    - specifies is the story scenario this observation makes executable, linked on the line under its own
  rules:
    - observable-behavior
    - full-surface-coverage
    - no-implementation
    - hierarchy-preservation
    - one-assertion-per-test
    - one-signature-at-a-time
    - red-then-green
    - minimum-green
    - code-minimalism
    - oo-api-design
    - honors-documented-surface-contracts
    - scan-fixture-pair

behavior — Define BDD signatures — describe/it names for every observation, no test bodies.

Use MCP tool: `bdd-behavior()`

realization — Expand each agreed `it should` into the domain call graph that executes that observation — sketch fidelity only (signatures and collaborator calls, no bodies). Notation matches `@clean_engineering` **model** interactions (`->` outbound, `<-` return). This fidelity does not restate GWT scenarios; it traces the describe/`that`/`with` tree already fixed at **behavior**.

Use MCP tool: `bdd-realization()`

development — Implement BDD tests with production code.

Use MCP tool: `bdd-development()`

hardening — Make the release ready for production: run every BDD spec as a regression, test by hand where the specs are thin, and turn each defect found into a spec.

Use MCP tool: `bdd-hardening()`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
