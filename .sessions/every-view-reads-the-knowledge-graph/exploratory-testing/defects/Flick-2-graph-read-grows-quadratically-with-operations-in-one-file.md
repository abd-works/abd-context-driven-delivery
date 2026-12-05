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
