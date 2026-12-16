# A failed every-file read says failed on every later check

Level 5, from the review of card 66d34c3befd1 (f270a4cea). (1) A failed background read of every file keeps saying "failed" on every later check, including checks that never asked for the read, until the next start (harness/graph/every_file_read.py). (2) checked_graph._at_hardening reads the ticket's stage from the board on every check, even outside hardening (cdd_guidance/actions/validate/checked_graph.py).
