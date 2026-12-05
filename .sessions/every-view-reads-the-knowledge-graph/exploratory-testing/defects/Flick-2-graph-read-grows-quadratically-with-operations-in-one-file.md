# Flick-2: One large code file makes the graph read take minutes: time grows with the square of the operations in it

- **Title:** A Python file of one class with 3,000 four-line methods (15,000 lines) makes a forced graph read of an otherwise tiny project take 277 s (1,000 methods: 33 s; without the file: 1 s), so the Graph app sits on "Loading the graph…" and the Files app's graph view, branch opens and node selections wait minutes.
- **Charter:** 4, Files and Graph apps under fast use (card 7e79c6fde18b). **Tester:** Flick.
- **Story:** no scenario covers a large file; it stalls Map Work Into Knowledge Graph's loads and Explore Graph In Files App / Show Graph Load Steps In Files App ("The graph view shows the step the load is on" shows only "Loading the graph…" for minutes).
- **Module and class:** `harness/graph` read of Clean Engineering code (`graph_build.py` build, Clean Engineering's reading and rules over Operation nodes); which rule or edge pass is quadratic is not isolated. Also: each Operation's explorer entry carries 31 rules with their full body text, so `session.graph_branch` of this one class answers 71 MB (about 23 KB per method).
- **Severity:** blocks work (a project with one generated or very long module cannot use either app).

## Steps
1. Make a folder holding only `space/kanban/big.py`, written by:
   ```python
   lines = ["class Big:"]
   for i in range(N):
       lines += [f"    def m{i}(self, board) -> None:", f"        x = {i}", "        board.reread()", "        return None", ""]
   open("space/kanban/big.py", "w").write("\n".join(lines) + "\n")
   ```
2. Start the Graph app (`harness/graph/app/start.ts --port 9402`) against a cdd server of your own, then:
   `curl -X POST http://localhost:9402/api/graph/load-working-copy -H "content-type: application/json" -d '{"folder":"<F>","practices":{"clean_engineering":"<F>"},"database":"<F>","overlays":[],"force":true}'`
3. Time it for N = 1000 and N = 3000, and for the same project without big.py.

## Expected
A graph read proportional to what it reads: the project's whole working copy is read in seconds for small projects (`harness/graph/.context/module-context.md`, the graph is made current "only the files changed ... read again"), and the Graph app shows its load's steps while it reads.

## Actual
| big.py | forced load |
|---|---|
| none (seeded checkout-flow project, 9 files) | 1 s |
| 1,000 methods, 5,000 lines (alone) | 33 s |
| 3,000 methods, 15,000 lines (with the 9 files) | 277 s |

Three times the methods takes about nine times as long. In the browser the Graph app on that folder showed "Loading the graph… · 3:00" with no step, twice (it also sends `practice-names` and `load-working-copy` twice on every open: the dev server's React StrictMode runs the load effect twice, so two whole loads run at once). The Files app's `session.graph_node_ranges` for class Big takes 15 s on every select (0.1 s for the other classes), and selecting the package or practice root that holds it 17-22 s. The saved session graph is 9.8 MB for this 10-file project.

## Tier that should catch it
Heavy: a graph build spec over a generated file of a few thousand operations with a time budget. Unit fixtures hold a handful of operations, where a quadratic pass costs nothing.

## Triage (Gauge, card d754163ce4e3)

- **Status:** confirmed; the read is fixed, two parts are left. **Severity:** blocks work.
- **Reproduced** in process, Clean Engineering alone, on the defect's generated `big.py`: a forced load took 0.38 s at 100 methods, 4.4 s at 400 and 77 s at 800.
- **Cause (two quadratic passes):**
  1. `OwnObjects` (`cdd_guidance/practices/clean_engineering/model/operation_metrics.py`), made for each method to tell the class's own objects from others, walked the whole class's syntax tree twice per method (`members`, `_fields_holding_class`): 40 s of the 77 s.
  2. `CodeUse._owner_is_used` (`rules/code_use.py`) worked out whether the class is used again for each of its operations, each time looking at every member.
- **Fix:**
  1. `OwnClass` reads a class's name, private members and the fields that hold its own objects once. The parser makes one per class and gives it to every method.
  2. `CodeUse._used_classes` works out which classes are in use once.
- **Result:** after the fix the same load takes 0.18 s at 100 methods, 1.2 s at 800, 1.8 s at 1,000 and 5.8 s at 3,000. It now grows in step with the methods.
- **Tests that hold it:** both are unit tests.
  - `cdd_guidance/practices/clean_engineering/model/operation_metrics_spec.py`, "a Python class read with many methods": the count of syntax nodes visited at 200 methods must stay under six times the count at 50. Before the fix it was 14.9 times.
  - `cdd_guidance/practices/clean_engineering/rules/code_use_spec.py`, "the use of a class of many operations": a class's use must be worked out as many times at 80 operations as at 20. Before the fix it was 83 times against 23.
- **Left, not fixed:**
  - The branch answer is 71 MB, about 23 KB for each method, because each Operation's explorer entry carries its 31 rules with their full text. That is the explorer tree's serialisation (`harness/graph`); it needs rules sent once and named per node, and is a separate change.
  - The Graph app sends `load-working-copy` twice under React StrictMode. That is Sparky's (the TypeScript apps).
- **Heavy spec to add:** `graph_build_heavy_spec`, a load of a generated file of 3,000 operations within a time budget, for example 30 s.

## Follow-up: the branch answer's size (card 5f9abc840931, Bolt)

The explorer now sends each rule's text once for each answer, in `rule_texts` (slug to text) on the entry the tool answers with. Each entry names its rules by slug, with only their status and violations (`RuleOnNode`, generated as `RuleOnNodeData`). A class with 200 operations dropped from 4.6 MB to 664 KB, so 3,000 operations come to about 10 MB instead of about 69 MB. What is left is the slug, status and violations of each rule on each node.

Known limit: `rule_texts` is keyed by slug alone. If two practices ever give one slug different texts, one text would be lost from the answer. No such case exists today; the coordinator accepted leaving it.
