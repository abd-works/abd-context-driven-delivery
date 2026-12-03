---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Check Clean Engineering Code Through The Graph <!-- id:ep-5epdhi -->

Story map: [Check Clean Engineering Code Through The Graph](../../../../.context/story-map.md#e-check-clean-engineering-code-through-the-graph). Session release-1-2-fixes.

**Evidence mode.** Every scenario here is *Observed*: it holds today and names the spec that runs it. `cdd_guidance/practices/clean_engineering/measures/code_measures_spec.py` stands the outside tools in at the one place the practice asks a tool; `cdd_guidance/practices/clean_engineering/measures/code_measures_heavy_spec.py` runs the real tool, lizard. Decided 2026-11-22: radon and the maintainability score it took are dropped. Built on 2026-11-22 from the person's five decisions of that day, written in `.sessions/_backlog/measure-code-on-the-model.md`.

### Domain terms

- ++code measure++ — one number about a function, a class or a module, kept as a fact on its node: the paths through a function (cyclomatic complexity), its readability score (cognitive complexity), its lines of code, its parameters; a class's total complexity, methods, classes depended on, and groups of methods that share no data; a module's importing and imported modules, import loops, copied function bodies, abstractness and instability.
- ++chosen tool++ — the tool a project's `.context/config.json` names, under `code_measures`, to take one measure in one language. `not measured` there is a decision to leave the measure out; a missing entry is a choice nobody made.
- ++checked file++ — a file a validate names in `paths`.

> In steps: the shop project holds `shop/cart.py`, whose class Cart has the function total, and the shop folder owns its module card, `shop/.context/module-context.md`, so it is a module: a folder without a card is a package, a part of the module above it, and is measured with that module, never on its own.

## Story: Record Module Measures As Node Facts <!-- id:st-ngstt9 -->

### Evidence

Observed (`cdd_guidance/practices/clean_engineering/measures/code_measures_spec.py`, `cdd_guidance/practices/clean_engineering/measures/code_measures_heavy_spec.py`). The count of defects for each thousand lines of a branch, which the backlog item also lists for a module, is not part of this build.

#### Scenario: Keep a module's measures on its node <!-- id:sc-k83t09 -->

*Given* the shop project's config has a `code_measures` section <!-- id:st-ldq4vu -->
*When* Claude Code validates clean-engineering-code on `shop/cart.py` <!-- id:st-wt0b5j -->
*Then* the node of the module shop holds modules_importing 0, counted by the practice's own reader <!-- id:st-5s3d71 -->

#### Scenario: Read the measures the graph already holds from the graph <!-- id:sc-mf9pxd -->

*Given* the shop project's config has a `code_measures` section, which names no tool for a module's import loops or the modules it imports <!-- id:st-5iaw9m -->
*When* the code measures of `shop/cart.py` are taken <!-- id:st-ko69qj -->
*Then* its import loops and the modules it imports are counted from the imports between modules every read records, and no tool is asked <!-- id:st-7lbw4l -->
  *And* the node keeps no second fact for either <!-- id:st-rxgquy -->

#### Scenario: Show a module's measures in its metrics group <!-- id:sc-cdxvse -->

Decided 2026-11-22: a module's metrics group shows its import loops, held to none, and the modules it imports, which has no limit and raises no violation. Decided 2026-11-24 ("we should add facts at the class and module level ... so that way we have no metrics gate, validate does it"): the modules that import it are held to 40, and the group shows three more measures taken over all its files, each with its limit: the lines of code in its longest file (800), the maintainability index of its least maintainable file (20 or higher), the average total complexity of its classes (15), and the blocks of code it repeats from another file (0, counted as jscpd counts a clone: five or more lines and fifty or more tokens).

*Given* the shop project's config has a `code_measures` section <!-- id:st-mhniov -->
*When* the code measures of `shop/cart.py` are taken and the explorer tree is built again <!-- id:st-m0yb0e -->
*Then* the metrics group under the module shop shows its import loops with the limit 0, the modules it imports with its value and no limit, then the modules that import it, its longest file, its least maintainable file, its average class complexity and its copied blocks, each with its limit <!-- id:st-0avgd7 -->
  *And* the measure with no limit is not marked as past a limit <!-- id:st-qmgya5 -->
