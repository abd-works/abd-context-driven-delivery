# Story tests that depend on which toolsets ran before

From card b7d50a767c7d: importing space.kanban.ticket registers for the whole process how a session's starting stage is found, so a story test that never loads Ticket passes alone and fails after one that does. Other story tests that start toolsets without Ticket may depend on run order the same way (none seen failing). Also ACTION_CATALOGUE.writing_step raises StopIteration when no actions are registered, as in a process that loads Ticket but not cdd_guidance.actions; the cdd server always registers them.
