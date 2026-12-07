---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Generate Fidelity Outputs In Chat Bar <!-- id:ep-4vunvw -->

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

## Story: Choose Format <!-- id:st-n8ernw -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/guidance-client.ts` | a format chip's press calls `session.toggle_guidance` with part format and the chip's group, such as markdown |
| `space/session/practices/guidance_selection.py` `GuidanceSelection.toggle` | the press selects the format group beside those selected, or no longer, saved in session.json |
| `.sessions/ui-fixes-as-i-use-it/exploratory-testing/defects/pip-1-two-format-toggles-at-once-lose-one.md` | Reported 2026-11-26: two presses on different chips at the same moment kept only one |

#### Scenario: Keep two format presses made at the same moment <!-- id:sc-6zuwwv -->

*Given* checkout-flow's session works on Stories in Discovery, with the markdown chip chosen and the diagram chip not <!-- id:st-3pnd7s -->  
*When* the Person presses the markdown chip on the chat bar while another chat presses the diagram chip on the same session <!-- id:st-x3i109 -->  
*Then* checkout-flow's format chips show diagram chosen and markdown not <!-- id:st-0bh4ty -->  
  *And* the guidance selection's version is raised once for each press <!-- id:st-ygave6 -->

#### Scenario: Refuse a format press no chip stands for <!-- id:sc-xdci7s -->

*Given* checkout-flow's session works on Stories in Discovery, whose chips are diagram and markdown <!-- id:st-fgornl -->  
*When* Claude Code presses the format drawio on checkout-flow's guidance selection <!-- id:st-ip57ev -->  
*Then* the press is refused, naming drawio and the chips diagram and markdown <!-- id:st-rd6zyd -->  
  *But* checkout-flow's guidance selection and its version are not changed <!-- id:st-ylusjt -->

Intended (pip-2, 2026-11-26): as `ticket.choose_formats` refuses a label no chip has; a stage pressed by its title (Discovery) or a practice by any name but its key (Stories) is refused the same way.

#### Scenario: Turn off a format chip that holds a fidelity's only format <!-- id:sc-ttb5iw -->

*Given* checkout-flow's session works on Stories in Discovery, with markdown the only format chosen for the story map <!-- id:st-aptyks -->  
*When* the Person presses the markdown chip off on the chat bar <!-- id:st-xuu9ts -->  
*Then* the markdown chip shows not chosen, the story map keeps markdown chosen, and the generate command the play button runs names no markdown <!-- id:st-kv98vv -->  
  *And* pressing the markdown chip again shows it chosen, and the generate command names markdown again <!-- id:st-7skr24 -->

Intended (issue #144, 2026-12-06; issue #146, 2026-12-07): a chat bar chip, stage or practice always switches when pressed. The session records the chip as pressed, and the play button's command runs on the chips that are on. Each fidelity's formats then follow the chip where they can: a fidelity whose only format is in the group keeps it, since a fidelity always writes in at least one format, and a failure to change a fidelity's formats is logged in session.err and never undoes the press. Leaving out one fidelity's last format by itself, through `FidelitySessionOutput.choose_format` or a board tile's chip, is still refused (*LastFormatLeftOut*).
