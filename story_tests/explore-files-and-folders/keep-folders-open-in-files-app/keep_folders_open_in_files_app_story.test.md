---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Keep Folders Open In Files App

Requested (the person, 2026-12-02): "we should only open top level folders by default - and remember open and closed state of folders when changing the filter"; "when you open a folder reveal its immediate children not the whole tree expanded". Seen live on pml-web's main session the same day: All files opened all 515 of its folders, and opening one showed every folder under it open. Browser test: `keep-folders-open-in-files-app.story.ui_e2e_spec.py`; unit: `panel/apps/guidance_panel/shared/files/file-bar.spec.ts`.

#### Scenario: Open on Session files, changed work in orange

*Given* ticket checkout-flow's *space/kanban/ticket.py* changed since its last commit
*When* the Person opens the Files app on checkout-flow
*Then* Session files are shown, those of the chosen practices, stages, fidelities and formats
*And* *space/kanban*, the top folder holding the changed file, shows in orange

#### Scenario: Show only the top folders, each closed, as the tree shows

Corrected by the person (2026-12-02): every folder starts closed, so All files shows only the top folders, as their screenshot of *src* and *tests/.context* both closed shows.

*Given* the session of ticket design-review lists files in the top folder *design*, and in the folders inside it *design/.context* and *design/ux/design-canvas*
*When* the file bar shows All files in their folders
*Then* *design* is closed
*And* *design/.context* and *design/ux/design-canvas* do not show

#### Scenario: Open a folder one level

*Given* *design* is closed, holding the folders *design/.context* and *design/ux/design-canvas*
*When* the Person opens *design*
*Then* *design* is open, showing *design/ux/design-canvas* closed

#### Scenario: Keep each folder open or closed when the filter changes

*Given* the Person opened *design*, and opened *design/.context* and closed it again
*When* the Person lists This session, then All files again
*Then* *design/.context* is still closed and *design* still open
*And* *design/ux/design-canvas*, which the Person never opened, is still closed

#### Scenario: Keep a folder open when the filter shows it apart from the folder it held alone

*Given* the Person opened *design/ux/design-canvas/version-1/project*, shown as one row because *design/ux/design-canvas* held nothing else
*When* a filter lists *design/ux/design-canvas/versions.json* too, so the two folders show as rows of their own
*Then* *design/ux/design-canvas* is open
