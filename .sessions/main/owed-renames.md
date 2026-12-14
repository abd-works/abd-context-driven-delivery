# Renames: owed and paid become "rules not yet run" and "run" (card 2cfa978669ca)

Search of the whole repository (git grep, excluding .retired and .sessions): every name built on owed or paid is in `harness/graph`. Nothing outside it uses them: space/session, tools, the other specs, the drawio files (graph-model, graph-populate-model, node-edit-model hold none) and `.context/` outside harness/graph are clean. Hits elsewhere are other words (payment, paid in the shopping and billing examples, allowed, followed). So the module context and CDR 0005 and graph-populate-model.md are the only documents that change.

## Names the person gave

| Old | New |
|---|---|
| `RulesOwed` | `RulesNotRun` |
| `OwedPayment` | `RulesBatchNotYetRun` |

## Names I derived (the person has not seen these: please review each)

| Old | New | Where |
|---|---|---|
| `rules_owed.py`, `rules_owed_spec.py` (git mv) | `rules_not_run.py`, `rules_not_run_spec.py` | imported by graph.py, graph_build.py, graph_reads.py |
| `RULES_OWED_FACT = "rules_owed"` | `RULES_NOT_RUN_FACT = "rules_not_run"` | the fact key kept on a practice root and so in a saved graph file; see question 1 |
| `OwedPaymentDocument` | `RulesBatchNotYetRunDocument` | rules_owed.py, graph_build.py |
| `OWED_NODES_A_BATCH` | `NODES_NOT_YET_RUN_A_BATCH` | rules_owed.py, spec, CDR 0005, graph-populate-model.md |
| `EVERY_OWED` | `EVERY_RULE_NOT_YET_RUN` | graph.py, graph_build.py, rules_owed.py, specs |
| `OWED_OF_READ` | `RULES_OF_READ_FILES_NOT_YET_RUN` | rules_owed.py, graph_reads.py, spec, CDR, model doc |
| `RulesOwed.is_owed` | `RulesNotRun.any_not_run` | graph_reads.py and specs |
| `RulesOwed.paid()` | `RulesNotRun.all_run()` | graph.py, rules_owed.py |
| `RulesOwed.paid_for(nodes, checks)` | `RulesNotRun.run_for(nodes, checks)` | graph.py, rules_owed.py, specs |
| `OwedPayment.from_owed` | `RulesBatchNotYetRun.from_rules_not_run` | graph_reads.py, spec, CDR, model doc |
| `OwedPayment.pays_every` | `RulesBatchNotYetRun.runs_every` | rules_owed.py |
| `OwedPayment.pays_read` | `RulesBatchNotYetRun.runs_read` | graph.py, rules_owed.py, spec |
| `OwedPayment.owed_in(practice, owed)` | `RulesBatchNotYetRun.not_run_in(practice, not_run)` | graph.py, rules_owed.py, spec |
| `GraphReads.pay_owed_batch` | `GraphReads.run_rules_batch_not_yet_run` | graph_reads.py, put_off_reads.py, 5 specs, CDR, model doc |
| `PracticeRuleRun.paid_owed(pays)` (graph.py:1996) | `run_rules_not_yet_run(batch)` | graph.py, graph_build.py |
| `PracticeRuleRun._owed_paid_by` | `_not_run_by` | graph.py |
| `_owed_read_from` | `_not_run_read_from` | graph.py |
| `_reached_with_owed` | `_reached_with_not_run` | graph.py |
| `BuildTask.pays` (field, and the `pays` key of the build order document; parameters named `pays` of `check`, `_check`, `_carry_out`, `_read_working_copy`) | `rules_batch` | graph.py, graph_build.py, graph_reads.py |
| `BuildTask._owed_paid` | `_leave_not_run_as_worker_ran` | graph_build.py |
| `PAYMENT_SAVE_SECONDS` | `RULES_RUN_SAVE_SECONDS` | put_off_reads.py, CDR, model doc |
| `save_payment_every_seconds` | `save_rules_run_every_seconds` | put_off_reads.py, put_off_reads_spec.py |
| `PutOffReads._pays` | `_runs_rules_not_yet_run` | put_off_reads.py |
| `PutOffReads._paid` | `_run_rules_not_yet_run` | put_off_reads.py, put_off_reads_spec.py |
| `_saved_while_paying` | `_saved_while_running_rules` | put_off_reads.py |
| `SettledHeap._whole_owed` | `_whole_settle_not_yet_run` | settled_heap.py (a whole settle asked for, not run yet) |
| spec and heavy spec locals and constants: `owed_before`, `owed_at_start`, `owed_at_first`, `owed_checks_after`, `owed_nodes_after`, `owed_checks_paid`, `owed_nodes_paid`, `owed_once_paid`, `checks_owed_before`, `whole_checks_owed`, `_paid_in_batches`, `_paid_rounds`, `_paid_for_every_node`, `_first_batch_paid`, `owed_batches`, `on_first_paid`, `unpaid`, `_owed_checks`, `_owed_nodes`, `_PAYMENT_WAIT_SECONDS`, `_DURING_PAYMENT_BUDGET_SECONDS`, `_CHECKED_DURING_PAYMENT`, `_checked_during_payment`, `during_payment_seconds`, `payment_seconds`, `_reached_with_owed`, and the `_owed` fixture helpers | the same words with `owed` becoming `not_run` or `not_yet_run` and `paid` or `pay` becoming `run`, e.g. `not_run_before`, `_run_in_batches`, `RULES_WAIT_SECONDS`, `_DURING_RULES_RUN_BUDGET_SECONDS` | graph_catch_up_spec.py, put_off_reads_spec.py, edited_check_behind_catch_up_heavy_spec.py, hand_edit_memory_heavy_spec.py, check_one_file_heavy_spec.py, owed_batch_cost_heavy_spec.py, graph_worker_heavy_spec.py |
| `owed_batch_cost_heavy_spec.py` (git mv) | `rules_batch_cost_heavy_spec.py` | heavy spec |

Words in docstrings, comments, spec `it` text, CDR 0005 and graph-populate-model.md ("owe", "owed", "pays", "paid", "payment") become "not yet run", "run" and "running"; node and file names with graph.py's own "paid" (graph.py:135, a quoted step text `refuses with "not paid"`) stay: that is a scenario's example text, not this concept. `Pay`, `pay_story`, `payments` in other specs are an order-payment example in the domain and stay.

Heavy specs touched: owed_batch_cost_heavy_spec, edited_check_behind_catch_up_heavy_spec, hand_edit_memory_heavy_spec, check_one_file_heavy_spec, graph_worker_heavy_spec. None run.

## Questions for the person

1. The fact key `"rules_owed"` is written into saved graph files. Renaming it to `"rules_not_run"` means a graph saved before reads as having no rules not yet run (the next restart then does not run what the old file held). Rename it anyway, or keep the old key string while the constant is renamed (the one value that would still read "owed")?
2. Are `RULES_OF_READ_FILES_NOT_YET_RUN`, `NODES_NOT_YET_RUN_A_BATCH`, `EVERY_RULE_NOT_YET_RUN`, `run_rules_batch_not_yet_run`, `any_not_run`, `all_run`, `run_for`, `rules_batch` the names you want?
