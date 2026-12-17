# harness/evals/traces

- **Purpose:** What happened on each card: one run record for each run of a robot, a review or the lead, read from its transcript when it ends or converted later from the transcripts Claude Code keeps, and one queue event for each change the queue overwrites (done, reopened, interrupted, sent back), kept beside the card archives in .sessions/<session>/queue-archive/runs.jsonl and events.jsonl.
