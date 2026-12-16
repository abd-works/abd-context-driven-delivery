# Context Driven Delivery: Enabling clients to clean, clarify, and transform context into working solutions

- **Context**
  - Business Model
  - User Traction
  - Operating Benchmarks

Collect every source that describes the problem to be solved, the current conditions, constraints, and the intended solution — business, customer, and technology.

Extract documentation. Interview experts.

Parse code, instrument systems, and orchestrate running tests. Categorize and index the material so AI can consume it cleanly.

- **Discovery**
  - Outcome
  - Experience
  - Architecture

Refine context into lower fidelity artifacts that make it easier to align on the overarching solution, catch systemic errors, and avoide failure  cascasding downstream.

Focus on how outcome translate to user journeys,and map those use journey to system behavior

Define enough structure to establish how domaion boundaries and technology modules connect to each

- **Specification**
  - Increment
  - Prototype
  - Reference

Ceate machine executable specifucations; one small slice of the journey at a time.

Refine understanding of the business required to modularize domain validity access, persistence, consistency, and intrgration

Write example driven scenario backed by domain driven operations 

Define / extend rules, templates and transformers that aid ai in generating toward the target tech stack

Generate working UI prototypes that pass all tests.

**Implement**
  - Tests
  - Interface
  - Solution

Build each slice onto the target stack. AI oversees deterministic tools so that the same input produces results that are gaurdrailed by safety and quaility standards.

Automate scenario specifications to cover user, system, and module connecting interfaces

Eval every error, both technical and functional to improve the ai delivery system. Feed results into AI's every growing knowledge repository

- **Hardening**
  - Exploration
  - Regression
  - Readiness

Make the whole release ready for production. Implementation proved each story on its own; hardening looks at the release as one product, wide and deep.

Explore the product for the defects no story's tests were written to find: propose test themes from the evidence, take them from the person, and run tester robots at once, each on its own theme, reporting every defect as it is found.

Run every story's end-to-end tests and judge each screen against the last release's accepted run, so a change made for one story cannot break another unseen.

The release is ready when every theme has its report, every confirmed defect has a test, and every changed screen is judged intended and accepted by the person.


- **Validate**
  - Economics
  - Impact
  - Feasibility

Confirm user impact; dpoes the intended value and observed behave line up.

Confirm the economics, revenue, growth, savings, or profit match the investment

Confirm the solution is feasible. Are costs, risk, and operations meetinh expectation.

Inject all feedback back into the context, so Ai benefts from compunded leanring over time


## Context Driven Delivery Practices

**Product Engineering** — The fundamentals of product engineering have not changed. Ground AI delivery in practices so you can develop artifacts that are easy to drill down and roll up — so the right conversations and the right decisions are supported by the right level of detail — define specifications that also serve as automated tests so context is executed and machine validated, connect outcomes to code in one shared language, and force simplicity from outcome and impact through build and operation.

**Iterate and Learn** — Layer context and limit AI runs to the cognitive load of what humans can absorb; guide, validate, and improve the system.

[Sketch](https://github.com/abd-works/abd-context-driven-delivery/blob/main/cdd_guidance/actions/sketch/sketch.md) engages a person and AI in an interactive probe, grill, illustrate, and align session. Multiple rounds scaffold stories, domain, UX, and more for rapid understanding and feedback.

**Code Is Context** — Managing context is critical. With the right product engineering practices, your code is the primary source of truth for how the business and the technology work — linking, versioning, reviews, and auditing come practically for free.

[Stories](https://github.com/abd-works/abd-context-driven-delivery/blob/main/cdd_guidance/practices/stories/stories.md) generate working code that describes both functional and business logic. Flipping between [documentation](https://github.com/abd-works/abd-context-driven-delivery/blob/main/cdd_guidance/practices/stories/_examples/telco-website/onboard-a-customer/create-customer/create-unconfirmed-user/create_unconfirmed_user_story.test.md) and [code](https://github.com/abd-works/abd-context-driven-delivery/blob/main/cdd_guidance/practices/stories/_examples/telco-website/onboard-a-customer/create-customer/create-unconfirmed-user/create_unconfirmed_user_story.test.ts) is seamless.

**Context Storming** — Define and connect context across product, engineering, and operations. Bring those artifacts into one knowledge graph, in place of scattered docs, tickets, and tribal memory.

Collaboratively build artifacts at the right level of abstraction to support the right level of decision making.

The [knowledge graph](https://github.com/abd-works/abd-context-driven-delivery/tree/main/harness/graph) loads these models and the relationships between them from source: the graph opens from its saved json, reads again the files holding each practice's hierarchy that changed since, reads the other files when a node of theirs is opened or a check names them, and the graph explorer shows it.

- **Stories** — actors, systems, and the interactions that deliver the solution
- **Domain-driven design** — the business concepts and the boundaries that protect them
- **Clean engineering** — modules, contracts, and the code that can be generated and checked
- **Behavior-driven development** — behavior tests written in the language of the domain
- **User experience** — how people move through and act on the solution
