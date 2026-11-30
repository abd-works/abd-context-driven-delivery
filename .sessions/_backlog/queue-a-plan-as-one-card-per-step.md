# Queue a plan as one card per step

When the person approves a plan of separate pieces of work and asks for it to be queued, each piece should go on the prompt queue as its own card, in plan order (`prompt-queue.add_all`). Today the agent puts the whole plan on one card and attaches the pieces as that card's steps with `set_steps`. That happened on 2026-11-30 with the ten build steps of CDR 0005, and the person had to ask for it to be split.

Where the behaviour comes from: the prompt.submit hook text in `tools/prompt_queue/prompt_queue.py`, which says new work goes on "as a card of its own" and that its parts are given as steps. Keep `set_steps` for one goal's own task list. A plan made of separate pieces of work gets one card per piece. Keep `tools/.context/tools-model.md` and the prompt queue's own `.context/` in line with it, and cover the wording in `tools/prompt_queue/prompt_queue_spec.py`.

Also check: just before the combined card was removed, all ten of its steps showed as done, with the step pointer at 10. No agent had marked them and none of the work had been done. Find out what set them.
