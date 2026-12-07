---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Generate Fidelity Outputs In Chat Bar

### Domain terms

- ++overlay++ — a pattern the session has chosen on the chat bar; its graph applies it, and Generate follows its shared rules.
- ++overlays word++ — the `overlays=` word a command names the overlays in, comma separated, beside its `format=` word.

> In steps: ++example++ names a row of a table below.

## Examples

### overlays

| overlay | shared rules open with |
| --- | --- |
| ++lern_domain_driven++ | Whenever you create, alter, or delete a LERN domain module under `src/` |
| ++mern_domain_driven++ | Whenever you create, alter, or delete a domain-module feature package |

## Story: Apply Chosen Overlays To Fidelity Action <!-- id:st-r4a2ap -->

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-11 | "doesnt result in LERN being passed in as a param? shouldnt it?", on `/actions-generate stories-acceptance-tests clean-engineering-code session=... format=python` with LN chosen |
| `harness/chat-ui/pane/hooks/chat-bar/action-button-view.tsx` | `pressAction` adds the format chips' `format=` word to the command |
| `cdd_guidance/patterns/lern_domain_driven/lern_domain_driven.md` | its `## Shared rules` section |

#### Scenario: Name the chosen overlays in the command <!-- id:sc-rokzpx -->

*Given* checkout-flow's session overlays ++lern_domain_driven++ <!-- id:st-zxxqua -->
*When* the Person runs generate on stories-acceptance-tests from the chat bar <!-- id:st-un52nz -->
*Then* the prompt holds the generate command for stories-acceptance-tests <!-- id:st-whlcih -->
  *And* the command ends with overlays=lern_domain_driven <!-- id:st-wmaxv2 -->

Evidence still missing: the chat bar's TypeScript story tests were removed in commit 8c56ab052, so this scenario is checked by eye on the live chat bar.

#### Scenario: Choose the overlays a command names <!-- id:sc-p4qpxt -->

*Given* checkout-flow's session overlays none <!-- id:st-bhlx95 -->
*When* Claude Code generates stories-acceptance-tests with overlays=lern_domain_driven <!-- id:st-lou8op -->
*Then* checkout-flow's session overlays lern_domain_driven <!-- id:st-91zkop -->

#### Scenario: Follow each overlay's shared rules when generating <!-- id:sc-9ir77x -->

*Given* checkout-flow's session overlays ++lern_domain_driven++ and ++mern_domain_driven++ <!-- id:st-9h6vwo -->
*When* Claude Code generates stories-acceptance-tests <!-- id:st-085749 -->
*Then* the instructions name each overlay as a pattern overlay <!-- id:st-l2j5j5 -->
  *And* they hold each overlay's shared rules <!-- id:st-eatkh0 -->

#### Scenario: Generate with no overlay chosen <!-- id:sc-4jo6nd -->

*Given* checkout-flow's session overlays none <!-- id:st-ksyhfy -->
*When* Claude Code generates stories-acceptance-tests <!-- id:st-o7hcnv -->
*Then* the instructions name no pattern overlay <!-- id:st-3cl915 -->

#### Scenario: Judge each overlay's shared rules when validating <!-- id:sc-59uq5x -->

*Given* checkout-flow's session overlays ++lern_domain_driven++ and ++mern_domain_driven++ <!-- id:st-pr9bk0 -->
*When* Claude Code validates stories-acceptance-tests <!-- id:st-pgje40 -->
*Then* the report names each overlay as a pattern overlay <!-- id:st-8o8jhe -->
  *And* it holds each overlay's shared rules <!-- id:st-5pf78a -->

#### Scenario: Validate with no overlay chosen <!-- id:sc-chlks6 -->

*Given* checkout-flow's session overlays none <!-- id:st-92dkxn -->
*When* Claude Code validates stories-acceptance-tests <!-- id:st-xcspal -->
*Then* the report names no pattern overlay <!-- id:st-n973oq -->
