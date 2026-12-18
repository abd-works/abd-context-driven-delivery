---
name: clean-engineering
description: >-
  Structure the problem into independent modules with small public interfaces, substantial hidden functionality, and one-way dependencies.
---

Guide this action so the output conforms to this schema.

[module | package]

module:
  fidelity: modules
  id: dotPath
  name: string
  stereotypes?: [string]
  participants: [module | package | class | operation]
  dependsOn?: [module]
  usedBy?: [epic]
  where:
    - id is the name slugs from the root module to this module, joined by dots
    - name is a domain noun or a path
    - a nested module shares a base seam or is a sub-system
    - at most 40% of classes are public
    - dependencies flow one way, with no cycle
    - seam terms are what a caller types
    - purpose opens with the job a caller hires it for
  rules:
    - vocabulary-traces-to-source
    - do-not-invent-terms
    - do-not-invent-parallel-object-models
    - domain-nouns-only
    - named-seam-and-constraint
    - high-cohesion
    - no-module-per-class
    - single-boundary
    - deep-module
    - abstraction-focus
    - purpose-before-mechanism
    - public-seam-only
    - use-typed-signatures
    - general-purpose-surface
    - temporal-independence
    - seam-names-current-code
    - one-way-deps
    - depend-toward-stability
    - extensions-live-with-the-domain
    - low-coupling
    - layer-separation
    - missing-module-context
    - language-modules-one-section
    - modules-not-model-blocks
    - limit-module-file-lines
    - keep-module-files-maintainable
    - limit-average-class-complexity
    - limit-modules-importing
    - limit-copied-code-blocks
    - increase-reuse-per-story

package:
  fidelity: modules
  id: dotPath
  name: string
  belongsTo: module
  participants: [class | package | module]
  where:
    - id is the module id, then this package name, joined by dots
    - a package groups classes inside a module
  rules:
    - do-not-invent-parallel-object-models
    - one-way-deps
    - depend-toward-stability
    - layer-separation
    - merge-one-class-packages

unreadableSource:
  fidelity: code
  id: dotPath
  where:
    - id is the path of a source file its language cannot parse, so it holds no module and no class of its own
    - it goes once the file parses
  rules:
    - source-parses

class:
  fidelity: model
  id: dotPath
  name: string
  belongsTo: module
  stereotypes?: [string]
  description?: string
  baseClass?: class
  dependsOn?: [class]
  relationships?: [relationship]
  demonstratedThrough?: [example | observation]
  participants?: [operation | property]
  concepts?: [concept]
  where:
    - id is the module id, then this class name, joined by dots
    - a class exists when a property, an instance, and a subtype do not fit
    - a subtype works wherever the base is used
    - collaborators arrive through the constructor
    - behavior sits on the object that owns the invariant
    - one reason to change
  rules:
    - model-modules-follow-the-partition
    - class-not-property-instance-or-subtype
    - no-prototype-swapping
    - keep-classes-single-responsibility
    - shape-classes-around-resources
    - put-logic-on-the-owning-resource
    - hold-state-on-the-object-not-in-parameters
    - hide-inner-details
    - use-explicit-dependencies
    - external-system-interface-is-one-way
    - use-intention-revealing-names
    - use-consistent-naming
    - one-canonical-model-document
    - no-redundant-relationship-paths
    - missing-module-context
    - language-modules-one-section
    - modules-not-model-blocks
    - prefer-class-operations
    - limit-comments
    - do-not-invent-parallel-object-models
    - layer-separation
    - extensions-live-with-the-domain
    - write-interactions
    - limit-class-complexity
    - limit-class-methods
    - keep-class-methods-sharing-data
    - limit-class-coupling
    - limit-class-response
    - delete-unused-classes
    - check-use-the-graph-cannot-see
    - connect-disconnected-classes
    - gather-members-by-concept
    - write-members-under-the-divider

concept:
  fidelity: model
  id: dotPath
  name: string
  belongsTo: class
  groups?: [operation | property]
  where:
    - id is the class id, then this concept name, joined by dots
    - name is the class's responsibility bullet the members serve
  rules:
    - gather-members-by-concept

relationship:
  fidelity: model
  id: dotPath
  kind: "composition" | "aggregation" | "association"
  target: class
  cardinality?: string
  where:
    - id is the class id, then kind, then the target class name, joined by dots
    - composition when the part has no identity outside the owner
    - aggregation when members keep their own identity
    - association when both sides stay independent
    - one canonical link per participant

operation:
  fidelity: model
  id: dotPath
  name: string
  belongsTo: class
  parameters?: [parameter]
  returnType: class | string
  body?: string
  invokes?: [operation | property]
  invokedBy?: [step | observation]
  invariants?: [invariant]
  where:
    - id is the class id, then this operation name, joined by dots
    - 0..3 parameters on a domain operation (self not counted)
    - one job
    - body under 20 statements
    - a state change returns the record or a failure named after the rejected rule
    - interactions call a named public operation on a collaborator
  rules:
    - keep-operations-single-responsibility
    - limit-operation-parameters
    - avoid-vague-parameter-names
    - errors-out-of-existence
    - refuse-unreadable-input
    - state-change-returns-record-or-named-failure
    - domain-exception-carries-context
    - write-invariants
    - write-interactions
    - prefer-instance-operations
    - keep-operations-small-focused
    - simplify-control-flow
    - use-exceptions-properly
    - never-swallow-exceptions
    - limit-comments
    - provide-meaningful-context
    - no-legacy-api-after-refactor
    - hide-inner-details
    - put-logic-on-the-owning-resource
    - use-property-not-accessor
    - eliminate-duplication
    - hold-state-on-the-object-not-in-parameters
    - use-consistent-naming
    - limit-paths-through-a-function
    - keep-functions-readable
    - limit-function-lines
    - delete-unused-operations
    - check-use-the-graph-cannot-see
    - make-module-only-operations-private

property:
  fidelity: model
  id: dotPath
  name: string
  belongsTo: class
  type: string
  value?: string
  hasType?: [class]
  invokes?: [operation | property]
  invariants?: [invariant]
  where:
    - id is the class id, then this property name, joined by dots
    - hasType is each class its type names, both classes of a list of orders or payments
    - a derived property takes no owner or state parameter
    - a relationship stereotype on the property copies onto relationship.kind
  rules:
    - use-property-not-accessor
    - hide-inner-details
    - keep-operations-small-focused
    - delete-unused-operations
    - check-use-the-graph-cannot-see
    - simplify-control-flow
    - use-exceptions-properly
    - never-swallow-exceptions
    - refuse-unreadable-input
    - limit-operation-parameters
    - write-interactions
    - limit-paths-through-a-function
    - keep-functions-readable
    - limit-function-lines

parameter:
  fidelity: model
  id: dotPath
  name: string
  belongsTo: operation
  type: string
  default?: string
  where:
    - id is the operation id, then this parameter name, joined by dots
    - default is the value a caller who leaves the parameter out gets, as its code writes it
    - the name says what the caller supplies
  rules:
    - avoid-vague-parameter-names
    - use-typed-signatures
    - use-intention-revealing-names

invariant:
  fidelity: model
  id: dotPath
  text: string
  belongsTo: [operation | property]
  where:
    - id is the owner id, then this text slug, joined by dots
    - a must, never, always, before, or after about this object's own state
  rules:
    - write-invariants
    - limit-comments
    - write-interactions

modules — Partition a problem into independently understandable units — name each unit, its public seam, and its one-way dependencies.

Use MCP tool: `clean-engineering-modules()`

model — Design the classes of the code before any body is written: each class's public operations, the state it holds, and how classes relate.

Use MCP tool: `clean-engineering-model()`

code — Write working production code — real persistence, services, and UI behind the public seams.

Use MCP tool: `clean-engineering-code()`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
