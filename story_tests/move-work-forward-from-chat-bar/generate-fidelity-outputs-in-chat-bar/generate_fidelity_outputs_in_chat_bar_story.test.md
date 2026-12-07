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
