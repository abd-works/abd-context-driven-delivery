# Story step after an untyped or aliased member not relinked

From card 155125af8de0 (aba07da93), Reader's report: a story step after a member that writes no return type, or whose type changes only through an import alias, is still not relinked, because no fact Stories reads changes in that case. Clean Engineering code and TDD tests do relink in both cases. No such step found in this repository. Level 5: rare, no project holds it.
