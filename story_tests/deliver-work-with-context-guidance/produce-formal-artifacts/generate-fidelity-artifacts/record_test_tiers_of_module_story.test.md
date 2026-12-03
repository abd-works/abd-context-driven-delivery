---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Generate Fidelity Artifacts <!-- id:ep-g6kbrf -->

Story map: [Generate Fidelity Artifacts](../../../../.context/story-map.md#e-generate-fidelity-artifacts). Session release-1-2-fixes.

**Evidence modes.** Every scenario below is *Observed*: it runs in `record-test-tiers-of-module/record_test_tiers_of_module_story.test.py`, and each names the spec that also runs it. The story was decided by the person on 2026-11-22, as change 6 of the defect analysis (`.sessions/release-1-2-fixes/exploratory-testing/defect-causes.md`, shortcoming 6: nothing says which tier a story needs).

### Domain terms

- ++module++ — a folder that holds a module card, `.context/module-context.md`, named by its path from the project.
- ++test tier++ — one of unit, server and web: every module's tests use unit, a module that publishes operations through a server also uses server, and a module that shows a page also uses web.
- ++record++ — `test_tiers` in the session's `session.json`: for each module, the test tool of each tier it uses.

> In steps: the bookshop's files are the examples below.

## Examples

### files of the bookshop project

| file | holds |
| --- | --- |
| ++shop/orders/.context/module-context.md++ | the module card of shop/orders, which makes the folder a module |
| ++shop/orders/orders_spec.py++ | a unit spec of shop/orders |
| ++shop/orders/orders.story.server.spec.py++ | the server tier of a story test of shop/orders |
| ++shop/orders/orders.story.ui.spec.ts++ | the browser tier of a story test of shop/orders |
| ++shop/orders/orders.spec.ts++ | a unit spec of shop/orders in TypeScript |
| ++story_tests/buy/pay.story.server.spec.py++ | the server tier of a story test, under no module's folder |

### test tools

| tier | language | test tool |
| --- | --- | --- |
| unit, server | Python | mamba |
| web | any | playwright |
| unit, server | TypeScript | not told by the file's name |

## Story: Record Test Tiers Of Module <!-- id:st-2w25me -->

### Evidence

| Source | Note |
|--------|------|
| The person, 2026-11-22 | "The tiers in use are tracked in session.json, for each module"; "the appropriate generate or render command fills it"; the server and web tiers are recorded only for modules that are apps |
| `cdd_guidance/practices/tdd/tdd.md`, Set up the tiers of a module | the setup advice, and the rules `module-tiers-recorded` and `story-tested-at-each-recorded-tier` |
| `analysis/guidance-gaps.md`, shortcoming 7 | story tests at the server tier: 13 defects, none caught; browser story tests: 13 |

#### Scenario: Record the unit tier as a module's specs are generated <!-- id:sc-utzspo -->

Observed (`cdd_guidance/actions/generate/generate_spec.py`, `cdd_guidance/practices/tdd/module_tiers_spec.py`).

*Given* the bookshop session writes its BDD development specs under ++shop/orders++, a ++module++, with no ++test tier++ recorded <!-- id:st-g9xsim -->
*When* the agent generates bdd-development <!-- id:st-cnvgvx -->
*Then* `session.json` records the unit tier of ++shop/orders++ with mamba <!-- id:st-25ul1y -->
  *And* the reply says what the ++record++ holds <!-- id:st-236ggw -->

#### Scenario: Ask the agent to decide the tiers no test file shows <!-- id:sc-7fp95e -->

Observed (`generate_spec.py`, `module_tiers_spec.py`).

*Given* the bookshop session writes its BDD development specs under ++shop/orders++, which has no server or browser test <!-- id:st-pqxpmb -->
*When* the agent generates bdd-development <!-- id:st-5re2g3 -->
*Then* the reply says it cannot tell whether ++shop/orders++ publishes operations through a server or shows a page <!-- id:st-yd28pq -->
  *And* the reply asks the agent to record each tier the module needs with `session.record_test_tier` <!-- id:st-dydt8u -->

#### Scenario: Record the server and web tiers a module's story tests show <!-- id:sc-53de08 -->

Observed (`module_tiers_spec.py`; `cdd_guidance/actions/render/render_spec.py` for a render's answer).

*Given* ++shop/orders++ holds ++shop/orders/orders.story.server.spec.py++ and ++shop/orders/orders.story.ui.spec.ts++, just rendered <!-- id:st-87es76 -->
*When* the render records what the saved files show <!-- id:st-08ukpi -->
*Then* `session.json` records unit and server with mamba and web with playwright for ++shop/orders++ <!-- id:st-tc6k92 -->
  *And* the render asks nothing more about the tiers of ++shop/orders++ <!-- id:st-mkagxq -->

#### Scenario: Ask the agent for the module of a story test under no module's folder <!-- id:sc-oii4hx -->

Observed (`module_tiers_spec.py`).

*Given* ++story_tests/buy/pay.story.server.spec.py++, just rendered under `story_tests`, where no folder holds a module card <!-- id:st-ya0y4l -->
*When* the render records what the saved file shows <!-- id:st-syj0r1 -->
*Then* `session.json` records no ++module++ <!-- id:st-0p9fno -->
  *And* the render names ++story_tests/buy/pay.story.server.spec.py++ as a server tier test and asks the agent to record it for the module it tests <!-- id:st-fzv9x8 -->

#### Scenario: Ask the agent for the test tool a file's name does not say <!-- id:sc-0k5t8p -->

Observed (`module_tiers_spec.py`).

*Given* ++shop/orders/orders.spec.ts++, just rendered, a unit test in TypeScript <!-- id:st-3804z6 -->
*When* the render records what the saved file shows <!-- id:st-a6lsqw -->
*Then* `session.json` records no tier for ++shop/orders++ <!-- id:st-q7mzym -->
  *And* the render asks the agent to record the unit tier with the test tool the module's tests run with <!-- id:st-qsdrrt -->

## Story: Record Decided Test Tier <!-- id:st-etoqtt -->

#### Scenario: Record a tier the agent decided <!-- id:sc-le8zdq -->

Observed (`space/session/test_tiers_spec.py`).

*Given* `session.json` records the unit tier of ++shop/orders++ with mamba <!-- id:st-5f6dry -->
*When* the agent records the web tier of ++shop/orders++ with playwright <!-- id:st-wdobzh -->
*Then* the session answers ++shop/orders++ with unit mamba and web playwright <!-- id:st-wqjism -->
  *And* another reader of `session.json` reads the same tiers <!-- id:st-8bwnsj -->

#### Scenario: Refuse a tier that is none of unit, server and web <!-- id:sc-yrpt0p -->

Observed (`test_tiers_spec.py`).

*Given* the bookshop session with no ++test tier++ recorded <!-- id:st-aa2hg9 -->
*When* the agent records the heavy tier of ++shop/orders++ with mamba <!-- id:st-ah22n5 -->
*Then* the agent is told heavy is no tier, and that the tiers are unit, server, web <!-- id:st-iopik6 -->
  *And* `session.json` records no tier <!-- id:st-v7p41o -->

#### Scenario: Refuse a tier recorded with no test tool <!-- id:sc-99eqwb -->

Observed (the story test).

*Given* the bookshop session with no ++test tier++ recorded <!-- id:st-wftvbh -->
*When* the agent records the server tier of ++shop/orders++ with an empty test tool <!-- id:st-lk3511 -->
*Then* the agent is told to name the test tool of the server tier <!-- id:st-kw8tzr -->
  *And* `session.json` records no tier <!-- id:st-dvxs3y -->

#### Scenario: Keep the test tool an agent recorded <!-- id:sc-dcr79w -->

Observed (`module_tiers_spec.py`, `test_tiers_spec.py`).

*Given* the agent recorded the unit tier of ++shop/orders++ with pytest <!-- id:st-9x2hv0 -->
*When* a render saves ++shop/orders/orders_spec.py++ and records what it shows <!-- id:st-pywupe -->
*Then* the unit tier of ++shop/orders++ is still recorded with pytest <!-- id:st-23skpr -->

#### Scenario: Refuse a record that is wrongly shaped <!-- id:sc-aq8e31 -->

Observed (`test_tiers_spec.py`, `module_tiers_spec.py`).

*Given* the bookshop's `session.json` holds its test tiers as a list of tiers <!-- id:st-kwigk4 -->
*When* the agent generates bdd-development <!-- id:st-2i0lxu -->
*Then* the generate is refused, naming `test_tiers` and what it holds, and is not read as no tiers chosen <!-- id:st-zaxq7j -->

#### Scenario: Report a recorded module whose folder is no longer there <!-- id:sc-wcey9v -->

Observed (`module_tiers_spec.py`). The person's answer, 2026-11-22: generate reports it and leaves the removal to the person.

*Given* `session.json` records unit and server with mamba for shop/returns, whose folder was deleted <!-- id:st-npi82o -->
*When* the agent generates bdd-development <!-- id:st-nxhi2f -->
*Then* the reply names shop/returns as a module whose folder is no longer there, with the tiers recorded for it <!-- id:st-vh3rfz -->
  *And* the ++record++ of shop/returns is left as it is, for the person to remove or record again under the module's new folder <!-- id:st-tosmz2 -->

- **Two chats at once:** two chats recording a tier of one session at the same moment each keep their tier, because every change to `session.json` holds the file from its read to its write (Keep Every Change To Session Record, `space/session/session_record_processes_heavy_spec.py`).
- **No session:** a fidelity working in no session records nothing and says nothing (`generate_spec.py`, "with no named session on the project").
