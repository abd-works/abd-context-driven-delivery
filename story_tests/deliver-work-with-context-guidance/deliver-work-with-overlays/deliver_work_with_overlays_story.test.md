---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Deliver Work With Overlays <!-- id:ep-7vcaxr -->

Story map: [Deliver Work With Overlays](../../../.context/story-map.md#e-deliver-work-with-overlays). Session tdd-practice.

**Evidence modes.** *Observed* scenarios hold for stack patterns today (`cdd_guidance/patterns/`, `harness/graph/pattern_overlays.py`, `harness/guidance_actions/guidance_actions.py`). *Intended* scenarios come from the person's request of 2026-11-14 and need an overlay that decorates chosen fidelities, such as ++tdd++, which does not exist yet. Each Intended scenario names the evidence still missing (`flagged-writes-intended-gwt`).

### Domain terms

- ++overlay++ — guidance laid on top of the practices, chosen for a session; today every overlay is a stack pattern registered with `PatternOverlays`.
- ++overlays word++ — the `overlays=` word a command names the overlays in, comma separated (`guidance_actions.py` `GuidanceCommand.from_guidance`).
- ++decorated fidelity++ — a practice fidelity an overlay adds its guidance and rules to (Intended).
- ++overlay shared rules++ — the `## Shared rules` section of an overlay's markdown, such as `lern_domain_driven.md`.

> In steps: ++example++ names a row of a table below.

## Examples

### sessions

| session | overlays at start | kept in |
| --- | --- | --- |
| ++checkout-flow++ | set by each scenario's Given | `.sessions/checkout-flow/session.json` |

### overlays

| overlay | kind | evidence |
| --- | --- | --- |
| ++lern_domain_driven++ | stack pattern | Observed: `cdd_guidance/patterns/lern_domain_driven/` |
| ++mern_domain_driven++ | stack pattern | Observed: `cdd_guidance/patterns/mern_domain_driven/` |
| ++tdd++ | guidance overlay | Intended: requested 2026-11-14, not built |

### decorated fidelities of tdd

| practice | fidelity | instructions slug |
| --- | --- | --- |
| Clean Engineering | code | ++clean-engineering-code++ |
| Stories | acceptance_tests | ++stories-acceptance-tests++ |
| BDD | development | ++bdd-development++ |

### undecorated fidelity

| practice | fidelity | instructions slug |
| --- | --- | --- |
| Stories | story_map | ++stories-story-map++ |

## Story: Select Pattern Overlays For Session <!-- id:st-ty5z4s -->

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-14 | "select pattern overlay(s) for session" |
| `harness/guidance_actions/guidance_actions.py` | `GuidanceCommand.overlays`: no word keeps the session's overlays; an empty word clears them |
| `harness/guidance_actions/guidance_actions.py:238` | an action run with the word chooses those overlays on the session first |

#### Scenario: Choose the overlays a command names <!-- id:sc-ktt7zi -->

Observed.

*Given* checkout-flow's session overlays none <!-- id:st-6r8p3a -->
*When* Claude Code generates stories-acceptance-tests with overlays=lern_domain_driven,mern_domain_driven <!-- id:st-bjt5ec -->
*Then* checkout-flow's session overlays ++lern_domain_driven++ and ++mern_domain_driven++ <!-- id:st-uvgqks -->
  *And* checkout-flow's session.json keeps both among its overlays <!-- id:st-qbs2q1 -->

#### Scenario: Keep the session's overlays when a command names none <!-- id:sc-sekrh8 -->

Observed.

*Given* checkout-flow's session overlays ++lern_domain_driven++ <!-- id:st-0mxhga -->
*When* Claude Code generates stories-acceptance-tests with no overlays word <!-- id:st-66em5g -->
*Then* checkout-flow's session still overlays lern_domain_driven <!-- id:st-dj1g2c -->

#### Scenario: Clear the overlays with an empty overlays word <!-- id:sc-w9l4n9 -->

Observed.

*Given* checkout-flow's session overlays ++lern_domain_driven++ <!-- id:st-x3prfy -->
*When* Claude Code generates stories-acceptance-tests with overlays= <!-- id:st-vygoz8 -->
*Then* checkout-flow's session overlays none <!-- id:st-gpwh0l -->

#### Scenario: Choose a guidance overlay beside a stack pattern <!-- id:sc-qtmuk8 -->

Intended. Evidence still missing: no ++tdd++ overlay exists, and `PatternOverlays` registers only folders holding `practices/`.

*Given* checkout-flow's session overlays none <!-- id:st-v9wnbl -->
*When* Claude Code generates bdd-development with overlays=lern_domain_driven,tdd <!-- id:st-w9m0uo -->
*Then* checkout-flow's session overlays ++lern_domain_driven++ and ++tdd++ <!-- id:st-vfn8k6 -->

## Story: Decorate Practice Fidelity With Overlay Guidance <!-- id:st-ktwtb7 -->

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-14 | "decorate guidelines with overlay guideline (eg TDD is added to CE, Stories, BDD at right fidelities)" |
| `harness/graph/pattern_overlays.py:26` | today a pattern decorates a practice only through `practices/<practice>/model` and `rules`, read by the graph |
| `cdd_guidance/practices/clean_engineering/rules/testing-approach.md` | the test shape ladder, which says `@bdd` and `@stories` refer to it |

#### Scenario: Decorate each fidelity the overlay names <!-- id:sc-trwpum -->

Intended. Evidence still missing: an overlay has no way to name the fidelities it decorates.

*Given* the ++tdd++ overlay names ++clean-engineering-code++, ++stories-acceptance-tests++ and ++bdd-development++ as its decorated fidelities <!-- id:st-k3tqw6 -->
*When* the cdd server registers the tdd overlay <!-- id:st-kag6be -->
*Then* clean-engineering-code, stories-acceptance-tests and bdd-development each list tdd among their overlays <!-- id:st-g9f0az -->
  *And* the Agent goes on to Inject Overlay Guidance Into Fidelity Instructions <!-- id:st-u76gmz -->

#### Scenario: Leave a fidelity the overlay does not name undecorated <!-- id:sc-x8rtar -->

Intended. Evidence still missing: as above.

*Given* the ++tdd++ overlay names ++clean-engineering-code++, ++stories-acceptance-tests++ and ++bdd-development++ as its decorated fidelities <!-- id:st-6cv92w -->
*When* the cdd server registers the tdd overlay <!-- id:st-4z0ote -->
*Then* ++stories-story-map++ lists no overlay <!-- id:st-v0uqyi -->

## Story: Inject Overlay Guidance Into Fidelity Instructions <!-- id:st-1bgd7b -->

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-14 | "inject overlay guidance" |
| `harness/guidance_actions/guidance_actions.py:667` | `inject_rules` injects the listed guidance's rules after an action, not an overlay's |

#### Scenario: Add a decorating overlay's guidance to the fidelity instructions <!-- id:sc-tkx2c1 -->

Intended. Evidence still missing: fidelity instructions hold the practice's words only.

*Given* checkout-flow's session overlays ++tdd++ <!-- id:st-tov363 -->
*When* the Agent loads the ++stories-acceptance-tests++ instructions <!-- id:st-mlzana -->
*Then* the instructions hold the tdd overlay's guidance after the practice's rules <!-- id:st-ccclb4 -->
  *And* they name tdd as the overlay it comes from <!-- id:st-n8zwlm -->

#### Scenario: Leave out an overlay that does not decorate the fidelity <!-- id:sc-w1u1vv -->

Intended. Evidence still missing: as above.

*Given* checkout-flow's session overlays ++tdd++ <!-- id:st-v3f3sm -->
*When* the Agent loads the ++stories-story-map++ instructions <!-- id:st-f5cw91 -->
*Then* the instructions hold no tdd guidance <!-- id:st-0ake41 -->

#### Scenario: Load the practice's words alone with no overlay chosen <!-- id:sc-6dttcd -->

Observed for every fidelity today.

*Given* checkout-flow's session overlays none <!-- id:st-kz2ehz -->
*When* the Agent loads the ++bdd-development++ instructions <!-- id:st-ivziet -->
*Then* the instructions hold BDD's guidance and rules and name no overlay <!-- id:st-fm245f -->

## Story: Generate With Overlay Rules <!-- id:st-0iyg12 -->

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-14 | "generate with overlay rules" |
| `cdd_guidance/actions/generate/generate.py:28` | Generate adds `brief.overlay_rules()` to its instructions |
| `harness/guidance_actions/guidance_actions.py:465` | each overlay's rules open with `## Pattern overlay: {name}` and hold its shared rules |

#### Scenario: Add each chosen overlay's shared rules when generating <!-- id:sc-n7zocs -->

Observed.

*Given* checkout-flow's session overlays ++lern_domain_driven++ and ++mern_domain_driven++ <!-- id:st-sr9l3q -->
*When* the Agent generates stories-acceptance-tests <!-- id:st-4sjwyn -->
*Then* the instructions hold a Pattern overlay: lern_domain_driven section with its ++overlay shared rules++ <!-- id:st-thpdss -->
  *And* they hold a Pattern overlay: mern_domain_driven section with its shared rules <!-- id:st-9d6fh9 -->

#### Scenario: Generate with no overlay chosen <!-- id:sc-dhw638 -->

Observed.

*Given* checkout-flow's session overlays none <!-- id:st-8nmiho -->
*When* the Agent generates stories-acceptance-tests <!-- id:st-c1wxfr -->
*Then* the instructions name no pattern overlay <!-- id:st-ccbpy2 -->

#### Scenario: Add an overlay's rules only to a fidelity it decorates <!-- id:sc-bnk4gu -->

Intended. Evidence still missing: `SessionBrief.overlay_rules` adds every chosen overlay to every fidelity.

*Given* checkout-flow's session overlays ++tdd++ <!-- id:st-y7alxw -->
*When* the Agent generates ++stories-story-map++ <!-- id:st-6tx7hy -->
*Then* the instructions hold no tdd rules <!-- id:st-0v02ui -->
*When* the Agent generates ++bdd-development++ <!-- id:st-f03wdm -->
*Then* the instructions hold the tdd overlay's rules <!-- id:st-uw9rex -->

## Story: Validate With Overlay Rules <!-- id:st-4rz5dg -->

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-14 | "validate with overlay rules" |
| `cdd_guidance/actions/validate/validate.py:107` | Validate asks to judge the work against the overlaid patterns' rules too |
| `harness/guidance_actions/guidance_actions.py:445` | for paths it is given, the overlays the work was generated with; otherwise the session's |

#### Scenario: Judge the work against the overlays it was generated with <!-- id:sc-ooypfk -->

Observed.

*Given* checkout-flow's acceptance tests were generated with ++lern_domain_driven++ <!-- id:st-4e6yap -->
*When* the Agent validates stories-acceptance-tests on those tests <!-- id:st-ajc09z -->
*Then* the report asks to judge the work against the lern_domain_driven shared rules too <!-- id:st-3b5dv1 -->

#### Scenario: Validate with no overlay chosen <!-- id:sc-e0gqu8 -->

Observed.

*Given* checkout-flow's session overlays none <!-- id:st-0zrrhk -->
*When* the Agent validates stories-acceptance-tests <!-- id:st-qluoyr -->
*Then* the report names no pattern overlay <!-- id:st-ndv67i -->

#### Scenario: Judge an overlay's rules only on a fidelity it decorates <!-- id:sc-jru197 -->

Intended. Evidence still missing: as for Generate With Overlay Rules.

*Given* checkout-flow's session overlays ++tdd++ <!-- id:st-z0z5bv -->
*When* the Agent validates ++stories-story-map++ <!-- id:st-yggume -->
*Then* the report judges no tdd rules <!-- id:st-txnd7u -->
*When* the Agent validates ++bdd-development++ <!-- id:st-zbgb87 -->
*Then* the report judges the work against the tdd overlay's rules too <!-- id:st-1r4pet -->
