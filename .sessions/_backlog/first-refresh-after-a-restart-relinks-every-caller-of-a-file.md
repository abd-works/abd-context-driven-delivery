# First refresh after a restart relinks every caller of a file

From Reader's card a3160cd96bba (aac5bb56f): when the text a file was last parsed from is not kept, as on the first refresh after the graph opens from its save, every called method of that file counts as changed, so all its callers are linked again once. Safe, but slow once per heavily called file after a restart. Also: the epic-to-module links are rebuilt only for epics of steps linked again; a scenario removed whole is not covered (seen in no project).
