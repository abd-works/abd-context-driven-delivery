---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Choose Session Practices And Overlays In Chat Bar <!-- id:ep-7yajdc -->

### Domain terms

- ++pattern++ — a stack pattern under `cdd_guidance/patterns/`, such as lern_domain_driven, that a session's graph can apply on top of the practices (`PatternOverlays`).
- ++overlay++ — a pattern the session has chosen; its graph applies it, and the chat bar shows its icon.
- ++overlay icon++ — the pattern's first and last letter in capitals, shown on the chat bar after the + and before the format chips.

> In steps: ++example++ names a row of a table below.

## Examples

### patterns

| pattern | icon |
| --- | --- |
| ++cdd_claude_mod++ | CD |
| ++cdd_web_domain_access++ | CS |
| ++lern_domain_driven++ | LN |
| ++mern_domain_driven++ | MN |

## Story: List Available Patterns <!-- id:st-6few8s -->

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-11 | "opens a list box for LERN, MERN eg all patterns we have (how can we set this list dynamically based on contents of folder)" |
| `cdd_guidance/patterns/__init__.py` | registers each pattern with `REGISTERED_PATTERNS.register` |
| `harness/graph/pattern_overlays.py` | `PatternOverlays` holds the registered pattern classes by their `pattern` name |

#### Scenario: Offer every pattern the patterns folder holds <!-- id:sc-cfv69w -->

*Given* the patterns folder holds ++cdd_claude_mod++, ++cdd_web_domain_access++, ++lern_domain_driven++ and ++mern_domain_driven++, each defining its pattern, and the project's config lists each of them among its guidelines <!-- id:st-9q8edq -->  
  *And* checkout-flow's session has chosen no overlays <!-- id:st-vpkue1 -->  
*When* the chat bar asks checkout-flow for its overlay choices <!-- id:st-00mhge -->  
*Then* it receives one choice per pattern in name order, each with its ++overlay icon++ <!-- id:st-6ca52o -->  
  *And* none of them is chosen <!-- id:st-1xtvmp -->  
  *And* the Person goes on to Choose Graph Overlays <!-- id:st-ep9pna -->

#### Scenario: Leave out a folder that defines no pattern <!-- id:sc-2z6rya -->

*Given* the patterns folder also holds domain_driven_stack, which defines no pattern of its own <!-- id:st-zoooyv -->  
*When* the chat bar asks checkout-flow for its overlay choices <!-- id:st-ura5k7 -->  
*Then* domain_driven_stack is not among them <!-- id:st-cqsb9x -->

## Story: Choose Graph Overlays <!-- id:st-j4whq9 -->

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-11 | "right after practices we need + overlay button where we can add one or more graph overlays ... can select more than one" |
| `harness/graph/graph.py` | `Graph.overlays` applies the patterns named; validate checks the rules they add |

#### Scenario: Choose a pattern as the session's overlay <!-- id:sc-nz9r3w -->

*Given* checkout-flow's session has chosen no overlays <!-- id:st-6t7kjh -->  
*When* the Person chooses ++lern_domain_driven++ as an overlay of checkout-flow <!-- id:st-bl5282 -->  
*Then* checkout-flow's overlay choices show ++lern_domain_driven++ chosen <!-- id:st-1qufih -->  
  *And* checkout-flow's session.json keeps lern_domain_driven among its overlays <!-- id:st-hls3e6 -->  
  *And* the chat bar goes on to Display Overlay Icons <!-- id:st-lrcwei -->

#### Scenario: Choose a second pattern beside the first <!-- id:sc-944qxp -->

*Given* checkout-flow's session has chosen ++lern_domain_driven++ <!-- id:st-fhni2a -->  
*When* the Person also chooses ++cdd_web_domain_access++ <!-- id:st-5r6bz7 -->  
*Then* checkout-flow's overlay choices show lern_domain_driven and cdd_web_domain_access chosen <!-- id:st-2kg5du -->

#### Scenario: Take a chosen pattern out <!-- id:sc-7n1fzf -->

*Given* checkout-flow's session has chosen ++lern_domain_driven++ and ++cdd_web_domain_access++ <!-- id:st-u3mima -->  
*When* the Person takes lern_domain_driven out of checkout-flow's overlays <!-- id:st-jcc77x -->  
*Then* checkout-flow's overlay choices show only cdd_web_domain_access chosen <!-- id:st-lde89n -->

#### Scenario: Apply the chosen overlays to the session's graph <!-- id:sc-g7va9k -->

*Given* checkout-flow's session has its graph open with no overlays <!-- id:st-ng0sdj -->  
*When* the Person chooses ++lern_domain_driven++ as an overlay of checkout-flow <!-- id:st-vfjmqy -->  
*Then* checkout-flow's graph applies lern_domain_driven <!-- id:st-urxdd9 -->

#### Scenario: Refuse a name that is no pattern <!-- id:sc-zl943u -->

*Given* checkout-flow's session has chosen no overlays <!-- id:st-xpvngk -->  
*When* the Person chooses astrology as an overlay of checkout-flow <!-- id:st-luf9o8 -->  
*Then* the choice is refused, naming astrology as no pattern <!-- id:st-89jx8l -->  
  *But* checkout-flow's overlays are not changed <!-- id:st-rlq85n -->

Intended: the request names no refusal; a name that is no pattern would otherwise be kept as an overlay that applies nothing.

## Story: Display Overlay Icons <!-- id:st-56qpxe -->

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-11 | "adds a new icon to bar, pushing action and format", "icon is first and last letter of pattern" |
| `harness/chat-ui/pane/hooks/chat-bar/chat-bar-view.tsx` | `LineView` draws the fidelity dots, the format chips, then the action button |

#### Scenario: Show each overlay's icon between the + and the format chips <!-- id:sc-vocjf9 -->

*Given* checkout-flow's session has chosen ++lern_domain_driven++ and ++cdd_web_domain_access++ <!-- id:st-2h312z -->  
*When* the chat bar draws checkout-flow's line <!-- id:st-c382pr -->  
*Then* after the fidelity dots it shows the +, then LN and CS <!-- id:st-qbqo82 -->  
  *And* the format chips and the action button follow them <!-- id:st-32awsz -->  
  *And* LN names lern_domain_driven on hover <!-- id:st-7d8ztw -->

#### Scenario: Show only the + with no overlay chosen <!-- id:sc-kkumwr -->

*Given* checkout-flow's session has chosen no overlays <!-- id:st-srsgj6 -->  
*When* the chat bar draws checkout-flow's line <!-- id:st-afixd2 -->  
*Then* the + follows the fidelity dots with no overlay icon after it <!-- id:st-4f7jma -->

Evidence still missing: the chat bar's TypeScript story tests were removed in commit 8c56ab052, so this story's drawing is checked by eye on the live chat bar; its icons and choices come from the Ticket, whose answers the Python acceptance tests check.

## Story: Choose Session Practices <!-- id:st-l195sl -->

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/session-card-view.tsx` `FidelityCellView` | observed: one button holds the fidelity's coloured square and its name, and its press calls `toggleGuidance` for the fidelity's practice (`session.toggle_guidance`, part practice) |
| `.sessions/chat-ui-defects/chat-ui-defects.md` | Observed 2026-11-07: in the card's FIDELITY list only the fidelity's name could be pressed; the coloured square and the whole line, status text included, pick that fidelity too. Settled 2026-11-22: the press turns the fidelity's practice on or off, and Select Fidelity keeps picking a fidelity from the dots on the line |

#### Scenario: Turn a fidelity's practice on or off from its square and name <!-- id:sc-77ax31 -->

*Given* the session card for checkout-flow is open, with Clean Engineering on for the session <!-- id:st-g9gye4 -->  
*When* the Person presses the square or the name of clean-engineering-model <!-- id:st-iglsic -->  
*Then* Clean Engineering is turned off for checkout-flow, and a second press turns it on again <!-- id:st-k2g30b -->  
  *And* the press covers the square and the name, not the state after them <!-- id:st-s4xty1 -->  
  *And* the state of a fidelity with violations is a button of its own, whose press opens the validation report <!-- id:st-67u1sm -->
