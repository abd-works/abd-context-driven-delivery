# ember-02: a comment on a violation is keyed by rule and line number, so after the file's lines move it shows on another violation, and is sent with stale lines and an old report

- **Charter:** 1, board comments reach the right file and chat
- **Tester:** Ember
- **Story:** Move Work Forward On Session Board > Validate Fidelity Outputs On Board > Comment On Report Violation; no scenario covers a comment whose file changes before it is sent.
- **Module and class:** `space/kanban/report.py`, `ReportedViolation.comment_subject` (anchor `"{fidelity} violation {rule} at {file}:{line}"`); `space/session/files/file_comments.py`, `SubjectComment` (the `about` text frozen when the comment was written); the board's `TicketComments.targetOn` matches comments to violations by that anchor.
- **Severity:** wrong result.

## Steps

Sandbox server from the build under test (16e09201d); ticket `book-pet-visits` in Specification, `stories-scenarios` validated.

1. `story_tests/manage-pets/register-pets/register_pets_story.test.md` has `*When* upload` and `*Then* ok`; the report lists `plain-english-gwt-steps` on each (lines 24 and 25 at this point).
2. Comment on the `When upload` violation, not sent: `file-comments.add_about(subject="stories-scenarios violation plain-english-gwt-steps at story_tests/manage-pets/register-pets/register_pets_story.test.md:24", about=<its comment_subject.about>, text="Name the upload operation: the Owner uploads a photo of Rex")`. (A second comment sat on the `Then ok` violation at line 23 from an earlier read.)
3. The agent edits the file, removing one line above the scenario (as any fix of an earlier violation does). `When upload` is now line 23 and `Then ok` line 24.
4. `validate.validate(guidance=[stories-scenarios])`, then `ticket.violations`.
5. Match `file-comments.show`'s subject comments to the violations by anchor, as the board does.
6. `file-comments.send` the comment at `...:24` to a connected chat; read `chat.messages`.

## Expected

A comment stays on the violation it was written on (the `When upload` step), or, when that violation is gone, it shows as no longer on any violation; what is sent tells the chat the step and line as the file now reads, from the latest report ("one comment to each rule at each place", Comment On Report Violation; the scenario's message "names ... the error ... with the content that failed").

## Actual

The two comments swap violations:

```
COMMENT ...register_pets_story.test.md:23 | Say what the Owner sees: the photo shows | shows on violation: Step 'upload' looks like an identifier
COMMENT ...register_pets_story.test.md:24 | Name the upload operation: the Owner upl | shows on violation: Step 'ok' looks like an identifier
```

The comment about naming the upload now shows under the `ok` step's violation. Sent, it tells the chat:

```
...register_pets_story.test.md:24: Step 'upload' looks like an identifier ...
> 24 | *When* upload
```

while line 24 of the file is `*Then* ok`, and names the superseded report `stories-scenarios-20261206T021842.md`. When the shift lands on no violation of the same rule, the comment shows on nothing on the board yet is still sent by Send all (`send_open`).

## Tier that should catch it

Unit: a `report_prompts_spec.py` / board story domain example that comments on a violation, moves its lines, and reads the report again. No test changes the file between the comment and the next report.
