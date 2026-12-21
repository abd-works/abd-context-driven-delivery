from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from expects import contain, equal, expect

from harness.git.git import RepoConnectError
from shop_checkouts import ORDER, SESSION_BRANCH, STORY_MAP, ShopCheckouts
from space.repo.repo import CommitMessageRequiredError, NothingToCommitError
from story_test import and_, but_, given, pending, scenario, story, then, when

# The Person pushes through the guidance panel's Push, which takes a message and calls Repo.push_commit for the folder the
# chat works in (guidance-panel-model.md, RepoView); the steps here make that call and read what it answers, the commit
# or the failure the panel draws. How the panel draws them is the page-tier story test beside this file.
MESSAGE = "Place order refuses an empty cart"
DENIED = "remote: Permission to shop.git denied to lens-chat."
MERGE_IN_PROGRESS = (
    "MockGit keeps no merge in progress and no second parent: a worktree stopped part way through merging main is pushed "
    "with the merge concluded against real git in space/repo/repo_heavy_spec.py ('stopped part way through merging main')."
)
NO_PUSH_CHOICE = (
    "Intended: the push choice is not built; no Repo or GuidancePanel operation keeps when work is pushed, so today work "
    "is pushed only when the Person presses Push."
)

# Epic: Track And Sync Changes In Git
# Orders: 0.9.1.1

# Story: Push Work
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/story-map.md`, Push Work | Observed: the chat bar's ⤴ calls `repo.push_work` (`Repo.push_work`): the checkout commits its work on its branch and pushes the branch; nothing is merged. Commit Work is folded in (the person, 2026-12-10, "commit also pushes: use push instead") |
# | | `space/repo/repo.py` `WorkingTree.commit`, `Publishing.push_commit` | a commit needs a message (*CommitMessageRequiredError*) and a change (*NothingToCommitError*); a merge in progress commits everything, concluding the merge |
# | | `space/guidance_panel/.context/guidance-panel-model.md`, RepoView | the panel draws Push as a small form taking a message (`pushCommit`, calling `Repo.push_commit`), and shows the commit or the failure it answers |
# | | The person, 2026-12-10 | "a toggle for committing: manually (click the button), every turn, on acceptance, on session close"; manually until the Person changes it, as today |
# | | `space/repo/session_to_main_spec.py` | Observed: a worktree part way through merging main is pushed with the merge concluded |

with story("Push Work"):
    with scenario("Push the session's changes with a message"):
        with given("the [session](../../../space/session/.context/session-model.md#session) checkout-flow works in ++checkout-flow's worktree++"):
            self.shop = ShopCheckouts()
        with and_("its [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds changes to *src/checkout/order.py* and *.context/story-map.md*, not committed"):
            self.shop.change(ORDER)
            self.shop.change(STORY_MAP)
        with when("the **Person** pushes the session's work with the message *Place order refuses an empty cart*"):
            self.pushed = self.shop.session_checkout().push_commit(MESSAGE)
        with then("the branch checkout-flow has a new [commit](../../../space/repo/.context/repo-model.md#commit) with the message *Place order refuses an empty cart*, holding *order.py* and *story-map.md*"):
            expect((self.shop.log(SESSION_BRANCH)[-1], self.shop.holds(SESSION_BRANCH, ORDER), self.shop.holds(SESSION_BRANCH, STORY_MAP))).to(equal((MESSAGE, True, True)))
        with and_("origin's checkout-flow holds that commit"):
            expect(self.shop.origin_log(SESSION_BRANCH)[-1]).to(equal(MESSAGE))
        with and_("the guidance panel shows that commit"):
            expect(self.pushed.subject).to(equal(MESSAGE))
        with and_("the working tree holds nothing uncommitted"):
            expect(self.shop.uncommitted()).to(equal([]))
    with scenario("Refuse a push with no message"):
        with given("checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed"):
            self.shop = ShopCheckouts()
            self.shop.change(ORDER)
            self.log_before = self.shop.log(SESSION_BRANCH)
        with when("the **Person** pushes the session's work with an empty message"):
            try:
                self.shop.session_checkout().push_commit("   ")
            except CommitMessageRequiredError as refused:
                self.failure = refused
        with then("the guidance panel shows the failure *commit message is required*"):
            expect(str(self.failure)).to(equal("commit message is required"))
        with but_("no commit is made or pushed, and *order.py* stays uncommitted"):
            expect((self.shop.log(SESSION_BRANCH), self.shop.origin_log(SESSION_BRANCH), self.shop.uncommitted())).to(equal((self.log_before, self.log_before, [ORDER])))
    with scenario("Refuse a push with nothing changed"):
        with given("checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds no change"):
            self.shop = ShopCheckouts()
            self.log_before = self.shop.log(SESSION_BRANCH)
        with when("the **Person** pushes the session's work with the message *Place order refuses an empty cart*"):
            try:
                self.shop.session_checkout().push_commit(MESSAGE)
            except NothingToCommitError as refused:
                self.failure = refused
        with then("the guidance panel shows the failure *nothing to commit in C:\\dev\\shop-checkout-flow: its working tree has no changes*"):
            expect(str(self.failure)).to(equal(f"nothing to commit in {self.shop.worktree.resolve()}: its working tree has no changes"))
        with but_("the branch checkout-flow stays on the commit it had"):
            expect(self.shop.log(SESSION_BRANCH)).to(equal(self.log_before))
    with scenario("Push a worktree part way through merging main"):
        pending(MERGE_IN_PROGRESS)
        with given("a merge of main into the branch checkout-flow stopped on a conflict in *a.py*, which the Person has since resolved"):
            pending(MERGE_IN_PROGRESS)
        with when("the **Person** pushes the session's work with the message *Merge main into checkout-flow*"):
            pending(MERGE_IN_PROGRESS)
        with then("the new [commit](../../../space/repo/.context/repo-model.md#commit) on checkout-flow concludes the merge, with main as its second parent"):
            pending(MERGE_IN_PROGRESS)
        with and_("origin's checkout-flow holds the merge"):
            pending(MERGE_IN_PROGRESS)
    with scenario("Push the session's work when the Person chose"):
        # examples: example-1, example-2, example-3, example-4
        # outline-examples: {"example-1": {"choice": "manually, the default", "moment": "the **Person** pushes the session's work with the message *Place order refuses an empty cart*"}, "example-2": {"choice": "every turn", "moment": "lens-chat's turn on checkout-flow ends"}, "example-3": {"choice": "on acceptance", "moment": "the **Person** accepts the pass that changed *order.py*"}, "example-4": {"choice": "on session close", "moment": "the **Person** closes the session checkout-flow"}}
        pending(NO_PUSH_CHOICE)
        with given("checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed"):
            pending(NO_PUSH_CHOICE)
        with and_("the guidance panel's push choice is {choice}"):
            pending(NO_PUSH_CHOICE)
        with when("{moment}"):
            pending(NO_PUSH_CHOICE)
        with then("origin's checkout-flow holds a [commit](../../../space/repo/.context/repo-model.md#commit) with *order.py*"):
            pending(NO_PUSH_CHOICE)
    with scenario("Push nothing on its own while the push choice is manual"):
        pending(NO_PUSH_CHOICE)
        with given("the guidance panel's push choice is manually"):
            pending(NO_PUSH_CHOICE)
        with and_("checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed"):
            pending(NO_PUSH_CHOICE)
        with when("lens-chat's turn on checkout-flow ends"):
            pending(NO_PUSH_CHOICE)
        with then("*order.py* stays uncommitted"):
            pending(NO_PUSH_CHOICE)
        with and_("origin's checkout-flow stays on the commit it had"):
            pending(NO_PUSH_CHOICE)
    with scenario("Catch up with origin before pushing the session's work"):
        with given("origin's checkout-flow holds a [commit](../../../space/repo/.context/repo-model.md#commit) *Billing totals* that ++checkout-flow's worktree++ lacks"):
            self.shop = ShopCheckouts()
            self.shop.held.origin.commit(SESSION_BRANCH, {"src/billing/totals.py": "TOTAL = 0\n"}, "Billing totals")
        with and_("checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed"):
            self.shop.change(ORDER)
        with when("the **Person** pushes the session's work with the message *Place order refuses an empty cart*"):
            self.shop.session_checkout().push_commit(MESSAGE)
        with then("the branch checkout-flow holds *Billing totals* and the new commit *Place order refuses an empty cart*"):
            expect(self.shop.log(SESSION_BRANCH)).to(contain("Billing totals", MESSAGE))
        with and_("origin's checkout-flow holds both"):
            expect(self.shop.origin_log(SESSION_BRANCH)).to(contain("Billing totals", MESSAGE))
    with scenario("Say why origin refused the push"):
        with given("origin refuses every push from ++checkout-flow's worktree++, saying *Permission to shop.git denied*"):
            self.shop = ShopCheckouts()
            self.shop.refuse_every_push(DENIED)
            self.origin_before = self.shop.origin_log(SESSION_BRANCH)
        with and_("checkout-flow's [working tree](../../../space/repo/.context/repo-model.md#workingtree) holds a change to *src/checkout/order.py*, not committed"):
            self.shop.change(ORDER)
        with when("the **Person** pushes the session's work with the message *Place order refuses an empty cart*"):
            try:
                self.shop.session_checkout().push_commit(MESSAGE)
            except RepoConnectError as refused:
                self.failure = refused
        with then("the guidance panel shows the failure, with git's own words *Permission to shop.git denied*"):
            expect(str(self.failure)).to(contain(DENIED))
        with and_("the branch checkout-flow keeps the new [commit](../../../space/repo/.context/repo-model.md#commit) *Place order refuses an empty cart*, so a later push sends it"):
            expect(self.shop.log(SESSION_BRANCH)[-1]).to(equal(MESSAGE))
        with but_("origin's checkout-flow stays on the commit it had"):
            expect(self.shop.origin_log(SESSION_BRANCH)).to(equal(self.origin_before))
