# Chat UI defects

Every chat UI defect the person mentions. The earlier list is closed in `.sessions/_complete/chat-ui-defects/`.

- **Finished robots read "1/1 not started" (2026-12-06).** In the prompt queue's robot list, Ember, Quill, Juno, Pike, Vale and Ryder show "1/1 not started" though each one's only card is done. The label comes from `startedRobots` in `tools/prompt_queue/hooks/queue/prompt-queue.ts`: a robot whose Agent call the queue never saw (launched before a reload or a compaction, or with a description not starting with its name) reads as not started, whatever its cards say. A robot whose cards are all done should read done; "not started" should mean only that it has cards to do and no sub-agent.

- **Stopped-robot notice repeats for a card already done (2026-12-06).** "Anvil's sub-agent has stopped, and its card [76e1022d7ac1] is not done" arrived three times after that card was marked done with prompt-queue.done; prompt-queue.show reads it `is_done: true`. The check that sends the notice must read the card's done state from the queue before sending, and send nothing once the card is done.
