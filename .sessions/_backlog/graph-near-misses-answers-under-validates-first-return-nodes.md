# Graph near misses: answers under validates, first return_nodes

From card fb88b0275e0d (34b21ced5). Near misses: graph_build's "answer within 2 s while validates run" at 2.05-2.12 s under load; the first graph.return_nodes after a restart 1.4-2.5 s (UncheckedFiles.of and Stories' may_read resolving ~3,500 paths), a first read; graph.return_nodes by a name such as "return_nodes" about 3.2 s each call, since it opens the files that name it.
