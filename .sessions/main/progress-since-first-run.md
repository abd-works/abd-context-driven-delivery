# Speed and memory: first run compared with now — 2026-12-13

First run: the figures measured before the day's work (memory-breakdown.md's first section, performance-plan-20261211.md's earlier robots). Now: after every commit on main up to 39f1207f1. Green is better, red is worse, grey is about the same.

## Speed

| What | First run | Now | |
|---|---|---|---|
| Check of one code file after a story rename | 19.8-25 s | 0.86-0.88 s | 🟢 better |
| A call held by the server's whole memory clean-up | up to 10 s | none on a call's thread (longest ping 0.31 s) | 🟢 better |
| cdd-version.read: git runs per answer | 5 or more | 1 | 🟢 better |
| Story map description edited by hand, read again | 1.6-2.4 s | 0.86-1.21 s | 🟢 better |
| Story test scenario reworded by hand, read again | 0.6-0.9 s (2.8-3.1 s first after a load) | 0.44-0.46 s | 🟢 better |
| Server opens the saved graph | 2.9 s | 2.8 s | ⚪ about the same |
| Worker starts and is ready | 6.7-6.9 s | 6.2-6.6 s | ⚪ about the same |

## Memory, for one graph

| What | First run | Now | |
|---|---|---|---|
| Server opening the saved graph, peak | 1,298 MB | 761 MB | 🟢 better |
| Server, held once the graph is open | 960 MB | 755 MB | 🟢 better |
| Worker starting, peak | 1,231 MB | 943 MB | 🟢 better |
| Worker, held once ready | 1,216 MB | 939 MB | 🟢 better |
| Worker growth over 20 edits | 84 MB | 6 MB | 🟢 better |
| Main session's worker after a day's work | 4,384 MB | 1,648 MB (the largest worker now) | 🟢 better |

## Memory, every cdd process on this machine

| What | First run | Now | |
|---|---|---|---|
| cdd server (port 47800) | 3,315 MB | 3,445 MB | 🔴 worse |
| The live server's kept graph workers | 3 workers, about 7.6 GB | 2 workers, 3,243 MB (one had stopped since the count before) | 🟢 better |
| Second cdd server on ~/.cdd/dev (port 47801) | 1.6 GB | 1,350 MB, and 2 workers of its own, 2,737 MB | 🔴 worse: it has workers now |
| All of them | about 12.7 GB | about 10.8 GB, 4.1 GB of it the second server | 🟢 a little better |

The server is still about 3.4 GB because it holds a graph for each session a chat opened, about 1 GB each. Still queued: letting a refresh's parsed nodes go (about 520 MB a worker) and the worker's second copy of its last answer (about 180 MB a worker).
