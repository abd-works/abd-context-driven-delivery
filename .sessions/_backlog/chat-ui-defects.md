# Chat UI defects

Every chat UI defect the person mentions. The earlier list is closed in `.sessions/_complete/chat-ui-defects/`.

- **Finished robots read "1/1 not started" (2026-12-06).** In the prompt queue's robot list, Ember, Quill, Juno, Pike, Vale and Ryder show "1/1 not started" though each one's only card is done. The label comes from `startedRobots` in `tools/prompt_queue/hooks/queue/prompt-queue.ts`: a robot whose Agent call the queue never saw (launched before a reload or a compaction, or with a description not starting with its name) reads as not started, whatever its cards say. A robot whose cards are all done should read done; "not started" should mean only that it has cards to do and no sub-agent.

- **Stopped-robot notice repeats for a card already done (2026-12-06).** "Anvil's sub-agent has stopped, and its card [76e1022d7ac1] is not done" arrived three times after that card was marked done with prompt-queue.done; prompt-queue.show reads it `is_done: true`. The check that sends the notice must read the card's done state from the queue before sending, and send nothing once the card is done.

- **Prompt queue failed to draw: `goals.flatMap` (2026-12-07). Fixed.** A queue stored with no `prompts`, whether an earlier version wrote it or an operation answered something other than a queue, made `robotsOf` throw on every draw, and the red line replaced the queue. Every read of the stored queue now goes through `heldQueue`, which reads such a value as a queue with no prompts, and `changeQueue` refuses an answer that is not a queue and shows it as a failure, leaving the queue as it was.

- **Chat bar guidance toggles neither toggle nor follow action presses (2026-12-07).** Pressing a practice, stage or format chip leaves it as it was, and a press of an action button does not change which chips are lit. Pressing **code** answered "another format before leaving it out" (LastFormatLeftOut from `GuidanceSelection._format_fields`). Seen while the disk was full, so session.json writes may have failed too.

- **A message to a busy chat is lost as no_composer (2026-12-07).** Two reports pml-main-desktop sent to cdd-main-desktop with chat.send kind fill failed with "the prompt box did not take it (no_composer)" while that chat's turn was running, and never arrived. A fill should wait for the turn to end, as chat.send says it does, or come in as a queued message; one that cannot be delivered must tell the sender, not fail silently in the receiver's list.
