# Batch edit near misses and a hand edit inside one batch

From the Judge (b4f91ebb2). Near misses: a 20-edit graph.batch took 3.29 s (target 3 s), a 50-edit batch 6.94 s (5 s). Rare case: a hand edit made between two edits of one graph.batch is taken as a conflict, since the second edit joins against the text the graph read, not the text the first edit wrote; separate calls work.
