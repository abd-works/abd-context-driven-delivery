# The Kanban's chat choice can flicker back for half a second

From the review of card 8de4e8e7858c (a01a27c60), level 5. (1) A FixSending read already in flight when a chat is chosen in the Kanban can bring back the old choice for up to 500 ms; the next read corrects it. Not seen failing; no example covers it. (2) The Send Work To Chat story test gives the panel and the Kanban the same cached FixSending object (Sessions.fix_sending, space/session/sessions.py:104), so it cannot catch a cache that updates on choose_chat but not on a board file another process wrote.
