# TDD walk misses lines after a shrunk last function

From Overlay, card 5e9b8174d969 (c83a00f24): a function that shrinks at the very end of a test file, with module-level code then written on its old last lines, still passes the start-line check, so those lines are left out of the TDD overlay's walk. Rare: needs a refresh of another file before the test file's own. Code: cdd_guidance/practices/tdd/graph_overlay.py OperationLines._written_where_read.
