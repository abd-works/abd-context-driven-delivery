# Schedule L review — Paradise / Parallel Wireless Cayman Turnkey Agreement v2.0

**Scope:** Schedule L (BSS development and functional deliverables) and Appendices L1–L3, with the parts of Schedule A they rely on (milestones, MVP1, Plan B, acceptance).

**Lenses:**
- ABD delivery and risk practice:
  - risk categories (value, technical, delivery);
  - agile vendor contracting options;
  - velocity and metric guidance;
  - delivery governance.
- Context Driven Delivery (CDD), which builds in this order:
  1. story map;
  2. scenarios with examples;
  3. bounded contexts and domain model;
  4. executable acceptance tests;
  5. code.

  CDD also traces every step and stubs external systems at their real contract.

**Source text:** `markdown/Paradise Parallel Wireless Cayman Turnkey Agreement - Version 2.0.md` (Schedule L starts at PDF page 143).

---

## 1. Bottom line

Schedule L is strong on **control and remedies**:
- Paradise owns the backlog and the configurable layer.
- Every function must be available as an API and every state change as an event.
- Tests trace to requirement IDs.
- Shortfalls carry forward, and there is an escalation ladder.

It is weak on **shared understanding before build**:
- **The architecture is undefined at signing.** All six BSS figures are R0 "reference only" and marked *FIGURE UPDATE REQUIRED*.
- **Scope lives in an external spreadsheet.** Its rows may not be at a fidelity that can be tested.
- **Who writes the stories is unclear.** Paradise owns business rules and acceptance criteria, but the Supplier writes the stories.
- **The delivery measure can be gamed.** It is 85% of *sized* scope, using sizes agreed again each sprint.

Most of the contract's risk controls fire **after** something goes wrong: shortfalls, escalation, B.4 remedies, Plan B. Few of them reduce the chance of it going wrong. CDD's main contribution is to move agreement earlier, from requirement rows to examples and models agreed before build.

---

## 2. Architecture requirements (L.2, L1.1, L1.2, L3)

### What is right

| Requirement | Clause | Why it is right |
| --- | --- | --- |
| Headless: Paradise controls channels, CX and configurable business logic | L.1 | Matches Paradise's own channel apps (pml-web) |
| Every UI function available as a documented API, and every state change a subscribable domain event | L1.2 | Nothing is locked inside vendor screens; this survives upgrades |
| TM Forum Open API and information-model conformance; conformance is not a chargeable customisation | L1.2 | A common language between the channel and the BSS |
| Business logic sits in a configurable layer that Paradise can edit and that survives upgrades, proven by automated config tests plus a witnessed unaided change | L1.2, L2 | Objective and repeatable proof |
| Paradise owns its integration code and may edit it without a change request | L1.2 | Removes a common lock-in |
| 180 days' notice of a breaking change, with the old interface supported until migration is approved; versioned OpenAPI and error and event catalogues each release | L3 | Good interface lifecycle hygiene |
| SMS through Paradise's SMSC, with no hidden aggregator | L1.2 | Removes a hidden dependency |

### Gaps and risks

| # | Risk | Evidence | ABD / CDD view | Suggested change |
| --- | --- | --- | --- | --- |
| A1 | **Architecture not agreed at signing.** The bounded contexts and the responsibility boundary between Paradise channels and the BSS are open. | L1.1: all figures R0, "pending written approval", each with a *FIGURE UPDATE REQUIRED* note (headless scope, actual components, failure, retry, rollback, outage and reconciliation all missing) | CDD draws the **bounded-context map and domain model before build**. Left open, the vendor's native product model becomes the architecture by default. | Add an **Architecture Baseline milestone** to A3 before MVP1 build, gated by Paradise approval: a bounded-context map (who owns customer, account, catalog, order, subscription, usage, payment, identity), a domain model per context, and an L3 skeleton. Make figures L-1 to L-6 deliverables of that gate. |
| A2 | **TMF conformance is unbounded.** It covers whatever TMF API is "applicable to each contracted BSS function", with versions current at delivery. | L1.2 | Vague conformance is argued at acceptance, not at design. | Name the TMF API set per context in L3 at the baseline (for example TMF620/622/629/632/635/637/654/666/670/676/678/679/680/681), pin the versions, and require conformance-test evidence (CTK) per release. |
| A3 | **"Every state change as a domain event" has no event model.** | L1.2 | An event catalogue without a domain model becomes a list of table triggers. | Derive events from the agreed domain model (aggregate × operation). The catalogue must name the aggregate, the event, its payload schema and ordering or idempotency. |
| A4 | **The boundary of "business logic" is undefined.** Which rules must be configurable versus product code? | L1.2, L2 (proven only at MVP1) | Late discovery: if a rule turns out to need code, it becomes a change-order dispute right at MVP1. | Classify each L1 rule row as config or code at the Architecture Baseline, and prove configurability early with a spike on 3–5 representative rules, not only at MVP1. |
| A5 | **No sandbox or contract stubs for Paradise's channel teams.** Paradise builds headless channels against the BSS, but the contract gives them nothing to build against until the integrations exist. | L1.2, L3 | CDD stubs each external system at its **real contract** so the channel tests stay honest (`system-stubs-domain-real`). | Supplier provides a **developer sandbox and contract stubs** generated from the L3 OpenAPI specs within N weeks of each L3 entry's approval, kept in sync each release, plus consumer-driven contract tests run in Supplier CI. |
| A6 | **The riskiest flows are the least specified:** charging outage behaviour, cached entitlements, duplicate or lost charges, activation rollback and reconciliation. | Figures L-3, L-5, L-6 | ABD: prioritise the riskiest elements first (technical risk). | Put these flows first in A3 sequencing, as a **walking skeleton** (channel → BSS → network → charging → reconciliation) delivered before broad functional build. |
| A7 | **Who owns the design is split.** Paradise maintains requirements and acceptance criteria; Supplier owns every technical design and stays accountable "despite Paradise review". | L.2 | Legally clean, but in practice Paradise's review is on the critical path, and the Supplier will claim delay from slow reviews. | See D7: Paradise turnaround commitments. |

---

## 3. Delivery approach (L.1, L2, Schedule A)

### What is right

- **Paradise owns the backlog, with visibility.** A rolling backlog, no fixed long-term roadmap, and a quarterly roadmap view of the core product.
- **A dedicated cross-functional team.** At least 5 FTE, at least half of them senior, not diluted by other customers, with Key Personnel controls.
- **Releases at least monthly.** Each working release is checked against agreed completion criteria. Paradise may defer a deployment without waiving delivery.
- **Ring-fenced enhancement capacity.** Baseline, defects, operations and migrations do not consume the enhancement capacity.
- **Test traceability.** Every automated test traces to an L1 or L2 ID. Paradise approves the test definitions, which must cover the main, exception and edge paths. Nothing counts as delivered until its tests pass.
- **A UX gate on objective criteria.** WCAG 2.2 AA and the core journeys must complete; SUS and SEQ scores are advisory.
- **Early failure has a fallback.** MVP1 is followed by a cure period and a Plan B cutoff calculated from the evidenced lead time to an alternative.
- **A separate operations team.** 3 FTE, with 24/7 cover for customer-blocking issues, which cannot be drawn from the build team.

### Gaps and risks

| # | Risk | Evidence | ABD / CDD view | Suggested change |
| --- | --- | --- | --- | --- |
| D1 | **A hybrid contract puts nearly all risk on the Supplier:** fixed price, fixed scope and fixed date for the Baseline, with "no limit on team size". | L.1 Build phase; L1 "every requirement is contracted scope… priority labels do not permit deferral" | ABD's *Agile Vendor Contracting Options*: fix time and cost and flex scope, or fix the price per feature, or scope under T&M then fix the price. Fixing all three invites a risk premium, defensive "is it Baseline?" disputes, and change-order friction. | Keep the fixed price, but add a **scope-flex mechanism** for Baseline rows that are not MVP1-critical (swap like-for-like by size), and widen the Defect / Baseline / Enhancement examples, which are only three each today. |
| D2 | **The 85% delivery measure can be gamed.** It uses sizing re-agreed every sprint. | L.1 Release cadence | ABD's metrics guidance: velocity is a planning tool, not a contractual target, and inflation follows when it is enforced. | Fix a **reference-story catalogue** at the Architecture Baseline and size against it. Report forecast accuracy, the count of L1 rows accepted with passing tests, and escaped defects alongside the 85% measure. |
| D3 | **Who writes stories and acceptance criteria is contradictory.** L.1 has the Supplier break items into stories with acceptance criteria. L.2 and L1 have Paradise's BSS Design Lead own the business rules and acceptance criteria. | L.1 "Paradise-unused capacity"; L.2 | CDD: the product side owns **scenarios with concrete examples**; the delivery side turns them into executable tests and code. Whoever writes the examples controls scope. | Say it plainly: Paradise owns scenarios and examples (Given/When/Then with data) for each L1 row; Supplier owns the automation and technical design; Supplier may propose scenarios for Paradise's approval. |
| D4 | **Traceability stops at the requirement row.** Rows in a spreadsheet are coarse, and "objective pass criteria" are only as good as the row. | L1 baseline workbook; L.1 Test traceability | CDD traces story → scenario → acceptance test → code, all executable, as living documentation. | Make **executable specifications** (scenario files in a repo Paradise can read) the contractual acceptance artefact, linked to L1 IDs. Run them in CI on every release, and include them in the escrow and exit package. |
| D5 | **The requirements baseline may not be at testable fidelity.** The workbook (`Cayman_BSS_Requirements_v1.0.xlsx`, 19 Oct 2026) defines the whole scope. | L1 | ABD risk practice treats ambiguity in scope as delivery risk. | **Before signing**, take the MVP1 rows to scenario fidelity and have the Supplier confirm them as testable. For the rest, require a fidelity review by the A3 date, with disputes resolved under K and not at acceptance. |
| D6 | **No Definition of Ready, and refinement capacity is unstated.** "Ready" just means prioritised; the Supplier must flag missing inputs within 5 Business Days. | L.1 | A weak Ready leads to the capacity carry-forward disputes the contract tries to prevent. | Define Ready: scenarios agreed, dependencies identified, sized against the reference catalogue. State whether discovery and refinement come out of the 5 FTE. |
| D7 | **Paradise is on the critical path with no commitments.** The BSS Design Lead maintains L1 and L2, approves test definitions, figures and every sprint forecast, and reviews MVP1. That is a single point of failure. | L.1, L.2, L1, L2 | ABD delivery risk includes the client's own capacity. | Give Paradise approval-turnaround commitments (for example 5 Business Days), name a delegate or a small design authority, and record approval latency in K reporting so delay claims can be checked. |
| D8 | **There is no early integrated proof before MVP1.** Monthly releases apply from the Effective Date, but the first contractual end-to-end proof is MVP1. | Schedule A, A.1; L2 | ABD: deliver iteratively and retire the riskiest work early (MMFs that validate risks and assumptions). | Add a **walking-skeleton milestone** (see A6) and a monthly demo of the executable specifications in a Paradise-accessible environment, with results in the K report. |
| D9 | **Product-owner roles may conflict.** The Supplier's Key Personnel includes a "product owner", while Paradise controls priorities. | L.1 Key Personnel | Two product owners blur accountability. | Rename the Supplier role (for example "delivery product manager"), or define it as the owner of how backlog items are realised, not of priority. |
| D10 | **Acceptance is big-bang.** There is a single global Commercial Acceptance certificate, and the first payment comes at Commercial Acceptance. | Schedule A, phase 4; B.2 | Strong leverage for Paradise, but heavy Supplier cash exposure: a risk of Supplier distress and of short cuts late in the programme. | Consider financial health covenants or step-in rights (check Schedules B and H), or a small, retained, evidence-based payment on MVP1 to lower the incentive to cut corners. |

---

## 4. Have the right risks been identified?

The contract handles these well: capacity shortfall, missed cadence, key-person loss, interface breaking changes, configurability not surviving upgrades, MVP1 failure (Plan B), operational turnaround, UX accessibility, and vendor lock-in on integrations.

These are **missing or under-addressed**:

| Risk | Category (ABD) | Where to address |
| --- | --- | --- |
| Architecture and boundaries not agreed before build (A1) | Technical | A3 Architecture Baseline gate |
| Requirements rows not testable (D5) | Value / Delivery | Fidelity review before signing (MVP1 rows) |
| Who specifies acceptance (D3) | Delivery | L.1 / L.2 wording |
| Measure gaming (D2) | Delivery | Reference-story catalogue; outcome metrics |
| Paradise review capacity and approval latency (D7) | Delivery (client-side) | Turnaround commitments; K reporting |
| Channel teams blocked without a sandbox or contract stubs (A5) | Technical / Delivery | L3 sandbox and contract-test obligation |
| Riskiest flows sequenced late (A6, D8) | Technical | Risk-first A3 sequencing; walking skeleton |
| Supplier financial stress from back-loaded payment (D10) | Commercial | B.2 / H review |

---

## 5. Recommended changes, in priority order

1. **Architecture Baseline gate in A3**, before MVP1 build and approved by Paradise. It covers:
   - the bounded-context map and domain model;
   - an L3 skeleton naming the TMF APIs and their versions;
   - each rule classified as config or code;
   - a reference-story catalogue;
   - figures L-1 to L-6 completed.
2. **Executable specifications as the acceptance artefact.** Paradise owns the scenarios and examples; the Supplier automates them; they run in CI, trace to L1 IDs, and are included in escrow and exit.
3. **Walking skeleton first:** charging, activation and reconciliation, including the outage and rollback paths.
4. **Developer sandbox and contract stubs** generated from the L3 specs, plus consumer-driven contract tests.
5. **A fidelity check on the MVP1 rows of the workbook** before signing.
6. **Paradise turnaround commitments and a design-authority delegate.**
7. **Delivery measure reform:** sizing against the reference catalogue, with forecast accuracy, accepted L1 rows and escaped defects reported.
8. **Fix the wording** on product-owner roles, Definition of Ready and refinement capacity.

---

## Sources

- **Agreement:** Schedule L, Appendices L1–L3, and Schedule A §A.1–A.2 (converted markdown, pages 25–28 and 143–160).
- **ABD content hub (Pinecone `abd-answers`):**
  - *Agile Vendor Contracting Options* (BDO);
  - *Lean-Agile Accelerated Delivery — Types of Risk* (Scotiabank training);
  - *Agile Target Operating Model — risk mitigation* (CPAO);
  - *Agile Team Maturity Framework — KPIs* (velocity variance);
  - *ACL Reference Slides — Uses of Velocity*;
  - *Story Writing Training — Traceability*;
  - *Module 7 Story Exploration — MMFs validating risk*;
  - *ABD RPRA — Systematic Delivery Governance*.
- **CDD:** `abd-context-driven-delivery` practices: stories (story map, scenarios, acceptance tests), DDD (bounded context, model, tactics), clean engineering, and the acceptance-test rule `system-stubs-domain-real`. Pinecone holds little CDD content, so these come from the framework itself.
