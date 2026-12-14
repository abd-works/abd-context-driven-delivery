# The heap walk thread starts inside the lock

From the prompt queue (item ec5646dd2a51), moved to the Backlog by the person on 2026-12-13: found by a code review, never seen happen.

From the review of card 40166414f33d (7ad3eb299): in harness/graph/settled_heap.py, _leave_whole_settle sets self._waiting under the lock but starts the thread after releasing it, so a stop_waiting in that gap fails with 'cannot join thread before it is started'. Start the thread inside the lock. Test first by calling stop_waiting between the set and the start (a fake thread that records the order).
