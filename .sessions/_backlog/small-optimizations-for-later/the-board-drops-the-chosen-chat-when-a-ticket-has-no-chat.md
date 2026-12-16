# The board drops the chosen chat when a ticket has no chat

From the review of card c2f90c46fb4e (card e4fa5732a4e2). Opening a ticket that has no chat of its own clears the board's chosen chat; space/kanban/app/src/kanban/ticket/ticket-chat-choice.spec.ts expects it to clear, while the shared FixSending choice keeps the earlier chat. Decide which is wanted and make the test and the board agree. The person, 2026-12-16: "who cares add to backlog".
