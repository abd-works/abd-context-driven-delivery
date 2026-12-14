# A failing heap walk is logged once, not started again

From the prompt queue (item bb1b633675a2), moved to the Backlog by the person on 2026-12-13: found by a code review, never seen happen.

From the review of card 40166414f33d (7ad3eb299): in harness/graph/settled_heap.py, when _settled_whole raises, the finally of _whole_settled_when_quiet starts a new walk thread every 0.5 s, because the flag that a whole settle is due stays set. Log the failure once, naming it, and leave the walk due for the next settle that asks for one, instead of starting it again at once. Test first with a fake collector whose collect raises: it is called once and the failure is logged once.
