---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Sync Session Branch With Git

The guidance panel's repository buttons push, push to main and pull the open session's branch, for the folder the chat works in, on every session, main included (`space/guidance_panel/.context/guidance-panel-model.md`, RepoView). Push commits the work and pushes it, so there is no Commit of its own (the person, 2026-12-10).

### Domain terms

- [Repo](../../../space/repo/.context/repo-model.md#repo) — the local git clone of the project being worked on: its branches, its commits, and the main clone beside its worktrees.
- [WorkingTree](../../../space/repo/.context/repo-model.md#workingtree) — one checkout's work not committed yet, and committing it.
- [Commit](../../../space/repo/.context/repo-model.md#commit) — one git commit, with its sha and message.
- [session](../../../space/session/.context/session-model.md#session) — the open session, working on its own branch in its own worktree, or on main in the main clone.
- ++default branch++ — the branch origin's HEAD names, else main or master, whichever the repository has (`Repo.default_branch`).

> In steps: ++example++ names a row of a table below. Italic values (*value*) are the concrete values the scenario uses.

## Examples

### checkouts of the repository shop

| checkout | folder | branch |
| --- | --- | --- |
| ++main clone++ | *C:\dev\shop* | main |
| ++checkout-flow's worktree++ | *C:\dev\shop-checkout-flow* | checkout-flow |

## Story: Push Work

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Push Work | Observed: the chat bar's ⤴ calls `repo.push_work` (`Repo.push_work`): the checkout commits its work on its branch and pushes the branch; nothing is merged. Commit Work is folded in (the person, 2026-12-10, "commit also pushes: use push instead") |
| `space/repo/repo.py` `WorkingTree.commit`, `Publishing.push_commit` | a commit needs a message (*CommitMessageRequiredError*) and a change (*NothingToCommitError*); a merge in progress commits everything, concluding the merge |
| `space/guidance_panel/.context/guidance-panel-model.md`, RepoView | the panel draws Push as a small form taking a message (`pushCommit`, calling `Repo.push_commit`), and shows the commit or the failure it answers |
| The person, 2026-12-10 | "a toggle for committing: manually (click the button), every turn, on acceptance, on session close"; manually until the Person changes it, as today |
| `space/repo/session_to_main_spec.py` | Observed: a worktree part way through merging main is pushed with the merge concluded |

#### Scenario: Push the session's changes with a message

*Given* the [session](../../../space/session/.context/session-model.md#session) checkout-flow works in ++checkout-flow's worktree++  
  *And* its [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds changes to *src/checkout/order.py* and *.context/story-map.md*, not committed  
*When* the **Person** pushes the session's work with the message *Place order refuses an empty cart*  
*Then* the branch checkout-flow has a new [commit](../../../space/repo/.context/repo-model.md#commit) with the message *Place order refuses an empty cart*, holding *order.py* and *story-map.md*  
  *And* origin's checkout-flow holds that commit  
  *And* the guidance panel shows that commit  
  *And* the working tree holds nothing uncommitted

#### Scenario: Refuse a push with no message

*Given* checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed  
*When* the **Person** pushes the session's work with an empty message  
*Then* the guidance panel shows the failure *commit message is required*  
  *But* no commit is made or pushed, and *order.py* stays uncommitted

#### Scenario: Refuse a push with nothing changed

*Given* checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds no change  
*When* the **Person** pushes the session's work with the message *Place order refuses an empty cart*  
*Then* the guidance panel shows the failure *nothing to commit in C:\dev\shop-checkout-flow: its working tree has no changes*  
  *But* the branch checkout-flow stays on the commit it had

#### Scenario: Push a worktree part way through merging main

*Given* a merge of main into the branch checkout-flow stopped on a conflict in *a.py*, which the Person has since resolved  
*When* the **Person** pushes the session's work with the message *Merge main into checkout-flow*  
*Then* the new [commit](../../../space/repo/.context/repo-model.md#commit) on checkout-flow concludes the merge, with main as its second parent  
  *And* origin's checkout-flow holds the merge

#### Scenario Outline: Push the session's work when the Person chose

Intended: today work is pushed only when the Person presses Push.

*Given* checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed  
  *And* the guidance panel's push choice is {choice}  
*When* {moment}  
*Then* origin's checkout-flow holds a [commit](../../../space/repo/.context/repo-model.md#commit) with *order.py*

##### Examples

| choice | moment |
| --- | --- |
| manually, the default | the **Person** pushes the session's work with the message *Place order refuses an empty cart* |
| every turn | lens-chat's turn on checkout-flow ends |
| on acceptance | the **Person** accepts the pass that changed *order.py* |
| on session close | the **Person** closes the session checkout-flow |

#### Scenario: Push nothing on its own while the push choice is manual

*Given* the guidance panel's push choice is manually  
  *And* checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed  
*When* lens-chat's turn on checkout-flow ends  
*Then* *order.py* stays uncommitted  
  *And* origin's checkout-flow stays on the commit it had

#### Scenario: Catch up with origin before pushing the session's work

*Given* origin's checkout-flow holds a [commit](../../../space/repo/.context/repo-model.md#commit) *Billing totals* that ++checkout-flow's worktree++ lacks  
  *And* checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed  
*When* the **Person** pushes the session's work with the message *Place order refuses an empty cart*  
*Then* the branch checkout-flow holds *Billing totals* and the new commit *Place order refuses an empty cart*  
  *And* origin's checkout-flow holds both

#### Scenario: Say why origin refused the push

*Given* origin refuses every push from ++checkout-flow's worktree++, saying *Permission to shop.git denied*  
  *And* checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed  
*When* the **Person** pushes the session's work with the message *Place order refuses an empty cart*  
*Then* the guidance panel shows the failure, with git's own words *Permission to shop.git denied*  
  *And* the branch checkout-flow keeps the new [commit](../../../space/repo/.context/repo-model.md#commit) *Place order refuses an empty cart*, so a later push sends it  
  *But* origin's checkout-flow stays on the commit it had

## Story: Push Session To Main

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Push Session To Main | Observed 2026-11-14: ⇪ asks *Push <session> and merge it to origin/main?*; yes calls `repo.push_to_main` for the folder the chat works in; on main it commits and pushes main; the version is not raised |
| `harness/chat-ui/pane/hooks/repo/repo-view.tsx` `PushDialogView`, `repo-client.ts` | the dialog's text, Cancel and Push & merge; a failure shows *The push to main failed* |
| `space/repo/repo.py` `Publishing.take_work_to_main`, `space/repo/origin.py` | commit on the branch, push it, merge into the default branch in the main clone, push that, and go back to the branch the clone had; the clone's own changes are kept first; a push origin refuses catches up and pushes again; a merge git refuses is undone (*MergeRefusedError*) |
| `space/repo/session_to_main_heavy_spec.py` | the work taken to main from a session's worktree, from the clone on the session's branch, and from main itself |

#### Scenario: Push the session's work and merge it to main

*Given* the [session](../../../space/session/.context/session-model.md#session) checkout-flow works in ++checkout-flow's worktree++, holding a change to *src/checkout/order.py* not committed  
  *And* the ++main clone++ is on main  
*When* the **Person** pushes checkout-flow to main from the guidance panel  
*Then* the guidance panel asks *Push checkout-flow and merge it to origin/main?*, saying *Commits the work, pushes its branch, merges it into the default branch and pushes that. The version is not raised; run /version first for a release.*  
*When* the **Person** confirms  
*Then* the branch checkout-flow holds the change to *order.py* in a new [commit](../../../space/repo/.context/repo-model.md#commit), pushed to origin  
  *And* main on origin holds the change  
  *And* the ++main clone++ is on main again, and ++checkout-flow's worktree++ on checkout-flow  
  *And* the version in *pyproject.toml* is not raised

#### Scenario: Cancel the push to main

*Given* the guidance panel asks *Push checkout-flow and merge it to origin/main?*  
*When* the **Person** cancels  
*Then* the question closes  
  *But* nothing is committed, pushed or merged

#### Scenario: Push main itself

*Given* the [session](../../../space/session/.context/session-model.md#session) main works in the ++main clone++, holding a change to *README.md* not committed  
*When* the **Person** pushes the session main to main from the guidance panel and confirms  
*Then* main on origin holds the change to *README.md*

#### Scenario: Merge into the default branch the repository names

*Given* origin's HEAD names master as the repository's ++default branch++  
  *And* checkout-flow holds a change to *src/checkout/order.py* not committed  
*When* the **Person** pushes checkout-flow to main from the guidance panel and confirms  
*Then* master on origin holds the change to *order.py*

#### Scenario: Keep the main clone's own changes beside the work

*Given* the ++main clone++ holds a change to *.sessions/checkout-flow/session.log* not committed  
*When* the **Person** pushes checkout-flow to main from the guidance panel and confirms  
*Then* main holds the change to *session.log* beside checkout-flow's work

#### Scenario: Catch up with origin when origin has commits the branch lacks

*Given* origin's checkout-flow holds a commit *Billing totals* that ++checkout-flow's worktree++ lacks  
*When* the **Person** pushes checkout-flow to main from the guidance panel and confirms  
*Then* the branch checkout-flow holds *Billing totals* and the session's work, pushed to origin  
  *And* main on origin holds both

#### Scenario: Refuse a branch that does not merge into main

*Given* checkout-flow and main both changed the same lines of *src/checkout/order.py*  
*When* the **Person** pushes checkout-flow to main from the guidance panel and confirms  
*Then* the guidance panel shows *The push to main failed*, with the reason *checkout-flow does not merge into main; the merge was undone and nothing changed. Merge main into checkout-flow where checkout-flow is checked out, settle what they disagree on there, and try again.* and git's own words  
  *But* main is not changed

#### Scenario: Say why origin refused the push to main

*Given* origin refuses every push from ++checkout-flow's worktree++, saying *Permission to shop.git denied*  
  *And* checkout-flow holds a change to *src/checkout/order.py* not committed  
*When* the **Person** pushes checkout-flow to main from the guidance panel and confirms  
*Then* the guidance panel shows *The push to main failed*, with git's own words *Permission to shop.git denied*  
  *But* main is not changed, in the ++main clone++ or on origin

## Story: Pull Latest

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Pull Latest | Requested 2026-11-10: a Pull button pulls the latest commits into the active session's checkout (`Repo.pull`) |
| `space/guidance_panel/.context/guidance-panel-model.md`, space/repo | *Repo* gains `pull`, which no tool offers today; RepoView shows the commit or the failure each button answers |
| `space/repo/origin.py` `Origin.catch_up`, `merge_copy`, *MergeRefusedError* | fetch origin and merge its copy of the branch in, nothing when the branch already holds every commit; a merge that conflicts is undone, never left half done |

Intended: `Repo.pull` is not built; these scenarios hold what Origin's catch-up does today, reached from the panel.

#### Scenario: Pull origin's commits into the session's checkout

*Given* the [session](../../../space/session/.context/session-model.md#session) checkout-flow works in ++checkout-flow's worktree++  
  *And* origin's checkout-flow holds a [commit](../../../space/repo/.context/repo-model.md#commit) *Billing totals* that the worktree lacks  
*When* the **Person** pulls the latest work from the guidance panel  
*Then* ++checkout-flow's worktree++ holds *Billing totals*  
  *And* the guidance panel shows the commit the branch is now on

#### Scenario: Pull when the branch already holds every commit of origin's

*Given* ++checkout-flow's worktree++ holds every commit of origin's checkout-flow  
*When* the **Person** pulls the latest work from the guidance panel  
*Then* the branch checkout-flow stays on the commit it had

#### Scenario: Undo a pull that does not merge

*Given* origin's checkout-flow and ++checkout-flow's worktree++ both changed the same lines of *src/checkout/order.py*  
*When* the **Person** pulls the latest work from the guidance panel  
*Then* the guidance panel shows the failure, naming origin/checkout-flow and checkout-flow, with git's own words  
  *But* ++checkout-flow's worktree++ is as it was, with no merge left half done

#### Scenario: Send a pull that would overwrite uncommitted work to the chat

*Given* ++checkout-flow's worktree++ holds a change to *src/checkout/order.py*, not committed  
  *And* origin's checkout-flow changed *src/checkout/order.py* too  
*When* the **Person** pulls the latest work from the guidance panel  
*Then* the guidance panel raises the error, with git's own words, for the chat to fix as any other error  
  *But* the uncommitted change to *order.py* is kept

#### Scenario: Say why a pull did not reach origin

*Given* origin cannot be reached from ++checkout-flow's worktree++  
*When* the **Person** pulls the latest work from the guidance panel  
*Then* the guidance panel shows the failure, with git's own words  
  *But* ++checkout-flow's worktree++ stays as it is
