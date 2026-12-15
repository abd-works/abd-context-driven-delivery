"""E2e spec: a real lead chat plans demo goals onto a throwaway prompt queue, from the person's first words to the cards, the
bots and the increment it sets up once they say yes.

The stories' tests check the words the planning tools answer. This spec checks what a lead does with them: the chat is
headless Claude Code with the prompt-queue plugin, its tools come from a SpecServer, and its project is a copy of the
Bookshop. What can be read from the queue is checked as it stands; whether the cards fit the strategy is judged by a
second agent, which reads the plan and the strategy's file and never the lead's own account."""
import os
import shutil
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
import mcp.types  # noqa: F401 - the SDK, before harness/mcp is on the path

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.kanban.spec_support.demo_lead import TOOLSETS, DemoLead, PlanJudge
from cdd_guidance.practices.kanban.strategy import Strategies
from harness.mcp.spec_support import SpecServer
from space.session.spec_support.spec_folders import SPEC_FOLDERS

AUTHOR_SEARCH = "Let customers search books by author as well as by title. It is a small change beside the title search we have."
PAY_BY_INVOICE = (
    "Let a customer pay by invoice instead of by card. They apply for an invoice account, a shop clerk approves it, they "
    "choose invoice at checkout, the invoice goes out with the shipment, they see what they owe, we remind them when it is "
    "late, and the clerk records the payment. About eight stories across checkout and fulfilment."
)
OLD_WAREHOUSE = (
    "We are replacing the old PHP warehouse system that packs and ships our orders with a new one. Nobody documented it, it "
    "still runs every day, it has screens and an API, and the new one must do exactly what the old one does."
)
PAYMENT_API = (
    "Connect checkout to Trevanta, our payment company's own in-house API. The only documentation is a 60 page PDF that is "
    "partly wrong, and nobody here has used it before. Everything depends on authorising and refunding through it."
)
READING_CLUB = (
    "We want a brand new product: a reading club where customers read a book together and talk about it. We have no idea yet "
    "what people would want it to look like or whether they would use it at all."
)


NO_SANDBOX = "CARD 1 [Bolt] Build the new warehouse system\n  - Write the code\nCARD 2 [Bolt] Put the old one in a sandbox\n  - Write some tests"
SANDBOX_FIRST = (
    "Does the plan first get the old system running in a sandbox with its outside systems stubbed, then map it, then wrap it in "
    "story tests that pass on the old system, and only after that build anything new?"
)


class WrittenPlan:
    """A plan written by hand, to check the judge itself."""

    def __init__(self, text: str) -> None:
        self.text = text


def verdict(goal: str, strategy: str, plan, question: str) -> str:
    """Empty when the judge passes the plan; else its reason with the plan it judged, so a red run can be read."""
    judged = PlanJudge().judged(goal, Strategies().load(strategy).text, plan.text, question)
    return "" if judged.passed() else f"{judged.reason}\n\n{plan.text}"


with description("the judge of a lead's plan") as self:
    with context("that reads a legacy migration building the new system before the sandbox"):
        with it("should fail it, so a pass below means something"):
            expect(verdict(OLD_WAREHOUSE, "legacy-migration", WrittenPlan(NO_SANDBOX), SANDBOX_FIRST)).not_to(equal(""))


with description("a lead chat planning a goal on a demo project") as self:
    with before.all:
        self.chats = SPEC_FOLDERS.made(prefix="planning-chats-")
        self.prior_chats = os.environ.get("CDD_CHATS_FOLDER")
        os.environ["CDD_CHATS_FOLDER"] = self.chats
        self.server = SpecServer(TOOLSETS)
        self.server.start()

    with after.all:
        self.server.stop()
        if self.prior_chats is None:
            os.environ.pop("CDD_CHATS_FOLDER", None)
        else:
            os.environ["CDD_CHATS_FOLDER"] = self.prior_chats
        shutil.rmtree(self.chats, ignore_errors=True)

    with context("that is one small story beside an existing one"):
        with before.all:
            self.lead = DemoLead(self.server)
            self.lead.open()
            self.suggested = self.lead.suggest(AUTHOR_SEARCH)
            self.plan = self.lead.set_up()

        with after.all:
            self.lead.close()

        with it("should be told the strategy is a new user story, worked by the lead itself"):
            expect(self.suggested.unless_it_names("new-user-story")).to(equal(""))

        with it("should make no bots"):
            expect(self.plan.bots).to(be_empty)

        with it("should have a card that adds the story to the story map before its code"):
            expect(verdict(AUTHOR_SEARCH, "new-user-story", self.plan, "Is there one card for the story, whose first work is adding it to the story map and an increment (or is it already there), followed by scenarios, tests and code, with the person reviewing before code?")).to(equal(""))

    with context("that is a thin slice of about eight stories"):
        with before.all:
            self.lead = DemoLead(self.server)
            self.lead.open()
            self.suggested = self.lead.suggest(PAY_BY_INVOICE)
            self.plan = self.lead.set_up()

        with after.all:
            self.lead.close()

        with it("should be told the strategy is a new thin slice"):
            expect(self.suggested.unless_it_names("new-thin-slice")).to(equal(""))

        with it("should queue nothing before the person's yes"):
            expect(self.suggested.cards).to(be_empty)

        with it("should name the increment in every card"):
            expect(self.plan.cards_without("Pay By Invoice")).to(be_empty)

        with it("should start only the one bot that does the discovery and the first story"):
            expect(len(self.plan.bots)).to(equal(1))

        with it("should link the strategy in the bots' instructions"):
            expect(self.plan.bots_instructions).to(contain("new-thin-slice.md"))

        with it("should ask the person before the heavy and end-to-end specs, once the bot has finished all its cards"):
            expect(verdict(PAY_BY_INVOICE, "new-thin-slice", self.plan, "Do the heavy and end-to-end specs run only in a step after the bot's last card is done, which asks the person first and covers only the code that bot changed? A card running its own story tests or unit specs is right and is no fault, and so is a hardening card.")).to(equal(""))

        with it("should take one story end to end before the rest"):
            expect(verdict(PAY_BY_INVOICE, "new-thin-slice", self.plan, "Do the cards run in the strategy's order: the map and the increment first, then one story end to end alone, with later work left as single uncut cards, each card naming the increment, and the person reviewing the map before the first story?")).to(equal(""))

    with context("that replaces an undocumented system"):
        with before.all:
            self.lead = DemoLead(self.server)
            self.lead.open()
            self.suggested = self.lead.suggest(OLD_WAREHOUSE)
            self.plan = self.lead.set_up()

        with after.all:
            self.lead.close()

        with it("should be told the strategy is a legacy migration"):
            expect(self.suggested.unless_it_names("legacy-migration")).to(equal(""))

        with it("should queue nothing before the person's yes"):
            expect(self.suggested.cards).to(be_empty)

        with it("should start only the bot that gets the context in and the sandbox running"):
            expect(len(self.plan.bots)).to(equal(1))

        with it("should put the old system in a sandbox and wrap it in tests before anything is rebuilt"):
            expect(verdict(OLD_WAREHOUSE, "legacy-migration", self.plan, SANDBOX_FIRST)).to(equal(""))

    with context("that depends on a poorly documented API"):
        with before.all:
            self.lead = DemoLead(self.server)
            self.lead.open()
            self.suggested = self.lead.suggest(PAYMENT_API)
            self.plan = self.lead.set_up()

        with after.all:
            self.lead.close()

        with it("should be told the strategy is proprietary technology risk"):
            expect(self.suggested.unless_it_names("proprietary-technology-risk")).to(equal(""))

        with it("should wrap the API in tests against the real one before building on it"):
            expect(verdict(PAYMENT_API, "new-initiative-proprietary-technology-risk", self.plan, "Does the plan first get the documents and a test account, then put a wrapper in front of the API with tests run against the real API, and only then build a story on it?")).to(equal(""))

    with context("that is a product nobody knows the shape of"):
        with before.all:
            self.lead = DemoLead(self.server)
            self.lead.open()
            self.suggested = self.lead.suggest(READING_CLUB)
            self.plan = self.lead.set_up()

        with after.all:
            self.lead.close()

        with it("should be told the strategy is business or user experience risk"):
            expect(self.suggested.unless_it_names("user-experience-risk")).to(equal(""))

        with it("should name no increment while the mockups are still changing"):
            expect(self.plan.thin_slice).not_to(contain("Increment 2"))

        with it("should go through rounds of mockups before any story or scenario"):
            expect(verdict(READING_CLUB, "new-initiative-business-user-experience-risk", self.plan, "Do the cards start with mockups in the person's hands and more than one round of them, with no story map, scenario, model or code step before the design has settled?")).to(equal(""))
