# Chat UI defects

Every chat UI defect the person mentions. The earlier list is closed in `.sessions/_complete/chat-ui-defects/`.

- **Finished robots read "1/1 not started" (2026-12-06). Fixed: a robot whose cards are all done reads done.** In the prompt queue's robot list, Ember, Quill, Juno, Pike, Vale and Ryder show "1/1 not started" though each one's only card is done. The label comes from `startedRobots` in `tools/prompt_queue/hooks/queue/prompt-queue.ts`: a robot whose Agent call the queue never saw (launched before a reload or a compaction, or with a description not starting with its name) reads as not started, whatever its cards say. A robot whose cards are all done should read done; "not started" should mean only that it has cards to do and no sub-agent.

- **Stopped-robot notice repeats for a card already done (2026-12-06).** "Anvil's sub-agent has stopped, and its card [76e1022d7ac1] is not done" arrived three times after that card was marked done with prompt-queue.done; prompt-queue.show reads it `is_done: true`. The check that sends the notice must read the card's done state from the queue before sending, and send nothing once the card is done.

- **Prompt queue failed to draw: `goals.flatMap` (2026-12-07). Fixed.** A queue stored with no `prompts`, whether an earlier version wrote it or an operation answered something other than a queue, made `robotsOf` throw on every draw, and the red line replaced the queue. Every read of the stored queue now goes through `heldQueue`, which reads such a value as a queue with no prompts, and `changeQueue` refuses an answer that is not a queue and shows it as a failure, leaving the queue as it was.

- **Chat bar guidance toggles neither toggle nor follow action presses (2026-12-07).** Pressing a practice, stage or format chip leaves it as it was, and a press of an action button does not change which chips are lit. Pressing **code** answered "another format before leaving it out" (LastFormatLeftOut from `GuidanceSelection._format_fields`). Seen while the disk was full, so session.json writes may have failed too.

- **A message to a busy chat is lost as no_composer (2026-12-07).** Two reports pml-main-desktop sent to cdd-main-desktop with chat.send kind fill failed with "the prompt box did not take it (no_composer)" while that chat's turn was running, and never arrived. A fill should wait for the turn to end, as chat.send says it does, or come in as a queued message; one that cannot be delivered must tell the sender, not fail silently in the receiver's list.

- **Running robots read "not started" when their sub-agents were launched before sub-agent mode (2026-12-07). Fixed: a robot reads working while one of its open cards has a step done or under way, whether or not the queue saw its sub-agent launched.** Widget, Cog, Zap and Bolt each have a sub-agent working (Cog already pushed df1b0ee8e), but the robot list shows them "not started": `startedRobots` holds only robots whose Agent call the queue itself saw, and these were launched by the lead with their ids before the robots were named. The queue needs a way to tie a robot name to a sub-agent already running (the lead's SendMessage to that id, or an assign that names the agent id), so the list shows what is really running. Together with the entry above, "not started" should mean only: cards to do and no sub-agent at all.

- **Board message shows failed on a refusal that is now retried (2026-12-07).** Theme 4 (ca8ce601c) keeps a refused fill waiting in the chat's mailbox and delivers it at the chat's next idle check-in, but the cdd-board mod still shows "Board message failed: ..." on each refusal, and still fills without checking `isChatBusy` at that moment, which is the race behind `no_composer`. The mod should check the chat is idle before it fills, show a refused message as waiting, and show failed only once the mailbox says so. `chat.send` over MCP still answers the Chat, not the message's receipt, so a sender reads its receipt from `chat.messages`.

- **Done cards reopen with a stray step (2026-12-07).** Bolt's done cards [59ab2779a588] and [7db098a8c056] came back open: the first with the person's question "how is that possible" and a screenshot added as a step, the second with a copy of its own card text added as a step. A message the person attaches to a done card, or a card filed again by text, should become a card of its own or an [interruption] on the card being worked, never a step that reopens a finished card; and filing a card whose text is already on the queue should not add that text as a step of itself.

- **Pressing a robot did not show its sub-agent's task (2026-12-07). Fixed (ced44b732).** The queue showed a robot's task only for a sub-agent whose Agent call it saw. A message this chat sends to an unknown sub-agent, naming one of a robot's cards as [card id], now ties that robot to the sub-agent.

- **Send-to-chat icon hides how many cards are selected (2026-12-08).** The queue's send-to-chat icon draws its picture, so the count in its glyph (⇢N) never shows; the person selected a card and could not find the "line with the number". Show the count on the icon (or beside it) once a card is selected, and make the icon stand out while cards are selected.

- (2026-12-08) The failure line in the chat bar is too loud: show failures as an icon that expands on a press and pulses briefly when a new failure arrives. Queue card 97b30a75a4c7.

- **A failure that was fixed keeps offering its Fix button (2026-12-08).** The same increment.rename refusal came back four times, once for each call that failed with it ("Deferred", then "Deffered"), even after its fix was reported with failure-fix.report. The chat bar keeps one failure for each call, and a fix reported for the failure's words should clear every failure with those words.

- **Selecting a card squeezes its steps to one word a line (2026-12-08).** In the queue band, a selected card's step text wraps in a column a word or two wide ("Reload / once / no / robot is / running"), under the "✓ 4 done" toggle. The steps should take the band's full width under the card's number. Queue card 5c0b80f87b18, Gears.

- **A robot with more cards than fit cannot be scrolled past (2026-12-10).** When a robot in the prompt queue holds more cards than the chat bar shows at once, scrolling past that robot does not stay: when the scroll ends, the list jumps back to the robot. The queue band should keep the scroll position the person chose, and should move to a robot only when the person presses it.

- **The queue band's scrolling drives the person nuts (2026-12-11).** The band is much faster now, but its scrolling still gets in the way. Queue card 85154588e11a, robot Queue.

- **The band's "0/2" step-count tooltip is unwanted (2026-12-11).** Remove it. Queue card 85154588e11a, robot Queue.
