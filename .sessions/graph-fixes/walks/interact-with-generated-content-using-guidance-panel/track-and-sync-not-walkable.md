# Track And Sync Changes In Git: stories not walkable

Looked at by the AI, 2026-12-19, live app at 5dc622551. Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/track-and-sync-changes-in-git/sync_session_branch_with_git_story.test.md and story_tests/interact-with-generated-content-using-guidance-panel/track-and-sync-changes-in-git/track_changes_in_git_story.test.md. Each of these pulls, commits or pushes from the app, which a walk on the person's checkout must not do. The guidance panel draws no Pull, Push, Push to main or Accept (its accessibility tree holds no control named push or pull).

| Story | Scenarios | Verdict | What proves it |
|---|---|---|---|
| Pull Latest | 5 | not walkable, and not built | Repo.pull is not built and the panel has no git row (RepoView, guidance-panel-model.md); no test proves it. |
| Record Accepted Pass Changes In Its Commit | 5 | not walkable, and not built | No session.commit_pass in the code; no test proves it. |
| Record Action Changes In Its Commit | 1 | not walkable, and not built | As above. |
| Record Correction In Its Own Commit | 1 | not walkable, and not built | As above. |
| Push Change On Accept | 2 | not walkable, and not built | The panel has no Accept; no test proves it. |
| Push Work | 8 | not walkable | push-work/push_work_story.test.py passes (the Repo's push); push-work.story.ui.test.tsx fails at its first step by design, as the panel draws no git row yet (guidance-panel-git.tsx). |
| Push Session To Main | 8 | not walkable | push-session-to-main/push_session_to_main_story.test.py passes; push-session-to-main.story.ui.test.tsx as for Push Work. |
