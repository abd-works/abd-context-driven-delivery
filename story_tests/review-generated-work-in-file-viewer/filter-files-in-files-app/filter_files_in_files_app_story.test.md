---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Filter Files In Files App

Map: [story-map.md](../../../.context/story-map.md#e-filter-files-in-files-app). Acceptance tests: `space/session/practices/practice_session_output_spec.py` and `space/kanban/kanban_tools_spec.py` for what the session answers; `harness/files_app/app/files/file-bar.spec.ts` for what only the page shows. The other scenarios of this epic are in [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md).

### Domain terms

- design canvas: a Claude Design canvas the UX mockup writes as files, one numbered version after another, under the UX root's `design-canvas/` folder (`design-canvas/version-N/project/canvas.json`); `design-canvas/versions.json` keeps the link each version was published at (`harness/design_canvas/versions.py` *CanvasVersions*).
- format group: the formats a filter chip stands for (`harness/markdown/format.py` `Format.GROUPS`): canvas is `claude_design`, drawn ▦.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md#example-another-project) names it.

## Story: Filter Files By Format In Files App

Requested 2026-11-16, the person: "Make sure design canvas is a filter option for UX, and that if selected a design canvas entry appears in the folder tree at the location where design canvas files / pointers live locally."

#### Scenario: Offer the canvas format while UX is on

*Given* the session of ticket checkout-flow has UX on and its Specification stage selected
*When* the Files app shows its format chips
*Then* the canvas chip ▦ is among them, standing for claude_design, because the UX mockup writes a design canvas

#### Scenario: Show a design canvas in its design-canvas folder

*Given* the UX root of checkout-flow holds `design-canvas/version-2/project/canvas.json`, published at its link in `design-canvas/versions.json`
*And* the canvas chip ▦ is selected
*When* the file bar shows its files in their folders
*Then* the design canvas is listed by the title it is published under, such as ux-mockup.version-2, in the `design-canvas` folder, beside `versions.json`, not three folders down in `version-2/project`
*And* pressing it opens the design canvas at its link in a tab of its own, not the text of `canvas.json`

##### Example: another project

*Given* the Files app is opened on ++another project++, whose design-review session holds `design/ux/design-canvas/version-1/project/canvas.json`, published at its link in `design/ux/design-canvas/versions.json`
*When* the file bar lists design-review's UX mockup and story map files
*Then* the design canvas is listed by the title it is published under, ux-mockup.version-1, marked as a design canvas
*And* pressing it opens the design canvas at the link that project keeps, not the text of `canvas.json`

#### Scenario: List the canvas a session folder or the root holds

*Given* the session's root holds a published design canvas the UX mockup does not name, such as one under a finished session's folder
*When* the Files app lists every file under the session's root
*Then* the canvas's `canvas.json` is listed with the link it is published at, so it opens as the design canvas there too

#### Scenario: A format press made while the list is read again is still made

Found by the hardening regression run, 2026-11-26 (`bolt-2-format-press-dropped-while-list-read-again.md`).

*Given* the Files app is reading the list again for a selection it was given, as it does as it opens or after a chip is pressed on the chat bar, and says it is filtering by the new selection
*When* the Person presses the markdown chip
*Then* the session's selection has markdown chosen, and the markdown chip shows selected
*And* a second press while the Person's own press is still filtering starts no second change
