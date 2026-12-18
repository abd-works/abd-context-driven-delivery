# Kanban failure telling: minute starts before delivery

From the review of ad1ef258e11e (6df384648), space/kanban/app/src/kanban/board/page-failures.ts: (1) toldAt is stamped when a send is tried, even if the chat was not reached, so a failure that comes back inside the minute is told late (never lost); stamp it only after a delivered send. (2) A held-back telling still sends if the failure ended again before the minute; drop it in answered. (3) A failure whose text changes every time (ids, times) is never held back and could flood the chat.
