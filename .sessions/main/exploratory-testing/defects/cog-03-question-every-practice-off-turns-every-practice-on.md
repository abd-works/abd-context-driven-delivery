# cog-03 (question) Turning the last practice off makes the selection, and every action command, cover all five practices, while the board calls the stage done

**Title** - With Stories, DDD and UX on and Clean Engineering and BDD off, turning Stories, DDD and UX off leaves no practice selected; the selection then lists the fidelities of all five practices, the generate command runs on all five (CE and BDD included) with `format=python`, and the board marks the ticket done in Discovery with the story map not started.

**Charter** - theme 7. **Tester** - Cog.

**Story** - Choose Session Practices (chat bar) and Choose Ticket Practices / "Finish a stage on the practices left on" (board). No scenario covers turning every practice off.

**Module and class** - `space/session/practices/guidance_selection.py` *GuidanceSelection._of_practices_in* (`[... if output.enabled] or self._outputs`) and `commands_on`; the board's `Ticket.is_done` (space/kanban) for the done flag.

**Severity** - question (it may be meant: the docstring of `fidelities` says "no practice selected every practice"). If it is not meant, it is a wrong result: one press of Generate on the chat bar works on two practices the person had switched off.

## Steps

Sandbox and server as in cog-01. Session `.sessions/checkout-flow/session.json`, Clean Engineering and BDD off, Stories, DDD and UX on, Discovery the only stage.

1. `session.toggle_guidance` practice `stories`, then `ddd`, then `ux`.
2. `session.guidance_selection` and read `fidelities`, `formats` and `commands.generate`.
3. `board.show`, read checkout-flow's `is_done` and progress.

## Expected

Either the last practice cannot be turned off, or no practice on means no fidelity is shown or acted on; in neither case does Generate reach Clean Engineering and BDD, which were off before and after. A stage with no practice on is not "done".

## Actual

```
practices [('stories', False), ('ddd', False), ('ux', False), ('clean_engineering', False), ('bdd', False)]
fidelities ['stories-story-map', 'ddd-bounded-context', 'ux-ia', 'clean-engineering-modules', 'bdd-behavior']
formats [('diagram', False), ('markdown', False), ('code', True)]
generate: /actions-generate stories-story-map ddd-bounded-context ux-ia clean-engineering-modules bdd-behavior session=.sessions/checkout-flow/session.json format=python
board: column Discovery, is_done True; stories-story-map enabled=False state=not_started
```

The `format=python` comes from the code group (BDD behavior's), which is chosen, so the story map, bounded-context map and IA would be asked for in Python too.

## Tier that should catch it

Unit (`session_spec.py` checks turning Stories off alone, `expect(... if practice.is_selected).to(equal([]))`, but not what fidelities and commands then hold).

## Triage (Tack)

**Needs the person; not fixed.** Severity, if the person decides it is not meant: wrong result (one press of Generate reaches practices the person switched off).

Reproduced at the unit tier: with every practice turned off, `GuidanceSelection.fidelities` lists every practice's fidelities of the stages selected, and the commands name them all.

**What the guidance says, and why it does not settle the question:**
- The selection's own guidance says this behaviour is meant. `GuidanceSelection.fidelities`: "A filter with nothing selected filters nothing, so no stage selected means every stage, and no practice selected every practice." `space/session/session_spec.py`, "that has every practice turned off": "should cover every practice's Discovery fidelity, as no practice filter".
- A story says the opposite for a neighbouring surface. `story_tests/connect-sessions-across-channels-and-apps/check-work-in-generate/check_work_in_generate_story.test.md`, scenario "Generate with no practice picked is refused": nothing is generated, and the band says to pick at least one practice.

The guidance does not say "no practice on means no practice's commands run" for the chat bar's selection, and it does say the reverse in its docstring and spec, so the change is left to the person. The choices are: keep "no filter means everything" for the selection, and refuse the action commands (or have the chat bar refuse to run them) while no practice is on, as the band story does; or make the last practice impossible to turn off. The board's `is_done` for a stage with no practice on is in `space/kanban` (Mender's), whichever is chosen.
