---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Epic: Filter Files In Files App <!-- id:ep-zw4tie -->

Map: [story-map.md](../../../.context/story-map.md#e-filter-files-in-files-app). Acceptance tests: `space/session/practices/practice_session_output_spec.py` and `space/kanban/kanban_tools_spec.py` for what the session answers; `harness/files_app/app/files/file-bar.spec.ts` for what only the page shows. The other scenarios of this epic are in [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md).

### Domain terms

- design canvas: a Claude Design canvas the UX mockup writes as files, one numbered version after another, under the UX root's `design-canvas/` folder (`design-canvas/version-N/project/canvas.json`); `design-canvas/versions.json` keeps the link each version was published at (`harness/design_canvas/versions.py` *CanvasVersions*).
- format group: the formats a filter chip stands for (`harness/markdown/format.py` `Format.GROUPS`): canvas is `claude_design`, drawn ▦.

> The example ++another project++ is the Files app opened on a project other than the CDD checkout, its server started for the CDD checkout, as [review_files_in_files_app_story.test.md](../review-files-in-files-app/review_files_in_files_app_story.test.md#example-another-project) names it.

## Story: Filter Files By Format In Files App <!-- id:st-5j3s6b -->

Requested 2026-11-16, the person: "Make sure design canvas is a filter option for UX, and that if selected a design canvas entry appears in the folder tree at the location where design canvas files / pointers live locally."

#### Scenario: Offer the canvas format while UX is on <!-- id:sc-9ocrt7 -->

*Given* the session of ticket checkout-flow has UX on and its Specification stage selected <!-- id:st-vcl2yw -->
*When* the Files app shows its format chips <!-- id:st-8h23wi -->
*Then* the canvas chip ▦ is among them, standing for claude_design, because the UX mockup writes a design canvas <!-- id:st-whsai7 -->

#### Scenario: Show a design canvas in its design-canvas folder <!-- id:sc-vh52g0 -->

*Given* the UX root of checkout-flow holds `design-canvas/version-2/project/canvas.json`, published at its link in `design-canvas/versions.json` <!-- id:st-a1lhcl -->
*And* the canvas chip ▦ is selected <!-- id:st-rdde72 -->
*When* the file bar shows its files in their folders <!-- id:st-e0wc4k -->
*Then* the design canvas is listed by the title it is published under, such as ux-mockup.version-2, in the `design-canvas` folder, beside `versions.json`, not three folders down in `version-2/project` <!-- id:st-7qg7bw -->
*And* pressing it opens the design canvas at its link in a tab of its own, not the text of `canvas.json` <!-- id:st-clpb0b -->

##### Example: another project

*Given* the Files app is opened on ++another project++, whose design-review session holds `design/ux/design-canvas/version-1/project/canvas.json`, published at its link in `design/ux/design-canvas/versions.json` <!-- id:st-x1vbbw -->
*When* the file bar lists design-review's UX mockup and story map files <!-- id:st-lk5tnq -->
*Then* the design canvas is listed by the title it is published under, ux-mockup.version-1, marked as a design canvas <!-- id:st-0j8wzd -->
*And* pressing it opens the design canvas at the link that project keeps, not the text of `canvas.json` <!-- id:st-m278hr -->

#### Scenario: List the canvas a session folder or the root holds <!-- id:sc-a3lfd0 -->

*Given* the session's root holds a published design canvas the UX mockup does not name, such as one under a finished session's folder <!-- id:st-q4o8tv -->
*When* the Files app lists every file under the session's root <!-- id:st-vd9dlx -->
*Then* the canvas's `canvas.json` is listed with the link it is published at, so it opens as the design canvas there too <!-- id:st-g2az0l -->

#### Scenario: A format press made while the list is read again is still made <!-- id:sc-suxqxc -->

Found by the hardening regression run, 2026-11-26 (`bolt-2-format-press-dropped-while-list-read-again.md`).

*Given* the Files app is reading the list again for a selection it was given, as it does as it opens or after a chip is pressed on the chat bar, and says it is filtering by the new selection <!-- id:st-un2dbs -->
*When* the Person presses the markdown chip <!-- id:st-d2c8zs -->
*Then* the session's selection has markdown chosen, and the markdown chip shows selected <!-- id:st-5d8jlv -->
*And* a second press while the Person's own press is still filtering starts no second change <!-- id:st-0wggn3 -->
