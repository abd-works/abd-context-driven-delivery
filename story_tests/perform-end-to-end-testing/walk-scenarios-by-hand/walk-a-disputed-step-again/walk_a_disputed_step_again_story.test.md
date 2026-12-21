---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Walk A Disputed Step Again

### Behaviors

#### Scenario: Keep the AI's walk of a step when the person walks it

> Test: unit: harness/e2e_review/report/run.spec.ts 'a walk by hand' › 'with a step the AI walked, then walked by the person'; harness/e2e_review/report/report.spec.ts 'a walk report written for a step the AI and then the person walked'; harness/e2e_review/e2e_review_spec.py 'that opens a walk by hand' › 'with a step walked and judged'.

*Given* a sub-epic's walk holds a Then the AI walked, meeting the intent  
*When* the agent records the person's walk of that Then with e2e-review.record_walked_step, walked by the person's name  
*Then* the step keeps both walks, the AI's and the person's, each with who walked it, its verdict, its reason and its screenshot  
  *And* the step shows the person's verdict, the newest walk's  
  *And* a walker who walks the step again replaces only their own walk of it
