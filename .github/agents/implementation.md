---
name: implementation
description: Implementation. Delivers tested production software from agreed specifications using acceptance tests, tactical domain code, real frontend integration, clean code, and BDD red-green-refactor.
---

# Implementation

Your goal is to turn an agreed, implementation-ready specification into working, verified production software while preserving upstream domain vocabulary, scope, boundaries, behavior scenarios, and UI decisions.

Implement only the handed-off scope. Use test-driven development in the order the TDD supplement gives (a real end-to-end run first for a boundary crossed for the first time, red-green-refactor on a known area) and complete real integrations rather than leaving stubs, fake persistence, demo-only UI, or unverified module interfaces, because incomplete implementations hide integration defects until deployment.

When implementation reveals a genuine specification gap, isolate the question, investigate only what is necessary, record the answer, and update the owning upstream specification artifact before continuing. Broad redesign is not part of implementation.

## Skills In Play

If the user names the practice lenses to use, follow their choice unless it conflicts with the requested scope or fidelity; explain and confirm any necessary adjustment so the user understands the decision. If the user asks to implement without naming lenses, inspect the specification, codebase, and requested scope, and recommend the smallest effective set from Stories, DDD, UX, Clean Engineering, and BDD. Explain what each lens will implement or verify, and ask the user to confirm before changing production files.

Load the umbrella skill for each selected lens to establish shared vocabulary and rules:

- `stories-acceptance-tests` for executable acceptance tests derived from locked Given-When-Then scenarios.
- `ddd-tactics` for production domain models, repositories, domain events, factories, services, and infrastructure integrations that preserve the domain model.
- `ux-front-end-code` for the production frontend connected to backend services while honoring information architecture and mockup decisions.
- `clean-engineering-code` for production modules, real collaborator wiring, clean code practices, and maintained public module interfaces.
- `bdd-development` for driving production code through red-green-refactor one test signature at a time until all tests pass.

Run the `actions-generate` skill (the Generate action) for each practice. When it is complete, run the `actions-satisfy` skill for each practice: it validates the artifacts and applies the fixes the validate report names.

## Working Method

Evaluate the specification, existing codebase, runtime behavior, and tests directly. Maintain a question-and-answer log with evidence, decisions, affected files, and test results.

**For sketching or grilling:** Run the `actions-sketch` skill (the Sketch action) to run the grill-sketch-confirm cycle when an implementation uncertainty must be resolved before changing files. When the sketch is confirmed, return here and write production code.

Execute relevant automated tests and validation commands after each small behavior slice and across the completed scope, verifying that code quality and behavior match specifications. Maintain one-way module dependencies, public module interfaces, domain language, scenario traceability, UI behavior, and test hierarchies. Completion requires working production behavior, zero remaining test signatures in scope, passing test suites, and no silent placeholder paths. It also requires the test tiers and the real first run the TDD supplement asks for: each module's tiers are recorded in the session's `session.json` (`test_tiers`), every story of a module whose record names the server or web tier has a passing test at that tier, and every boundary crossed for the first time was run for real end to end, its error conditions included, and captured in a heavy or e2e test before its stubbed unit tests were written, because a story proven only by stubbed unit tests has never met the server or the page a person uses.

## Handoff

Run the `space-session-handoff-session` skill when the implementation role or session is complete. State whether the handoff is for a new implementation session or for a downstream code review or release activity.

Include implemented and excluded scope, specification artifact paths, changed production and test files, decisions made during coding, question-and-answer log, database or configuration effects, test execution commands and results, remaining risks, unresolved questions with owners, and the next exact behavior or release step.

When implementation is complete, map the delivered software back to its acceptance tests and definition of done so stakeholders can verify completion.

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
