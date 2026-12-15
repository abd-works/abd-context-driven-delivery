# Renames: the rules not yet run (card 2cfa978669ca)

These are the names in `harness/graph` built on "owed", "owe", "paid", "pay" and "payment", with the plain-language name each would become. The person gave the first two names. Every other new name is proposed here for the person's review, and nothing is renamed until the person answers. The rename is done in one pass and no old name is kept (`no-legacy-api-after-refactor`). It covers the code, specs, module context, `graph-populate-model.md` and CDR 0005. No drawio file in `harness/graph/.context` uses these names.

The words used: rules are **not yet run** (or **not run**), a run of them **runs** them, and what is run together is a **batch**. "Owe", "pay", "payment" and "debt" also go from docstrings and comments.

## Given by the person

| Old | New |
|---|---|
| `RulesOwed` | `RulesNotRun` |
| `OwedPayment` | `RulesBatchNotYetRun` |

## Module and file names (proposed)

| Old | New |
|---|---|
| `harness/graph/rules_owed.py` | `harness/graph/rules_not_run.py` |
| `harness/graph/rules_owed_spec.py` | `harness/graph/rules_not_run_spec.py` |

## Production code (proposed)

| Where | Old | New | What it is |
|---|---|---|---|
| rules_not_run.py | `RULES_OWED_FACT = "rules_owed"` | `RULES_NOT_RUN_FACT = "rules_not_run"` | The key on a practice's root that keeps the rules not yet run, in the saved graph and a worker's answer. **See decision 1.** |
| RulesNotRun | `is_owed` | `any_left` | Whether any check or node is left with its rules not run |
| RulesNotRun | `paid()` | `all_run()` | The rules ran on everything: nothing is left |
| RulesNotRun | `paid_for(nodes, checks)` | `ran_on(nodes, checks)` | The rules ran on these nodes and checks; the rest stay not run |
| rules_not_run.py | `OwedPaymentDocument` | `RulesBatchNotYetRunDocument` | The batch as a build's order writes it for the worker |
| RulesBatchNotYetRun | `from_owed(practices, sizes)` | `from_practices(practices, sizes)` | The next batch of the practices' rules not yet run |
| RulesBatchNotYetRun | `pays_every` | `runs_every_rule` | The batch runs every rule not yet run |
| RulesBatchNotYetRun | `pays_read` | `runs_rules_of_files_read` | The batch runs the rules of the nodes read from the files a run reads |
| RulesBatchNotYetRun | `owed_in(practice, owed)` | `runs_in(practice, not_run)` | The checks and nodes of one practice the batch runs |
| rules_not_run.py | `EVERY_OWED` | `EVERY_RULE_NOT_RUN` | The batch of every rule not yet run |
| rules_not_run.py | `OWED_OF_READ` | `RULES_NOT_RUN_OF_FILES_READ` | The batch of the rules of the files a check reads |
| rules_not_run.py | `OWED_NODES_A_BATCH` | `NODES_IN_FIRST_BATCH` | How many nodes the first batch of a practice takes (100) |
| graph.py `PracticeRuleRun` | `check(reach, pays=EVERY_OWED)` | `check(reach, rules_to_run=EVERY_RULE_NOT_RUN)` | The parameter that says which rules not yet run a check runs |
| graph.py `PracticeRuleRun` | `paid_owed(pays)` | `record_run(rules_to_run)` | The server's graph keeps what the worker ran |
| graph.py `PracticeRuleRun` | `_owed_paid_by(owed, pays)` | `_run_by(not_run, rules_to_run)` | |
| graph.py `PracticeRuleRun` | `_owed_read_from(owed, files)` | `_not_run_in_files(not_run, files)` | |
| graph.py `PracticeRuleRun` | `_reached_with_owed(reach, owed_nodes)` | `_reached_with_not_run(reach, nodes_not_run)` | |
| graph_build.py `BuildTask` | `pays` (attribute, parameter, and the order's `"pays"` key) | `rules_to_run` (and `"rules_to_run"`) | |
| graph_build.py `GraphBuild` | `_owed_paid(task)` | `_rules_left_not_run(task)` | |
| graph_build.py `GraphBuild` | `_carry_out(..., pays)`, `_check(..., pays)`, `_read_working_copy(..., pays)` | `rules_to_run` | |
| graph_reads.py `GraphReads` | `pay_owed_batch(apart)` | `run_next_rules_batch(apart)` | Runs the next batch of rules not yet run in the worker |
| graph_reads.py `GraphReads` | `_owes_rules()` | `_has_rules_not_run()` | |
| put_off_reads.py | `PAYMENT_SAVE_SECONDS` | `SAVE_WHILE_RUNNING_RULES_SECONDS` | How often the catch-up saves the graph while it runs the rules not yet run (30 s) |
| put_off_reads.py `PutOffReads` | `save_payment_every_seconds` | `save_while_running_rules_every_seconds` | |
| put_off_reads.py `PutOffReads` | `_pays` | `_runs_rules_not_run` | |
| put_off_reads.py `PutOffReads` | `_paid()` | `_run_rules_not_run()` | |
| put_off_reads.py `PutOffReads` | `_saved_while_paying()` | `_saved_while_running_rules()` | |

## Spec helpers and fakes (proposed, same words)

| Spec | Old | New |
|---|---|---|
| rules_not_run_spec | `OwedPayment.from_owed` examples, "what a catch-up pays next of what the rules owe" | "what a catch-up runs next of the rules not yet run" |
| put_off_reads_spec | `stops_paying`, `owed_batches`, `on_first_paid`, `_paid(...)` | `stops_running_rules`, `batches_not_run`, `on_first_batch_run`, `_running_rules(...)` |
| graph_catch_up_spec | `_paid_in_batches` | `_run_in_batches` |
| hand_edit_memory_heavy_spec | `_paid_for_every_node`, `self.debt` | `_ran_for_every_node`, `self.not_run` |
| edited_check_behind_catch_up_heavy_spec | `_owed_nodes`, `_owed_checks`, `owed_at_start`, `owed_nodes_after`, `owed_checks_after`, `owed_checks_as_checked`, `owed_nodes_paid`, `owed_checks_paid`, `saved_owing`, `_saved_owing`, `_first_batch_paid`, `_checked_during_payment`, `_CHECKED_DURING_PAYMENT`, `_DURING_PAYMENT_BUDGET_SECONDS`, `_PAYMENT_WAIT_SECONDS`, `during_payment_seconds`, `payment_seconds` | `_nodes_not_run`, `_checks_not_run`, `not_run_at_start`, `nodes_not_run_after`, `checks_not_run_after`, `checks_not_run_as_checked`, `nodes_not_run_at_end`, `checks_not_run_at_end`, `saved_not_run`, `_saved_with_rules_not_run`, `_first_batch_run`, `_checked_while_rules_run`, `_CHECKED_WHILE_RULES_RUN`, `_WHILE_RULES_RUN_BUDGET_SECONDS`, `_RULES_RUN_WAIT_SECONDS`, `while_rules_run_seconds`, `rules_run_seconds` |
| check_one_file, graph_worker heavy specs, graph_build_spec | `pays=` parameters and `EVERY_OWED` | `rules_to_run=` and `EVERY_RULE_NOT_RUN` |

## New names from card c62eddea46ce, for the same review

These are already in the code (commit c4c9093f6). They are built from words the graph already uses: "give way" (`GraphReads.give_way`, `must_give_way`) and "turns" (`BACKGROUND_RUNS.through`, "the background's turns", `WaitedTurn`). Plainer names are proposed beside them, and the person picks one.

| Current | What it is | Proposed plainer name |
|---|---|---|
| `SaveTurns`, `SAVE_TURNS` (save_turns.py) | The points between nodes, edges and parts of the document where a save looks whether a call waits for the graph | `SaveStoppingForCalls`, `SAVE_STOPPING_FOR_CALLS` (save_stopping_for_calls.py) |
| `SaveGaveWay` | The exception a save raises when it stops, writing nothing, for a call waiting for the graph | `SaveStoppedForCall` |
| `SaveTurns.giving_way_while(waiting)` | Stop a save on this thread whenever waiting says a call waits | `stopping_while(waiting)` |
| `LOOK_EVERY` | How many items a save takes between two looks (256) | `ITEMS_BETWEEN_LOOKS` |
| `BatchSizes` | The number of nodes the next batch of each practice takes, sized by the last batch's time | keep `BatchSizes` |
| `BATCH_SECONDS`, `FEWEST_BATCH_NODES`, `MOST_BATCH_NODES` | About 0.4 s a batch, 20 to 2000 nodes | keep |

## Decisions for the person

1. **The key in saved graphs.** The rules not yet run are kept in each saved `graph.json` under the key `"rules_owed"`. Renaming it to `"rules_not_run"` means a graph saved before the rename has its rules not yet run under a key nothing reads any more, so those rules are never run until the nodes change. The rename allows no fallback to the old key. If the person agrees, the lead restarts once the catch-up has run every rule left (a saved graph with nothing left has no key at all), or reads the main graph whole once after the rename.
2. **`RulesBatchNotYetRun` also stands for "every rule not yet run" and "the rules of the files read".** Only one of its three kinds is a batch of the catch-up. The person's name is kept for all three. The two constants are named `EVERY_RULE_NOT_RUN` and `RULES_NOT_RUN_OF_FILES_READ`.
