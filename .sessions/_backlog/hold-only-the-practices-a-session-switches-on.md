# Hold only the practices a session switches on

From the prompt queue (item a6d28f57b549), moved to the Backlog by the person on 2026-12-13 as not that important: a practice nobody uses has no nodes, so not loading it saves nothing.

The person's order, 2026-12-13, memory 4. From the memory breakdown (.sessions/main/memory-breakdown.md): practices a session has switched off are read, held and saved anyway, about 150-200 MB a graph. Read, hold and save only the practices the session has switched on; switching one on reads it in. Test first: a session with BDD off holds no BDD nodes and its saved graph names none.

The breakdown's figures for this repository: the main session switches on only Stories and Clean Engineering, yet its graph holds BDD (83 MB of nodes and edges, 212 MB restored alone), DDD and UX (about 70 MB each), because this repository has files of those practices. Clean Engineering's rules read BDD's calls, so BDD cannot simply be left out.
