# Graph rule validation

**Generated:** 2026-12-05 21:43:08 UTC
**Project:** abd-context-driven-delivery
**Action:** validate (graph JSON + AI rules)

**Graph sources:**
- `C:\dev\abd-context-driven-delivery\.sessions\main\graph.json`

## Summary

**Total graph violations:** 685
**Rules with graph hits:** 19
**Candidates for the judge to read:** 3279. A rule that requires a judge listed each; none is a violation until the judge reads it and fails it.
**Accepted violations left out:** 7. A person accepted them as they are, in `.context/violations-accepted.json`; do not report them again.
**AI rules in scope:** 1

## Rules

Each rule names where its text is kept, then any graph scanner hits (`**[graph rule]**`). The judgment is appended after the rules, in the shape the Validate action gives (`cdd_guidance/actions/validate/validate.md`, step 6). A hit marked `**CANDIDATE**` comes from a rule that requires a judge: its check only lists places to read, so read each and fail the rule only where the reading finds it broken.

### `increase-reuse-per-story`

Rule text: [clean_engineering/clean_engineering.md:380](C:\Users\jeffa\.cdd\runtime\cdd_guidance\practices\clean_engineering\clean_engineering.md#L380)
