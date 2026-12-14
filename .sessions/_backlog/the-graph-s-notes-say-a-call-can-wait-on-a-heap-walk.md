# The graph's notes say a call can wait on a heap walk

From the prompt queue (item 3e1e46489c12), moved to the Backlog by the person on 2026-12-13.

From the review of card 40166414f33d (7ad3eb299): the background heap walk holds SettledHeap._settling for its whole 1.3-10 s, so a call that begins during the walk and runs settle_new or settle waits on the lock for that long. harness/graph/.context/module-context.md says no call can come between. Say plainly that the walk starts only when no call is answered, but a call that arrives during it waits for it to end; and name the cards that make the heap smaller (a6d28f57b549, d8e1a081e014) as the cure.
