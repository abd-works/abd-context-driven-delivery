"""What a page asks before it removes a node of the story map: its kind, its name and what goes with it, said by the
node itself, so the Story UI and the Knowledge Graph ask alike and neither counts for itself (card 5257b958bc64, B9)."""

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap
from cdd_guidance.practices.stories.model.story_map import Increment, Step, StepType

# Seed: Sell Books holds Fill Cart (two stories) and Check Out (one story).
MAP = """# Story Map

# (E) Sell Books

## (E) Fill Cart

### (S) Customer --> Add Book To Cart
### (S) Customer --> Empty Cart

## (E) Check Out

### (S) Customer --> Pay For Cart
"""

# Seed: Add Book To Cart's one scenario, with three steps, one with a step chained onto it.
SCENARIOS = """## Story: Add Book To Cart

### Behaviors

#### Scenario: One book

*Given* the cart is empty
*When* the Customer adds Tiny Tales
*And* the Customer adds it again
*Then* the cart holds Tiny Tales
"""

# Seed: a step whose words link a class, its link's target long enough to run past the length a step's name is cut to.
LINKED = """## Story: Add Book To Cart

### Behaviors

#### Scenario: One book

*Then* the [cart view](../../../panel/apps/shop/shared/cart/the-cart-view-of-the-shop/CartView.tsx) shows Tiny Tales
"""


with description("a node of the story map about to be removed"):
    with context("that is an epic"):
        with before.all:
            self.sell_books = MarkdownStoryMap().parse(MAP).epics[0]

        with it("should ask with its sub-epics and stories at any depth counted"):
            expect(self.sell_books.removal_question).to(equal('Delete the epic "Sell Books", with 2 sub-epics and 3 stories? Are you sure?'))

        with context("nested under another epic"):
            with it("should call itself a sub-epic"):
                expect(self.sell_books.epics[0].removal_question).to(equal('Delete the sub-epic "Fill Cart", with 0 sub-epics and 2 stories? Are you sure?'))

    with context("that is a story with its scenarios read"):
        with before.all:
            self.story = MarkdownStoryMap().parse(SCENARIOS).descendants.stories()[0]

        with it("should ask with its scenarios counted"):
            expect(self.story.removal_question).to(equal('Delete the story "Add Book To Cart", with 1 scenario? Are you sure?'))

        with context("and one of its scenarios"):
            with it("should ask with its steps and examples counted"):
                expect(self.story.scenarios[0].removal_question).to(equal('Delete the scenario "One book", with 3 steps and 0 examples? Are you sure?'))

        with context("and a step with a step chained onto it"):
            with it("should ask with the chained steps counted"):
                expect(self.story.scenarios[0].steps[1].removal_question).to(equal('Delete the step "the Customer adds Tiny Tales", with 1 step chained onto it? Are you sure?'))

        with context("and a step with none chained onto it"):
            with it("should ask with nothing said to go with it"):
                expect(self.story.scenarios[0].steps[0].removal_question).to(equal('Delete the step "the cart is empty"? Are you sure?'))

    # 2026-12-18, live: a Then step linking the source view asked 'Delete the step "the [source view](../../../panel/apps
    # /guidance_panel/shared/source/SourceView.ts"?', its name cut inside the link; 500 of the 700 steps of this
    # repository's scenario files that hold a link were named that way.
    with context("that is a step whose words link a class"):
        with it("should ask by its words, each link read as the words it gives"):
            step = MarkdownStoryMap().parse(LINKED).descendants.stories()[0].scenarios[0].steps[0]
            expect(step.removal_question).to(equal('Delete the step "the cart view shows Tiny Tales"? Are you sure?'))

        with it("should ask by its words when it is made saying its link, as a rename gives it"):
            step = Step("the [cart view](../../../panel/apps/shop/shared/cart/the-cart-view-of-the-shop/CartView.tsx) shows Tiny Tales", StepType.THEN, 1)
            expect(step.removal_question).to(equal('Delete the step "the cart view shows Tiny Tales"? Are you sure?'))

    with context("that is an increment"):
        with it("should say its stories stay on the map"):
            expect(Increment("Slice 1").removal_question).to(equal('Delete the increment "Slice 1"? Its stories stay on the map. Are you sure?'))
