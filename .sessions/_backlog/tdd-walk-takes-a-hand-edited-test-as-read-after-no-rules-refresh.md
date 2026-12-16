# TDD walk takes a hand-edited test as read after no-rules refresh

From Overlay's card 7d99c1565902 (446b42a0f): if a refresh without rules reads a test file again and the file is then edited by hand before a refresh with rules, the walk takes the edited text as the text Clean Engineering read, and leaves that file's functions out until the next read. Rare: the overlay runs only on reads with rules.
