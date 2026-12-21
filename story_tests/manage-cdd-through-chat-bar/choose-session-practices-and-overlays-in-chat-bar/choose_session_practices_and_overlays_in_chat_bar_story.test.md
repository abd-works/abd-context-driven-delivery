---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Choose Session Practices And Overlays In Chat Bar

### Domain terms

- ++pattern++ — a stack pattern under `cdd_guidance/patterns/`, such as lern_domain_driven, that a session's graph can apply on top of the practices (`PatternOverlays`).
- ++overlay++ — a pattern the session has chosen; its graph applies it, and the chat bar shows its icon.
- ++overlay icon++ — the pattern's first and last letter in capitals, shown on the chat bar after the + and before the format chips.

> In steps: ++example++ names a row of a table below.

## Examples

### patterns

| pattern | icon |
| --- | --- |
| ++cdd_architecture++ | CE |
| ++cdd_claude_mod++ | CD |
| ++lern_domain_driven++ | LN |
| ++mern_domain_driven++ | MN |

## Story: List Available Patterns

### Evidence

| Source | Note |
|--------|------|
| User, 2026-11-11 | "opens a list box for LERN, MERN eg all patterns we have (how can we set this list dynamically based on contents of folder)" |
| `cdd_guidance/patterns/__init__.py` | registers each pattern with `REGISTERED_PATTERNS.register` |
| `harness/graph/pattern_overlays.py` | `PatternOverlays` holds the registered pattern classes by their `pattern` name |

#### Scenario: Offer every pattern the patterns folder holds

*Given* the patterns folder holds ++cdd_architecture++, ++cdd_claude_mod++, ++lern_domain_driven++ and ++mern_domain_driven++, each defining its pattern, and the project's config lists each of them among its guidelines  
  *And* checkout-flow's session has chosen no overlays  
*When* the chat bar asks checkout-flow for its overlay choices  
*Then* it receives one choice per pattern in name order, each with its ++overlay icon++  
  *And* none of them is chosen  
  *And* the Person goes on to Choose Graph Overlays

#### Scenario: Leave out a folder that defines no pattern

*Given* the patterns folder also holds domain_driven_stack, which defines no pattern of its own  
*When* the chat bar asks checkout-flow for its overlay choices  
*Then* domain_driven_stack is not among them

## Story: Choose Session Practices

### Evidence

| Source | Note |
|--------|------|
| `harness/chat-ui/pane/hooks/chat-bar/session-card-view.tsx` `FidelityCellView` | observed: one button holds the fidelity's coloured square and its name, and its press calls `toggleGuidance` for the fidelity's practice (`session.toggle_guidance`, part practice) |
| `.sessions/chat-ui-defects/chat-ui-defects.md` | Observed 2026-11-07: in the card's FIDELITY list only the fidelity's name could be pressed; the coloured square and the whole line, status text included, pick that fidelity too. Settled 2026-11-22: the press turns the fidelity's practice on or off, and Select Fidelity keeps picking a fidelity from the dots on the line |

#### Scenario: Turn a fidelity's practice on or off from its square and name

*Given* the session card for checkout-flow is open, with Clean Engineering on for the session  
*When* the Person presses the square or the name of clean-engineering-model  
*Then* Clean Engineering is turned off for checkout-flow, and a second press turns it on again  
  *And* the press covers the square and the name, not the state after them  
  *And* the state of a fidelity with violations is a button of its own, whose press opens the validation report
