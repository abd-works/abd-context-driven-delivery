from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from expects import contain, equal, expect

from harness.git.git import RepoConnectError
from shop_checkouts import ORDER, PYPROJECT, SESSION_BRANCH, ShopCheckouts
from space.repo.origin import MergeRefusedError
from story_test import and_, but_, given, pending, scenario, story, then, when

# The Person confirms the guidance panel's Push to main, which calls Repo.push_to_main for the folder the chat works in
# (guidance-panel-model.md, RepoView; the chat bar's PushDialogView today); the steps here make that call and read what it
# answers. The question, its words and its Cancel are the page's alone, proven by the page-tier story test beside this file.
DENIED = "remote: Permission to shop.git denied to lens-chat."
CONFLICT = "CONFLICT (content): Merge conflict in src/checkout/order.py"
BILLING = "src/billing/totals.py"
SESSION_LOG = ".sessions/checkout-flow/session.log"
ASKING_IS_THE_PAGES = (
    "Asking and cancelling are the page's alone: no Python operation runs until the Person confirms, so the page-tier "
    "story test push-session-to-main.story.ui.test.tsx holds this scenario."
)

# Epic: Track And Sync Changes In Git
# Orders: 0.9.1.2

# Story: Push Session To Main
# Actor: Person
# | ### Evidence
# |
# | | Source | Note |
# | |--------|------|
# | | `.context/story-map.md`, Push Session To Main | Observed 2026-11-14: ⇪ asks *Push <session> and merge it to origin/main?*; yes calls `repo.push_to_main` for the folder the chat works in; on main it commits and pushes main; the version is not raised |
# | | `harness/chat-ui/pane/hooks/repo/repo-view.tsx` `PushDialogView`, `repo-client.ts` | the dialog's text, Cancel and Push & merge; a failure shows *The push to main failed* |
# | | `space/repo/repo.py` `Publishing.take_work_to_main`, `space/repo/origin.py` | commit on the branch, push it, merge into the default branch in the main clone, push that, and go back to the branch the clone had; the clone's own changes are kept first; a push origin refuses catches up and pushes again; a merge git refuses is undone (*MergeRefusedError*) |
# | | `space/repo/session_to_main_heavy_spec.py` | the work taken to main from a session's worktree, from the clone on the session's branch, and from main itself |

with story("Push Session To Main"):
    with scenario("Push the session's work and merge it to main"):
        with given("the [session](../../../space/session/.context/session-model.md#session) checkout-flow works in ++checkout-flow's worktree++, holding a change to *src/checkout/order.py* not committed"):
            self.shop = ShopCheckouts()
            self.shop.change(ORDER)
            self.pyproject = self.shop.origin_file("main", PYPROJECT)
        with and_("the ++main clone++ is on main"):
            expect(self.shop.main_checkout().current_branch.name).to(equal("main"))
        with when("the **Person** pushes checkout-flow to main from the guidance panel"):
            self.checkout = self.shop.session_checkout()
        with then("the guidance panel asks *Push checkout-flow and merge it to origin/main?*, saying *Commits the work, pushes its branch, merges it into the default branch and pushes that. The version is not raised; run /version first for a release.*"):
            # The question's words are the page's; it names the branch of the checkout the chat works in.
            expect(self.checkout.current_branch.name).to(equal(SESSION_BRANCH))
        with when("the **Person** confirms"):
            self.landed = self.checkout.push_to_main()
        with then("the branch checkout-flow holds the change to *order.py* in a new [commit](../../../space/repo/.context/repo-model.md#commit), pushed to origin"):
            expect((self.shop.holds(SESSION_BRANCH, ORDER), self.shop.origin_holds(SESSION_BRANCH, ORDER))).to(equal((True, True)))
        with and_("main on origin holds the change"):
            expect(self.shop.origin_holds("main", ORDER)).to(equal(True))
        with and_("the ++main clone++ is on main again, and ++checkout-flow's worktree++ on checkout-flow"):
            expect((self.shop.main_checkout().current_branch.name, self.shop.session_checkout().current_branch.name)).to(equal(("main", SESSION_BRANCH)))
        with and_("the version in *pyproject.toml* is not raised"):
            expect(self.shop.origin_file("main", PYPROJECT)).to(equal(self.pyproject))
    with scenario("Cancel the push to main"):
        pending(ASKING_IS_THE_PAGES)
        with given("the guidance panel asks *Push checkout-flow and merge it to origin/main?*"):
            pending(ASKING_IS_THE_PAGES)
        with when("the **Person** cancels"):
            pending(ASKING_IS_THE_PAGES)
        with then("the question closes"):
            pending(ASKING_IS_THE_PAGES)
        with but_("nothing is committed, pushed or merged"):
            pending(ASKING_IS_THE_PAGES)
    with scenario("Push main itself"):
        with given("the [session](../../../space/session/.context/session-model.md#session) main works in the ++main clone++, holding a change to *README.md* not committed"):
            self.shop = ShopCheckouts()
            self.shop.change("README.md", "# shop\n\nSells books.\n", folder=self.shop.main_clone)
        with when("the **Person** pushes the session main to main from the guidance panel and confirms"):
            self.shop.main_checkout().push_to_main()
        with then("main on origin holds the change to *README.md*"):
            expect(self.shop.origin_file("main", "README.md")).to(equal("# shop\n\nSells books.\n"))
    with scenario("Merge into the default branch the repository names"):
        with given("origin's HEAD names master as the repository's ++default branch++"):
            self.shop = ShopCheckouts(default_branch="master")
        with and_("checkout-flow holds a change to *src/checkout/order.py* not committed"):
            self.shop.change(ORDER)
        with when("the **Person** pushes checkout-flow to main from the guidance panel and confirms"):
            self.shop.session_checkout().push_to_main()
        with then("master on origin holds the change to *order.py*"):
            expect(self.shop.origin_holds("master", ORDER)).to(equal(True))
    with scenario("Keep the main clone's own changes beside the work"):
        with given("the ++main clone++ holds a change to *.sessions/checkout-flow/session.log* not committed"):
            self.shop = ShopCheckouts()
            self.shop.change(SESSION_LOG, "tool repo.push_to_main\n", folder=self.shop.main_clone)
            self.shop.change(ORDER)
        with when("the **Person** pushes checkout-flow to main from the guidance panel and confirms"):
            self.shop.session_checkout().push_to_main()
        with then("main holds the change to *session.log* beside checkout-flow's work"):
            expect((self.shop.holds("main", SESSION_LOG), self.shop.holds("main", ORDER))).to(equal((True, True)))
    with scenario("Catch up with origin when origin has commits the branch lacks"):
        with given("origin's checkout-flow holds a commit *Billing totals* that ++checkout-flow's worktree++ lacks"):
            self.shop = ShopCheckouts()
            self.shop.held.origin.commit(SESSION_BRANCH, {BILLING: "TOTAL = 0\n"}, "Billing totals")
            self.shop.change(ORDER)
        with when("the **Person** pushes checkout-flow to main from the guidance panel and confirms"):
            self.shop.session_checkout().push_to_main()
        with then("the branch checkout-flow holds *Billing totals* and the session's work, pushed to origin"):
            expect((self.shop.origin_holds(SESSION_BRANCH, BILLING), self.shop.origin_holds(SESSION_BRANCH, ORDER))).to(equal((True, True)))
        with and_("main on origin holds both"):
            expect((self.shop.origin_holds("main", BILLING), self.shop.origin_holds("main", ORDER))).to(equal((True, True)))
    with scenario("Refuse a branch that does not merge into main"):
        with given("checkout-flow and main both changed the same lines of *src/checkout/order.py*"):
            self.shop = ShopCheckouts()
            self.shop.change(ORDER)
            self.shop.conflict_on_merge(SESSION_BRANCH, "main", CONFLICT)
            self.main_before = (self.shop.log("main"), self.shop.origin_log("main"))
        with when("the **Person** pushes checkout-flow to main from the guidance panel and confirms"):
            try:
                self.shop.session_checkout().push_to_main()
            except MergeRefusedError as refused:
                self.failure = refused
        with then("the guidance panel shows *The push to main failed*, with the reason *checkout-flow does not merge into main; the merge was undone and nothing changed. Merge main into checkout-flow where checkout-flow is checked out, settle what they disagree on there, and try again.* and git's own words"):
            expect(str(self.failure)).to(equal(f"checkout-flow does not merge into main; the merge was undone and nothing changed. Merge main into checkout-flow where checkout-flow is checked out, settle what they disagree on there, and try again. git said: {CONFLICT}"))
        with but_("main is not changed"):
            expect((self.shop.log("main"), self.shop.origin_log("main"))).to(equal(self.main_before))
    with scenario("Say why origin refused the push to main"):
        with given("origin refuses every push from ++checkout-flow's worktree++, saying *Permission to shop.git denied*"):
            self.shop = ShopCheckouts()
            self.shop.refuse_every_push(DENIED)
            self.main_before = (self.shop.log("main"), self.shop.origin_log("main"))
        with and_("checkout-flow holds a change to *src/checkout/order.py* not committed"):
            self.shop.change(ORDER)
        with when("the **Person** pushes checkout-flow to main from the guidance panel and confirms"):
            try:
                self.shop.session_checkout().push_to_main()
            except RepoConnectError as refused:
                self.failure = refused
        with then("the guidance panel shows *The push to main failed*, with git's own words *Permission to shop.git denied*"):
            expect(str(self.failure)).to(contain(DENIED))
        with but_("main is not changed, in the ++main clone++ or on origin"):
            expect((self.shop.log("main"), self.shop.origin_log("main"))).to(equal(self.main_before))
