# Memory moves (card b0a8c5b2016b)

Where each of the 69 project memories in `~/.claude/projects/C--dev-abd-context-driven-delivery/memory/to-move/` goes, for the person's review. Nothing is moved or deleted yet: once the person agrees, each (a), (b) and (d) row is written into its home in that home's words, each (c) row is queued for its bot, the installer is run again after the `cdd_guidance` changes, and the lead deletes the files.

- **(a)** how robots and the lead work in this repository: `.cdd/robot-brief.md`.
- **(b)** a practice's or an always-on rule, beside the rule it extends: `cdd_guidance/practices/`, `cdd_guidance/actions/` or `cdd_guidance/rules/` (the source of `.claude/rules/`). How a lead works its robots in every repository goes in `cdd_guidance/rules/leading-robots.md`, the lead's own rule.
- **(c)** behaviour a program should do: a queue card for the bot that owns the code.
- **(d)** a durable fact about this project: the module's `.context/`.
- **(e)** nothing: already said where it belongs, or out of date.

| Memory file | Kind | Home | What is done |
|---|---|---|---|
| agent-briefs-carry-guardrails | e | `clean_engineering.md` (`hold-state-on-the-object-not-in-parameters`, `put-logic-on-the-owning-resource`, `eliminate-duplication`), which `.cdd/robot-brief.md` makes every robot follow | Nothing; the guardrails file was one refactor branch's (2026-11-07) |
| agents-md-is-editable | e | `cdd_guidance/rules/learning-from-corrections.md` ("Keeping an existing AGENTS.md accurate ... is ordinary work") | Nothing |
| answered-decisions-closed-at-once | e | `item.answer` (`tools/prompt_queue/prompt_queue.py`): keeps the answer with its date, takes the decision off at once, ticks an approval, opens a [sent back] card for the robot otherwise | Nothing |
| batch-restarts | a | `.cdd/robot-brief.md`, beside "The server serves this checkout from disk; restarts ... are the lead's" | Add: the lead restarts rarely, one `cdd.restart` for several pushed fixes, since each restart fails every chat's band calls |
| chat-ui-defects-list | a | `.cdd/robot-brief.md` | Add: every chat bar or band defect the person names goes, one line, into `.sessions/_backlog/chat-ui-defects.md` (still in use, 2026-12-11) |
| check-lane-before-repin | e | Out of date: both lanes serve checkouts on this machine and ship with `cdd.restart` (`~/.cdd/runtime.json`, `~/.cdd/dev/runtime.json`, `mode: checkout`) | Nothing |
| check-robots-alive-after-restart | e | `cdd_guidance/rules/leading-robots.md` ("Check a robot is alive before you say you wait on it") | Nothing |
| close-leaves-ticket-in-hardening | e | `Ticket.close` already leaves the ticket where it is (`space/kanban/ticket.py:138`) | Nothing |
| commit-only-in-shared-worktree | b | `cdd_guidance/rules/worktree-ownership.md`, "When another chat shares the checkout", which already holds `--only` | Add one clause: `git commit --amend --only -m` with no paths takes the whole shared index; amend with the same paths again, before pushing |
| commit-push-every-pass | e | `cdd_guidance/rules/test-timing.md` ("run the touched unit specs ... then commit and push") and the queue's robot brief ("commit that step's files before you tick it") | Nothing |
| copy-session-files-before-removing-worktree | e | `cdd_guidance/rules/worktree-ownership.md`, last bullet | Nothing |
| decision-timeout-requeue | e | The queue: robots stop at a [human review] step and `queue.hand_out` hands out other cards, never one waiting on the person | Nothing |
| dev-lane-serves-checkout | d | `harness/mcp/.context/cdr/0003-two-lanes-main-stable-features-dev.md` | Add an amendment: on the machine CDD is developed on, both lanes run in checkout mode (`--serve-from-checkout`): stable serves the main checkout, dev the graph-fixes worktree; ship with `cdd.restart`, and a plain install when skills, rules or commands changed; installs elsewhere still pin |
| dont-wait-on-slow-tests | e | `cdd_guidance/practices/tdd/tdd.md` Cadence ("push without waiting, report its result when it comes back") and `test-timing.md` | Nothing |
| drawio-viewer-check-its-root | b | `cdd_guidance/rules/drawio-viewer.md`, step 1 | Add: check the viewer on 8791 serves this checkout (its index lists this repository's diagrams); stop one started from another folder, such as `~/.cdd/runtime` |
| edit-practice-content-through-node-tools | b | `cdd_guidance/rules/mcp-fail-loud.md`, "Node tools", which still says never edit by hand | Change it to the 2026-12-11 decision the global robot brief already holds: edit the file directly by the templates and the fidelity's guidance, validate, and report the tool |
| examples-belong-to-stories | e | `cdd_guidance/rules/graph-identity.md` ("Hang a story's own examples under the story") | Nothing |
| fewer-robots-distinct-areas | b | `cdd_guidance/rules/leading-robots.md` | Add: give each robot a code area no other robot edits, and merge overlapping areas into one robot rather than adding robots |
| fix-violations-in-every-format | e | `cdd_guidance/actions/satisfy/satisfy.md` step 3 ("Fix every format") and the generate action's fix instruction (`generate.py:154`) | Nothing |
| formats-are-separate-sources | e | `cdd_guidance/rules/graph-identity.md` ("Keep each format a separate editable source") | Nothing |
| graph-first-window-vision | e | `.context/story-map.md:1696` (replaces the class boxes and app-specific links) and `harness/windows/.context/module-context.md` (a parent drives the others, filters are global) | Nothing |
| heavy-e2e-only-impacted-at-end | e | `cdd_guidance/rules/test-timing.md` and the queue's robot brief ("Test only what changed") | Nothing |
| ignore-debug-session-errors | e | `AGENTS.md` and the global robot brief ("Never ignore a failure") | Nothing |
| ignore-mern | e | `.cdd/robot-brief.md` ("Leave ... MERN and oss_portal alone") | Nothing |
| ignore-oss-pattern | e | `.cdd/robot-brief.md` ("Leave ... MERN and oss_portal alone") | Nothing |
| lane-assignment-2026-12-05 | e | Out of date (dated lane assignment) | Nothing |
| lead-reviews-scenario-text | a | `.cdd/robot-brief.md` | Add: in this repository the person does not review scenario or story test text; the robot commits it, and the lead reads the diff against the story map and the code; this overrides the queue's "leave practice content uncommitted" for that text |
| links-never-word-matching | e | `cdd_guidance/rules/graph-identity.md` ("Join nodes through links and path identities only") | Nothing |
| loop-check-every-10-minutes | b | `cdd_guidance/rules/leading-robots.md` | Add: while robots run, check on them every 10 minutes, never 20 or 30 |
| new-chats-open-their-cdd-session | e | `cdd_guidance/rules/working-with-the-person.md` ("Open the CDD session and branch first ...") | Nothing |
| new-feature-agent | d | Root `.context/module-context.md` | Add: `agents/new-feature.md` mirrors pml-web's `.claude/agents/new-feature.md`, which is edited first (the two copies differ today; see the question below) |
| no-fallback-to-legacy | b | `cdd_guidance/practices/clean_engineering/clean_engineering.md` `no-legacy-api-after-refactor`, and `cdd_guidance/rules/coding.mdc`, which mirrors it | Add: no fallback to the old approach either ("the new way, else the old one while it exists") |
| no-fixes-from-validate | e | Global robot brief ("Report what `validate` finds; fix it only when your card asks") | Nothing |
| no-reset-hard-in-shared-checkout | e | `cdd_guidance/rules/worktree-ownership.md` ("Never run `git reset --hard` ... Try a merge or cherry-pick in a scratch worktree") | Nothing |
| no-review-step-before-shown | a | `.cdd/robot-brief.md`, "Decisions for the person", the walk bullet | Add: the lead shows the output in chat before any review step for it goes on the band |
| no-use-delete | e | `clean_engineering.md` (`delete-unused-classes`, `delete-unused-operations`) | Nothing |
| node-freshness-design | d | `harness/graph/.context/` (a CDR beside `0005-session-graph-is-cached-and-filters-never-build.md`) | Write the 2026-12-08 decision: a node is fresh while its own file is unchanged since the graph kept it; a stale node is read again alone, never its children; each format is its own graph |
| open-drawio-in-viewer | e | `cdd_guidance/rules/drawio-viewer.md` | Nothing |
| plan-app-walk-before-exploring | e | pml-web's `new-feature` agent, as the memory says | Nothing |
| pml-web-on-dev-lane | e | Out of date (2026-12-04 lane lookups for repins); `.cdd/robot-brief.md` already says leave pml-web alone | Nothing |
| point-robots-at-the-architecture | e | `.cdd/robot-brief.md` ("The architecture is mandatory") | Nothing |
| proceed-without-asking-on-queue | b | `cdd_guidance/rules/leading-robots.md` | Add: work every queued card through without go-ahead questions, ending turns with a status; raise only failures and real blockers |
| quick-tests-per-pass | e | `cdd_guidance/practices/tdd/tdd.md` Cadence and `test-timing.md` | Nothing |
| read-current-functionality-before-modeling | b | `cdd_guidance/actions/generate/generate.md`, beside `do-not-invent-requirements` (today only the queue-fixes session brief says it) | Add: before generating anything, read the module, its stories and its tests for what the work touches, and build on them |
| readonly-folders-break-copytree | c | Card for Graph: `harness/graph/project_patterns_spec.py:143` | Queue: a spec that copies an example folder clears the read-only attribute on the copy before removing it, as `check_one_file_heavy_spec.py` does |
| realizations-act-on-the-object | b | `cdd_guidance/practices/stories/stories.md`, scenario realization rules, beside `repositories-called-only-by-the-flow` | Add: get the object from its owner, then call the intent's operation on it, reaching collaborators through its own references, never by name on a collection |
| release-1-2-fixes-flow | e | Out of date (finished release flow) | Nothing |
| release-notes-no-test-caveats | e | `/release` writes the notes itself: commits and completed stories (`harness/release/cdd_version.py:155`) | Nothing |
| repin-dev-not-merge-main | e | Out of date: lanes serve checkouts, shipped with `cdd.restart` | Nothing |
| repin-without-asking | e | Out of date: lanes serve checkouts, shipped with `cdd.restart` | Nothing |
| robot-description-is-bot-name | e | The hand-out's own words (`tools/prompt_queue/prompt_queue.py:148`), and the mod now takes a numbered name too (`prompt-queue.ts:2172`) | Nothing |
| run-specs-like-test-ps1 | e | `AGENTS.md` "Setup and tests" and `.cdd/robot-brief.md` (`scripts/test.ps1 -Path`) | Nothing |
| shared-cdd-runtime-pin | d | `harness/mcp/.context/cdr/0003-two-lanes-main-stable-features-dev.md` (already holds the two lanes) | Folded into the dev-lane amendment above; mod plugins show after `/reload-plugins` |
| ship-lanes-then-test | e | `cdd_guidance/practices/tdd/tdd.md` Flow B step 3 ("Hand it to the person to try ... before any wider run") | Nothing |
| single-node-edit-under-a-second | a | `.cdd/robot-brief.md` ("One node edit writes every format within one second") | Correct the line to the 2026-12-09 decision: within one second the edit is in the change log and shown in the view used; other formats follow after |
| sketch-stays-uncommitted | e | `cdd_guidance/actions/sketch/sketch.md:21` | Nothing |
| small-changes-stay-here | b | `cdd_guidance/rules/leading-robots.md` | Add: the lead makes a small change itself rather than starting a robot the person waits on, and checks a running robot before answering a status question |
| stable-lane-serves-checkout | d | `harness/mcp/.context/cdr/0003-two-lanes-main-stable-features-dev.md` | Folded into the dev-lane amendment above |
| story-tests-at-story-path | e | `cdd_guidance/rules/graph-identity.md` ("Put every story test file in its story's folder") and `AGENTS.md` | Nothing |
| tdd-order-of-operations | b | `cdd_guidance/practices/tdd/tdd.md`, beside `flow-chosen-before-code` (which already holds the rest) | Add: a small visual tweak the person watches live needs no new test; once corrected, the next try is Flow A |
| test-on-the-graph-shared-per-language | a | `.cdd/robot-brief.md`, "Practices and rules to follow", pointing at `bdd.md` **Share** | Add: a practice's support for a language is tested on the graph it reads; only the setup is per language, the assertions are shared |
| thin-slice-defect-fixing-increment | b | `cdd_guidance/practices/stories/stories.md`, beside "Change an existing system on its own spine" | Add: a small fix joins the one Defect Fixing increment, not an increment of its own |
| thin-slice-on-main | a | `.cdd/robot-brief.md` | Add: thin slice edits are made and committed on main, whichever branch's code they were checked against |
| ticket-work-in-its-own-worktree | b | `cdd_guidance/rules/working-with-the-person.md`, the "Open the CDD session and branch first" bullet | Add: merge a ticket's branch to main only when the person asks for it that pass |
| track-complete-and-backlog | e | `.gitignore` already keeps `!.sessions/_backlog/**` and `!.sessions/_complete/` | Nothing |
| updates-through-story-explorer | e | Out of date (scratch `journey_explorer.py`); `ux.render_story_canvas` renders the story explorer canvas | Nothing |
| walk-output-before-review | e | `.cdd/robot-brief.md`, "Decisions for the person" | Nothing |
| work-in-lead-chat-for-visibility | e | Out of date (2026-12-07, graph-fixes); robots now run in sub-agent mode, shown on the band | Nothing |
| work-moves-to-every-view-branch | e | Out of date (2026-12-05 branch move) | Nothing |

Counts: (a) 7, (b) 13, (c) 1, (d) 5, (e) 43.

## Questions for the person

- `agents/new-feature.md` and pml-web's `.claude/agents/new-feature.md` differ today (the copy here last changed 2026-11-23). Should the copy here still mirror pml-web's, or be removed?
- `cdd_guidance/practices/tdd/tdd.md` Cadence still runs heavy specs "every hour" and the whole unit tier after each change, where `test-timing.md` runs them once at the end; and its Flow B step 3 still says "repin it". Should tdd.md be brought in line with `test-timing.md` and the checkout lanes on this card, or on a card of its own?
