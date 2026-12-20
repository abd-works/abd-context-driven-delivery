# Sanity rules against workarounds that hide slow code

Add a few baseline sanity rules to the Clean Engineering code fidelity, so a slow operation is fixed at its cause and not hidden behind machinery built around it. The person, 2026-12-20: "we need some baseline sanity rules to prevent complicated solutions masking inefficient code; don't know what that looks like".

What happened on graph-fixes, 2026-12-20:
- Slow calls, such as a one-file check reading the whole graph and a tree build holding the graph's lock, were worked around one at a time with five separate sets of worker threads: long calls, graph-free calls, other-lane calls, news waits and restarts.
- Lock-yielding between steps was proposed on top of those.
- The real fix was to make each call touch only the nodes it needs.

Ideas to weigh; the shape is undecided:
- A call that needs a few nodes reads no more than those: work proportional to the change, never to the whole graph or repository.
- A new thread pool, lane, priority or yielding scheme is allowed only with a measured cause that cannot be removed. Otherwise fix the slow work.
- Threads or async only for work that is long by nature: waiting on news, on another process, or on a whole-repository job.
- Every workaround for slowness names the slow operation it hides and a card to remove it.
