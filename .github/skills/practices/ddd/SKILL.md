---
name: ddd
description: >-
  Build the solution around how the business actually works, in the words the business already uses.
---

Guide this action so the output conforms to this schema.

# DDD extends Clean Engineering (practices/clean_engineering/model/schema.yaml).
# Each ``is:`` line names the CE supertype (or a DDD type that itself extends CE):
#   module → Module (BoundedContext, Aggregate)
#   class → OoadClass (Entity, ValueObject, Repository, …)
#   property → Property (DomainEvent)
# Fidelity: model draws entityRoot, entity, valueObject, and repository (the aggregate view);
# tactics adds domainEvent, domainService, factory, and specification.
# Stereotype markers: model/sketch use <<Repository>>; code may use @repository / @entity on the class.
# Python nodes in nodes.py subclass the same CE model types; graph rules inherit from schema.
# Pattern overlays may use ``is: ddd.entityRoot`` to extend a DDD type.
# Top: a collection of bounded contexts or aggregates is required. Everything below is a def or sub-def.
[boundedContext | aggregate]
boundedContext:
  - fidelity: bounded_context
  - is: module
  - name: string
  - belongsTo?: boundedContext
  - [boundedContext | aggregate]
  - mappedTo:
    [
      - contextMapping:
          - local: aggregate
          - remote: aggregate
          - pattern: "shared kernel" | "customer-supplier" | "published language" | "conformist" | "separate ways"
    ]
aggregate:
  - fidelity: bounded_context
  - is: module
  - name: string
  - belongsTo?: boundedContext
  - root: entityRoot
  - participants:
    [
      entity | valueObject | class | repository | domainEvent | domainService | factory | specification
    ]
  - entityRoot:
      - fidelity: model
      - is: entity
      - name: string
      - belongsTo: aggregate
      - associates?: [entity]
      - identity?: property
  - valueObject:
      - fidelity: model
      - is: class
      - name: string
      - belongsTo: aggregate
  - entity:
      - fidelity: model
      - is: class
      - name: string
      - belongsTo: aggregate
      - associates?: [entity]
  - repository:
      - fidelity: model
      - is: class
      - name: string
      - belongsTo: aggregate
      - accesses: entityRoot
  - domainEvent:
      - fidelity: tactics
      - is: property
      - name: string
      - belongsTo: aggregate
      - producer?: aggregate
      - consumers?: [aggregate]
      - payload?: [property]
  - domainService:
      - fidelity: tactics
      - is: class
      - name: string
      - belongsTo: aggregate
      - worksOn?: [aggregate]
  - factory:
      - fidelity: tactics
      - is: class
      - name: string
      - belongsTo: aggregate
      - creates?: entityRoot
  - specification:
      - fidelity: tactics
      - is: class
      - name: string
      - belongsTo: aggregate
      - judges?: entity | valueObject

# Tactical DDD rules (CE rules still inherited via is: above).
# An aggregate is named for its folder and holds that folder's domain classes.
aggregate:
  rules:
    - every-class-carries-ddd-stereotype
    - domain-concepts-not-technical-names
    - exactly-one-root
entityRoot:
  rules:
    - members-composed-by-root
    - domain-concepts-not-technical-names
    - domain-operations-call-no-repository
    - private-method-naming
    - flaccid-data-object-no-behavior
    - no-orphaned-objects
    - screen-interface-not-a-domain-object
    - one-repository-per-root
entity:
  rules:
    - members-composed-by-root
    - domain-concepts-not-technical-names
    - domain-operations-call-no-repository
    - private-method-naming
    - flaccid-data-object-no-behavior
    - no-orphaned-objects
    - screen-interface-not-a-domain-object
valueObject:
  rules:
    - members-composed-by-root
    - domain-concepts-not-technical-names
    - domain-operations-call-no-repository
    - private-method-naming
    - no-orphaned-objects
    - screen-interface-not-a-domain-object
repository:
  rules:
    - members-composed-by-root
    - domain-concepts-not-technical-names
    - private-method-naming
    - repository-is-collection-lifecycle
    - load-with-identity-in-hand
    - one-repository-per-root
domainService:
  rules:
    - members-composed-by-root
    - domain-concepts-not-technical-names
    - private-method-naming
    - service-is-homeless
    - screen-interface-not-a-domain-object
factory:
  rules:
    - members-composed-by-root
    - domain-concepts-not-technical-names
    - private-method-naming
specification:
  rules:
    - members-composed-by-root
    - domain-concepts-not-technical-names
    - private-method-naming

bounded_context — Draw where language changes — at the level of **business areas, organizational departments, and systems** (or collections of systems that share one model) — then the aggregates that protect invariants inside each context, and the dependency arcs between contexts. A bounded context sits **above** aggregates; it is not one box per aggregate. Names and boundaries are cheap to change here; they are expensive once the model, stories, and code hang off them.

Use MCP tool: `ddd-bounded-context()`

model — Draw the core domain and nothing else: each aggregate's root, the entities and values it owns, the repository that keeps it, the domain operations the business performs on it, and how aggregates depend on one another inside a context and across contexts. Strip out everything technical, so the domain can be discussed, modelled, and simplified as far as it will go before any implementation detail lands on it.

Use MCP tool: `ddd-model()`

tactics — Classify the remaining DDD building blocks the model needs — factories, specifications, domain services, domain events, interfaces to other systems — decide one implementation pattern for each block, then implement the domain against it, preserving every name and boundary from the map and the model.

Use MCP tool: `ddd-tactics()`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
