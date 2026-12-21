---
description: 'Release the CDD version in pyproject.toml, never on red.'
---

Release the CDD version in pyproject.toml, never on red. /version sets the number; this tags and publishes
it, changing no file. A version already released is refused: run /version first.
1. Analyse every change since the previous release before anything is tested: the commits since the latest
   release tag (`latest`) and what they changed, and every ticket in the board's Hardening column, each with its
   stories, its scenarios, and the modules and tests its commits changed. Find each ticket's commits by its name
   and its subject in the commit messages, and read the code and tests they changed: a ticket's description file
   and handoff say what was planned, not what was built, and a ticket judged from them can be left out of the
   release with its code untested. Tell the person what each ticket changed and what else those changes could
   affect, because hardening tests the changes and the areas they reach, and a change nobody listed is a change
   nobody tests.
2. Harden the release with the practice that holds the behaviour each change made: Stories hardening
   (`stories-hardening`) for a ticket whose behaviour is stories on the story map, with scenarios and story tests
   under `story_tests/`; BDD hardening (`bdd-hardening`) for behaviour that only a module's behaviour specs
   (`*_spec.py`) state; both when the release holds both. Test every piece of functionality of every ticket in
   the Hardening column, with at least one theme for each ticket, so no ticket reaches production without being
   tested as a whole beside the others. Run the exploratory testing and the fixes on the prompt queue (/queue)
   unless the person asks otherwise: each charter a card assigned to its own tester robot, and each defect a
   `[defect]` card assigned to the fixing robot that owns its code area, so the person sees on the queue who is
   testing and fixing what while it runs. Run hardening to its end: exploratory testing with every defect fixed
   and committed, then the regression run the person accepts. Release nothing while a ticket of the release is
   still being hardened, because a defect found after the release ships to everyone who installs it.
3. Run the e2e tier, then the heavy tier, each to its end in the background from the repository's folder with
   the main checkout's Python: `.venv/Scripts/python -m harness.release.test_runs e2e .`, then the same
   with heavy. Each records its result in the cdd home. When a tier fails, find the cause, fix it, commit, and
   run that tier again, then the other, until both pass on the same commit.
4. Call this with publish false. It refuses with ReleaseOnRed unless the latest e2e and heavy runs passed on
   HEAD, and with ReleaseAlreadyTagged when the version already has its tag here or on origin; otherwise it answers the version and
   its release notes: the commits and the completed stories
   since the previous release tag. It changes nothing.
5. Show the person the version and the notes, and ask before publishing, since publishing creates a public
   GitHub release.
6. On their yes, call this with publish true. It pushes HEAD, tags it v<version> and pushes the tag, and runs
   gh release create with the notes.
7. Hand the person release_url, the release's page on the repository.

Use MCP tool: `cdd-version.release(publish: 'bool' = False)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
