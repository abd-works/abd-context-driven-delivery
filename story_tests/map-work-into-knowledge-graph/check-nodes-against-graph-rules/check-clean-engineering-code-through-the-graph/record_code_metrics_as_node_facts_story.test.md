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

> In steps: the shop project holds `shop/cart.py`, whose class Cart has the function total.

## Story: Record Code Metrics As Node Facts <!-- id:st-7j5w6f -->

### Evidence

Observed (`cdd_guidance/practices/clean_engineering/measures/code_measures_spec.py`, `cdd_guidance/practices/clean_engineering/measures/code_measures_heavy_spec.py`).

#### Scenario: Keep a function's measures on its node <!-- id:sc-1zv155 -->

*Given* the shop project's config has a `code_measures` section <!-- id:st-2slz2u -->
  *And* lizard answers 14 paths and a readability score of 3 for every function <!-- id:st-7xqvob -->
*When* Claude Code validates clean-engineering-code on `shop/cart.py` <!-- id:st-hnm8b1 -->
*Then* the node of the function total holds paths_through 14 and readability_score 3, and its lines and its parameters are read from line_count and its parameter nodes, which every read keeps <!-- id:st-6xzfgy -->

#### Scenario: Keep a class's measures on its node <!-- id:sc-jw4tvk -->

*Given* the shop project's config has a `code_measures` section <!-- id:st-0whhlj -->
  *And* lizard answers a total complexity of 40 for every class <!-- id:st-ra05co -->
*When* Claude Code validates clean-engineering-code on `shop/cart.py` <!-- id:st-8z4c8e -->
*Then* the node of the class Cart holds total_complexity 40, method_count 4, classes_depended_on 0 and unshared_method_groups 2 <!-- id:st-59jb7f -->

#### Scenario: Leave a method that uses no field of its class out of the groups sharing no data <!-- id:sc-1s42rc -->

Decided 2026-11-22: a method that uses no field of its class holds no data to share, so it is no group of its own.

*Given* the shop project's Cart also has the function label, which uses no field of the cart <!-- id:st-2fhp4g -->
*When* the code measures of `shop/cart.py` are taken <!-- id:st-hq0v9s -->
*Then* the node of the class Cart still holds unshared_method_groups 2 <!-- id:st-1yn25f -->

#### Scenario: Measure only the files a read names <!-- id:sc-s5xk7f -->

*Given* the shop project's config has a `code_measures` section <!-- id:st-dtw5qg -->
*When* the whole working copy of the shop project is loaded into the graph <!-- id:st-chwsxj -->
*Then* no node holds a code measure <!-- id:st-m36gao -->

## Story: Measure Code With The Project's Chosen Tools <!-- id:st-rjr7nc -->

#### Scenario Outline: Take a measure with the tool chosen for its language <!-- id:sc-vimwvf -->

Observed (`cdd_guidance/practices/clean_engineering/measures/code_measures_heavy_spec.py`, with the real lizard). Decided 2026-11-22: JavaScript is measured with lizard, as TypeScript is.

*Given* the shop project's config has a `code_measures` section <!-- id:st-b50avl -->
  *And* the Catalogue class's priceOf, in `catalogue/catalogue.<extension>`, has eleven branches <!-- id:st-6ztcmq -->
*When* the code measures of that file are taken <!-- id:st-szewsn -->
*Then* the node of the function holds paths_through 12, as lizard counts them <!-- id:st-9y3rqa -->

| language | extension |
| --- | --- |
| Python | py |
| TypeScript | ts |
| JavaScript | js |

#### Scenario: Refuse code in a language nobody chose a tool for <!-- id:sc-h04jdq -->

The shipped table chooses a tool, or writes `not measured`, for every measure in Python, TypeScript and JavaScript, the languages the reader reads, so the refusal is met only by a language a later reader adds. The measure's limit rule reports the refusal's words as its violation, and the report's Fix sends those words to the chat.

*Given* the shop project's config has a `code_measures` section, which chooses no tool for Go <!-- id:st-y9r391 -->
*When* the tool for a Go function's paths is asked for <!-- id:st-7iogic -->
*Then* the refusal names the measure paths_through, the language go, and the config file <!-- id:st-gs9175 -->
  *And* its fix says to choose a tool for that measure and language, record it in the config's code measures, and install it <!-- id:st-lfhznw -->

#### Scenario: Report a chosen tool that is not installed <!-- id:sc-iph3gf -->

*Given* the shop project's config chooses lizard for a Python function's paths <!-- id:st-n4wbbk -->
  *And* lizard is not installed <!-- id:st-sr1ws4 -->
*When* the code measures of `shop/cart.py` are taken <!-- id:st-1m0ddx -->
*Then* limit-paths-through-a-function reports the file once, naming the tool lizard and the measure <!-- id:st-gho6vv -->
  *And* its fix says to install the tool the config names, with the command <!-- id:st-aob10q -->

#### Scenario: Leave out a measure the project says is not measured <!-- id:sc-3mqnv0 -->

*Given* the shop project's config writes `not measured` for copied code blocks in Python <!-- id:st-mux2ld -->
*When* the code measures of `shop/cart.py` are taken <!-- id:st-sg77i8 -->
*Then* the node of the module shop holds no copied_code_blocks <!-- id:st-azp63x -->
  *And* no rule reports the measure as not taken <!-- id:st-72vf8z -->

#### Scenario: Take no measure in a project that chose no tools <!-- id:sc-9cnh5b -->

*Given* the shop project's config has no `code_measures` section <!-- id:st-uzca1y -->
*When* Claude Code validates clean-engineering-code on `shop/cart.py` <!-- id:st-134wby -->
*Then* no node holds a code measure <!-- id:st-vtd17y -->
  *And* the validate reports the other rules as before <!-- id:st-a9tk3m -->
