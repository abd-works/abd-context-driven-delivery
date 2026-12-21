---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Compare An E2E Run With The Accepted Walk

#### Scenario: Compare a run from a runtime whose report tool holds no packages

> Test: heavy: harness/e2e_review/e2e_review_heavy_spec.py 'the e2e review's report tool' › 'in a folder that holds no packages' ('should answer the run's summary', 'should leave its packages installed for the next command'); › 'with a command that fails' ('should be refused with the line that names the error, not Node's version').

*Given* the cdd server serves from a ++pinned runtime++ whose ++report tool++ holds no packages
*When* the agent lists the changed pairs of a sub-epic's run with `e2e-review.changed_pairs`
*Then* the ++report tool++ installs its packages from its package-lock and answers the run's changed pairs
  *And* the next command finds the packages installed and installs nothing
  *And* a command that fails is refused with the line of Node's output that names the error, never only Node's version
