# Capturing corrections automatically: evidence from 2026-12-01 to 2026-12-16

Read-only research. Scripts and samples are in this scratchpad folder: scan.py, scan_sub.py, pat.py, pat2.py, reopen.py, tie.py, sample_match.txt, sample_nonmatch.txt, s2_match.txt, s2_nonmatch.txt.

## Data and how a human message was told apart

- 170 main-chat transcripts (8.4 GB) changed since 2026-11-30, from every `C--dev-abd-cdd-*` and `C--dev-abd-context-driven-delivery*` folder, streamed line by line. Robot transcripts (`*/subagents/*.jsonl`) were scanned only for queue tool calls.
- **Human text is exact in the transcript:** a `type: "user"` record whose `origin.kind` is `"human"`. Everything else is a different kind: `plugin` (prompt-queue hand-outs, the cdd-board Fix/debug button), `peer` (robot reports), `task-notification`, compaction summaries, tool results. No guessing needed.
- From the human text I removed what the person did not type: `<pasted_content>` blocks, `<artifact-view-context>` viewer state, the wrapper of an artifact comment (keeping only the `>` comment lines), system reminders, and relayed messages ("From chat …", "From lead …").
- An interruption is a user record whose text holds `[Request interrupted by user` (87 as text, 1 inside a tool result).

## 1. Counts, patterns, precision and recall

| | Count, 2026-12-01..16 |
|---|---|
| Human messages | 2,226 (2,124 with typed text after stripping) |
| Interruptions | 88 |
| Chats with human messages | 59 |
| Messages matched by keyword set v1 | 321 (15%) |
| Messages matched by wider keyword set v2 | 489 (23%) |

Keyword set v1: wtf, ffs, wrong, "no" at start, not what, why did you, why are you, again, still, I said, I told, broken, doesn't/didn't/not work, you didn't/never/missed/forgot, stop, not done, isn't done, not fixed, nonsense, garbage, stupid, seriously, what the, ugh.
v2 adds: misspelt no (nio, nno, nah), dude, forgot, swearing, "??", should/shouldn't, not right/aligned/loading/the same, conflate, don't do/ask/show/run/use, look at the code, why would/is/does, supposed to, joke, never, instead, insults; and drops bare "try again".

Hand-read samples (a correction = the person says the agent's work, product or behaviour is wrong, not a new request, an approval, or an answer to a neutral question):

| Set | Sample | Corrections | Estimate |
|---|---|---|---|
| v1 matches | 40 | 32 | precision about 80% |
| v1 non-matches | 40 | 12 | 30% of non-matches are corrections |
| v2 matches | 40 | 30 | precision about 75% |
| v2 non-matches | 40 | 16 | 40% of non-matches are corrections |

- Estimated corrections in the period: v1 gives 0.8 x 321 + 0.3 x 1,803 = about 800; v2 gives 0.75 x 489 + 0.4 x 1,635 = about 1,000. **Roughly 40% of everything the person types is a correction** (wide margin: samples of 40).
- **Recall of keyword patterns is only about one third** (v1 about 32%, v2 about 36%). Widening the list raised matches but lost precision and barely moved recall. The misses are plain-language corrections with no marker word: "should take full width its really narrow", "you need add node to other node, move node", "links dont go anywhere!", "I want the markdown first, then specs and classes". Typos are heavy ("dont wrok", "noithng happesn"), so word lists break.
- False positives are approvals and own-mind changes ("yes stop it", "Stop and log it", "actually F that, stop"), answers to the agent's question ("no - its core to CE"), and "still"/"again" in neutral questions.

Per day (typed human messages / v1 matches / interruptions):

| Day | Human | v1 match | Interrupts |
|---|---|---|---|
| 12-01 | 57 | 3 | 5 |
| 12-02 | 85 | 10 | 2 |
| 12-03 | 35 | 3 | 1 |
| 12-04 | 23 | 5 | 1 |
| 12-05 | 95 | 17 | 5 |
| 12-06 | 103 | 17 | 4 |
| 12-07 | 305 | 41 | 18 |
| 12-08 | 264 | 42 | 14 |
| 12-09 | 245 | 36 | 11 |
| 12-10 | 165 | 27 | 6 |
| 12-11 | 211 | 38 | 7 |
| 12-12 | 4 | 0 | 0 |
| 12-13 | 65 | 7 | 0 |
| 12-14 | 233 | 34 | 5 |
| 12-15 | 187 | 31 | 8 |
| 12-16 | 47 | 10 | 1 |

Busiest chats (human / v1 match / interrupts): context-driven-delivery 95015c6b 316/54/9; f29ceb88 200/37/12; graph-fixes c2d37a3b 191/21/9; 675abeb0 141/17/0; graph-fixes ab679c82 117/21/5; graph-fixes a2fe5559 116/19/10; e0e3aa50 115/16/2; 2e7affd5 74/18/2; every-view c02a64d3 67/11/2. The top 9 of 59 chats hold 63% of human messages.

**Interruptions:** 76 of 88 are followed by a human message within 5 minutes. By hand-reading 20 of them, about 13 (65%) are corrections ("why are you running scans on every change?", "why are u designing screens?", "where is Sparky, this is insane how slow it is"). Only 34% of those follow-ups match the v2 keywords. An interruption is a strong, cheap marker, but only about 10% of all corrections come with one.

## 2. What the queue records

- `item.reopen` was called **once** in the period (card b9425cd866d9, "Not done: the graph held in memory is still three times the file").
- `item.add_interruption` (and the older `prompt-queue_add_interruption`) was called **466 times**, almost all by lead chats (6 by robots). It files a person's message under a card as an `[interruption]` step and reopens a done card. In the queue files there are 519 unique `[interruption]` steps on 191 cards. A sample of the texts: about 30% say outright that they come from the person ("The person, 2026-12-15: …", "Comment 51fdd3f1 …"), about 18% are relays from other chats or reviews, and the rest carry no source.
- **Cards marked done then reopened** (an `item_done` followed by a reopen or an interruption on the same card, main chats plus robots): **8 of 1,339 cards marked done**, a median 17 minutes after the done. Leads usually make a new card instead of reopening.
- `item.answer`: 24 calls. Queue files hold 37 unique `[sent back]` steps (the person's review answer turned into a new card) and 92 `[human review]` steps.
- Robot run log (`~/.claude/cdd-chats/*/robot-runs.jsonl`): 980 runs on 567 cards (355 done, 595 stopped not done, 29 waiting on the person). **35 cards were run again after a run that ended done**, which is a better "reported done, then reopened" figure than the 8 found from tool calls.
- **The queue keeps no history of reopens.** A card has `is_done` and steps, with no event or date for reopened, interrupted or sent back. An archive snapshot cannot show that a card was done and then reopened.

## 3. Fifteen real corrections, each with its category

| # | The person's words (cut short) | What was wrong | Category |
|---|---|---|---|
| 1 | "the second time i move a story it puts it back on save" | Fix reported, bug still there | Premature completion |
| 2 | "queue still empty" | Agent said the queue was loaded | Premature completion |
| 3 | "Not done: the graph held in memory is still three times the file" (card b9425cd866d9) | Lead closed the card when one number improved | Premature completion |
| 4 | "the mockup panel is a joke … did you generate by hand?" | Mockup made without the UX practice | Ignored UX instructions / guidance |
| 5 | "you dont show it at all you are in a file explorer" | Screen showed names and tags, not files | Ignored UX instructions |
| 6 | "you are literally modelling the same behaviour as current file explorer" | Copied the old design | Ignored UX instructions |
| 7 | "we changed that to parent nested naming look at the code" | Agent did not read the code | Ignored architecture context |
| 8 | "harness/panes/ looks wrong … following /patterns-cdd-architecture" | Module placed against the architecture pattern | Ignored architecture context |
| 9 | "you forgot the architecture 3 times!" | Repeated miss | Ignored architecture context |
| 10 | "told to not run long things after every small change but to batch" | Ran heavy specs after each change | Slow or brittle process |
| 11 | "only unit tests! do heavy at the end ffs" | Same rule broken again | Slow or brittle process |
| 12 | "bots still seem really slow at getting things done" | Robots took too long | Inefficient robot |
| 13 | "Stop asking to rep in just do it" | Asked permission for routine steps | New: over-asking |
| 14 | "again your english is shit wtf does this sentence mean" | Report unreadable | New: unclear communication |
| 15 | "stop ignoring failures please" | Chat-bar failures left without cards | New: failures ignored |

Other categories seen: **the person's instruction ignored or repeated** ("I said you need to find out what lanes it's in"), **wrong priority** ("make sure micro performance problems stay at the bottom of the queue"), **unrequested scope** ("we aren't testing git, this is not a scenario!", "why are u designing screens?"), **wrong session or branch** ("work in correct session ffs").

Rough mix of the 32 corrections in the v1 match sample: premature completion 7, ignored UX or practice guidance 7, inefficient robot or lead 4, slow or runaway process 3, ignored architecture context 3, unclear communication 2, ignored instruction 2, over-asking 1, failures ignored 1, misunderstood requirement 1, other 1.

## 4. Can a correction be tied to a card and a run automatically?

For the 321 v1 matches, looking around each message in the same chat:

| Evidence | Share |
|---|---|
| Card id typed in the person's own text | 2% (7) |
| Card id in the assistant message the person answered | 24% (78) |
| `add_interruption` within 10 minutes after the message | 31% (101) |
| Any queue call with a card id in the 10 minutes after | 58% (186) |
| Any queue call in the 30 minutes before | 66% (211) |
| One of those cards has a robot run within 6 hours | 31% (99) |
| **Strong tie** (id in the text, in the reply answered, or an interruption after) | **47% (150)** |
| Any of the above | 74% (236) |

I checked 10 strong ties where an interruption followed. About 5 or 6 filed the same complaint under the card. The others filed unrelated work, or the person's message was a nudge such as "ffs what are u waiting for". **So a card can be found automatically for about half of the corrections, and it is the right card for only about 30% of them.** Interruptions do worse: 29 of 88 have a strong tie. The link to a run is weaker still. The run log keeps only robot, card, time and outcome, with no chat, run id or transcript, so a run can be matched only by card and time.

The only exact link today is the one the lead writes: `item.add_interruption` with a card id and the person's words. The lead already does this 466 times in 16 days, but it does not say whether the message is a correction or a new request.

## 5. corrections.log compared with the transcripts

- 29 `corrections.log` files in each checkout. Lines dated 2026-12-01..16: 34 in abd-cdd-graph-fixes and 35 in abd-context-driven-delivery, mostly the same entries. That is **about 35 to 40 unique entries**, and git shows commits to them on 10 of the 16 days.
- The transcripts hold **about 800 to 1,000 corrections**, and even keywords alone find about 260 real ones. **corrections.log captures about 4% of corrections** (1 in 20 to 25). Entries are written when an agent decides a correction was a generation miss, so the frequent kinds (premature completion, slow process, robot efficiency) hardly ever reach it.
- Only one session log (graph-fixes) mentions a correction.

## Recommended capture design (simple)

1. **Read the human turn where it already sits, the transcript.** `origin.kind == "human"` gives the person's messages exactly. Interruptions are also exact.
2. **Classify each human message with a small model**, not with keywords. Give it the assistant message just before and the person's message, with the wrappers stripped as above. Ask one question: is this a correction, and which category. Keywords reach only about a third of corrections at 75 to 80% precision, and the misses are plain sentences full of typos, which a model reads well. Use the keyword hits as a quick first-pass check and for testing: they are 75 to 80% right, so they make a cheap labelled seed set. Assume the classifier can be tuned to about 85 to 90% precision and recall. This is an estimate to check on the 160 messages hand-labelled here (in the sample files).
3. **Treat an interruption as a correction candidate on its own**, and classify the next human message within 5 minutes as its text (about 65% are corrections).
4. **Tie the correction to a card through the queue, not by guesswork.** Add a `kind` to `item.add_interruption` and to sent-back answers (correction or new work), plus the transcript message uuid of the person's words. The lead already files most of the person's messages this way, so the card id and the exact words arrive together. Have the queue record a dated event when a card is reopened, interrupted or sent back after it was done. Today `is_done` is simply overwritten, so "reported done then reopened" (8 by tool calls, 35 by the run log) can only be worked out after the fact.
5. **Give each run record a run id and the robot's transcript (agent) id.** The run log then joins to the transcript and the card without matching by time window.
6. **Log the result automatically** (one line per correction: time, chat, card if known, category, the person's words, message uuid), so nobody has to write corrections.log by hand. Keep corrections.log for the generation misses a person confirms.

Expected outcome: nearly every correction caught (classifier on every human message plus interruptions, against about 4% caught today). About half of them get a card automatically, rising to most of those the lead files once interruptions carry a kind and a message uuid. Corrections given in chat with no queue action stay tied only to the chat and its time.
