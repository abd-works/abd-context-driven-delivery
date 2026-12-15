"""Specs for Strategy, BotSetup and Strategies: what a strategy's markdown file says, read from the file's text. What the
lead is told through the queue-planning tools is tested from its stories, in plan_queue_with_strategy_story.test.py."""
from pathlib import Path

from expects import be_empty, contain, equal, expect, raise_error, start_with
from mamba import before, context, description, it

from cdd_guidance.practices.kanban.examples.strategy_examples import WHOLE, WHOLE_FILE
from cdd_guidance.practices.kanban.strategy import Strategies, Strategy, StrategyNotKept, StrategyPartsMissing

with description("a Strategy"):
    with context("that has all its parts"):
        with before.all:
            self.strategy = Strategy(WHOLE_FILE, WHOLE)

        with it("should be named as its file"):
            expect(self.strategy.name).to(equal("tidy-up"))

        with it("should say when it fits"):
            expect(self.strategy.when_it_fits).to(equal("a module has grown untidy."))

        with it("should answer what it says under one heading, without the next heading's words"):
            expect(self.strategy.part("Cards")).to(equal("One card for each module."))

        with it("should name each strategy it changes to once, in order, and no other file it links"):
            expect(self.strategy.next_names).to(equal(["bug-fix", "new-user-story"]))

        with it("should say in brief when it fits, its increment, and who does each part of its work"):
            expect(self.strategy.brief).to(equal(
                "- tidy-up: a module has grown untidy.\n"
                "  - Increment: none. It delivers no story.\n"
                "  - One module: None. The lead tidies it\n"
                "  - Several modules: One bot for each module, three at a time"
            ))

    with context("whose file does not say when it fits"):
        with it("should be refused, naming that part"):
            expect(lambda: Strategy(WHOLE_FILE, WHOLE.replace("**When it fits:**", "Fits:"))).to(raise_error(StrategyPartsMissing, contain("When it fits")))

    with context("whose file does not say which increment it delivers"):
        with it("should be refused, naming that part"):
            expect(lambda: Strategy(WHOLE_FILE, WHOLE.replace("**Increment:**", "Slice:"))).to(raise_error(StrategyPartsMissing, contain("Increment")))

    with context("whose Rules heading has nothing under it"):
        with it("should be refused, naming that part"):
            emptied = WHOLE.replace("- Change no behaviour. See the [guide](../planning.md).\n", "")
            expect(lambda: Strategy(WHOLE_FILE, emptied)).to(raise_error(StrategyPartsMissing, contain("Rules")))

with description("the bots a strategy sets up"):
    with context("that differ from one part of the work to the next"):
        with it("should each say which part they do and who does it"):
            expect([str(setup) for setup in Strategy(WHOLE_FILE, WHOLE).bot_setups]).to(equal([
                "One module: None. The lead tidies it",
                "Several modules: One bot for each module, three at a time",
            ]))

    with context("that are the same for the whole of the work"):
        with it("should say only who does it"):
            [setup] = Strategies().load("new-user-story").bot_setups
            expect(str(setup)).to(start_with("None. The lead works the stories itself"))

with description("the Strategies CDD keeps"):
    with before.all:
        self.kept = Strategies()

    with it("should each have all their parts"):
        expect([strategy.name for strategy in self.kept.every()]).to(equal(self.kept.names))

    with it("should each change only to strategies CDD keeps"):
        expect([name for strategy in self.kept.every() for name in strategy.next_names if name not in self.kept.names]).to(be_empty)

    with it("should each name exactly who does each part, never up to a number or a choice"):
        who = [str(setup).split(": ", 1)[-1] for strategy in self.kept.every() for setup in strategy.bot_setups]
        vague = [bots for bots in who if "up to" in bots or " or " in bots]
        expect(vague).to(be_empty)

    with it("should refuse a name that is a path out of their folder"):
        expect(lambda: self.kept.load("../planning")).to(raise_error(StrategyNotKept))

    with it("should be none in a folder that holds none"):
        expect(Strategies(Path("no-such-folder")).names).to(be_empty)
