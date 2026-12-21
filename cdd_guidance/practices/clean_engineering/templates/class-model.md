---
fidelity: [model]
artifact: [ce-domain-model]
format: md
---

# {{Module or bounded context name}}

**Sources / context:** {{story-map · bounded-context-map · sketch paths — read in full}}

**Module:** `{{module-path}}`

{{One paragraph: what this module owns and the job callers hire it for.}}

---

## {{Resource group — aggregate or collaborating cluster}}

{{Why these types belong together. Invariants that span the cluster.}}

```{{language}}
{{resource}} = {{owner}}.{{resource}}               # {{reaching it from the object that owns it}}
{{resource}}.{{read}}                              # {{what this read answers}}
{{resource}}.{{change}}({{arguments}})               # {{what this change does}}
```
<!-- One dot-notation example above every major resource: a class a caller reaches by itself. Show reaching it from its owner, its main reads and each change it makes, with a # comment on what each line answers. Put it above the package's cards instead when several of its classes are reached together. -->

### **{{ClassName}}** <<{{Stereotypes}}>>

The *{{ClassName}}* is {{what it is for, told from the class: the job a caller hires it for}}. The {{ClassName}} {{how it works at a high level, and which classes it works with: who does what to whom}}.

The {{ClassName}} {{the states it moves through: what it is created from, its starting status, and each way it ends}}.

- **{{Responsibility}}.** The {{ClassName}} {{does this, in plain English; behaviour that serves the same responsibility stays in this one bullet}}. {{Where it needs another class: the {{ClassName}} asks the *{{OtherClass}}* to {{do its part}}, and stops there.}}
- **{{Responsibility}}.** The {{ClassName}} has a *{{PartClass}}*, calculated from {{what}}; {{where a value it calculates goes once it is done with it}}.

+ {{ClassName}}({{constructor parameters}})
	// {{what creates it}}
------

// {{ClassName, its own identity first: only when the class serves more than one concept; a class with one concept writes no // heading at all}}
+ {{propertyName}}: {{Type}}
	// {{an invariant this property keeps, or why it exists}}

// {{Responsibility, as its bullet names it}}
+ << {{composition | aggregation | association}} >> {{collaborator}}: {{Type}}
+ {{operationName}}({{parameters}}): {{ReturnType}}
	// {{constraint or outcome — use -> named failures when a rule rejects the act; an operation's notes come before its interaction lines}}
	// {{a call on another class links to that class's heading, which is how the graph knows the class; a call on its own class writes the operation alone}}
	-> [{{Collaborator}}]({{model document}}#{{collaborator heading anchor}}).{{operation}}

// {{Responsibility, as its bullet names it}}
+ {{stateChangingOperation}}({{parameters}}): {{ReturnType | DomainEvent}}
	// state change on this resource; submit the domain event when other aggregates or contexts must react
	-> [{{EventPublisher | Repository}}]({{model document}}#{{its heading anchor}}).{{publish | save | update}}

**Invariants**

- {{must / never / always — a rule no single member governs; one a single member governs is a `//` line under it}}

**{{ClassName}}Repository** «Repository»

------
+ {{roots}}: Collection<{{ClassName}}>
----
+ {{create | load | update}}({{parameters}}): {{ClassName}}
	// only on a root a repository keeps: the block is a class of its own, drawn as its own card and written as its own class in code

---

## Event map

| Event | Emitted by | Operation | Consumed by |
|-------|------------|-----------|-------------|
| {{PastTenseEvent}} | [{{ClassName}}](#{{its heading anchor}}) | {{operation that builds and submits it}} | [{{Consumer class}}](#{{its heading anchor}}), {{external intake}} |
