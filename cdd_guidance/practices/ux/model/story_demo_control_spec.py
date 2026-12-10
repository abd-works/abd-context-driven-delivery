"""StoryDemoControl extends Control - JSON, and the HTML its page control writes."""

import sys
from pathlib import Path

from expects import be_a, contain, equal, expect
from mamba import description, it

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Control, Interaction, Region, Screen, StoryDemoControl
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.model.html.nodes import HtmlControl, HtmlStoryDemoControl
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import made

_CREATE = "[Create Character › Create a Character › the Player creates a Character](#play/create-character/create-a-character/step-1)"
_CREATED = "[Create Character › Create a Character › the Character is on the sheet](#play/create-character/create-a-character/step-2)"
_PAYS = "[Pay › Pay by card › the Customer pays](#check-out/pay/pay-by-card/step-2)"
_PAID = "[Pay › Pay by card › the order is paid](#check-out/pay/pay-by-card/step-3)"
_SELECTS = "[Browse › Pick › the Customer selects a Product from the Product Catalog](#shop/browse/pick/step-2)"
_CHOSEN = "[Browse › Pick › the Product is chosen](#shop/browse/pick/step-3)"


def demo(kind, name, when, then, trigger="", **fields):
    """A Story Demo control of kind that carries out the pair of when and then, set off by trigger."""
    control = made(kind, name, 0, **fields)
    interaction = made(Interaction, name, 0, trigger=trigger)
    interaction.pair_with(when, [then])
    control.append_interaction(interaction)
    return control


with description("StoryDemoControl"):
    with it("should extend Control with the steps of the pair its interaction carries out"):
        control = demo(StoryDemoControl, "Create Character", _CREATE, _CREATED, control_type="button", label="Create Character", bound_field="character")
        expect(control).to(be_a(Control))
        expect(control.bound_field).to(equal("character"))
        expect([(step.kind, step.label) for step in control.story_steps]).to(
            equal([("when", "the Player creates a Character"), ("then", "the Character is on the sheet")]))

    with it("should round-trip its pair through JSON"):
        ux_map = UxMap.create()
        ux_map.name = "demo"
        screen = made(Screen, "character sheet", 0, slug="character-sheet")
        region = made(Region, "verbs", 0, area="body")
        region.append_control(
            demo(StoryDemoControl, "Create Character", _CREATE, _CREATED, control_type="button", label="Create Character", bound_field="character")
        )
        screen.append_region(region)
        ux_map.append_screen(screen)

        parsed = JsonUxMap.create().parse(JsonUxMap.create().render(ux_map))
        control = parsed.screens[0].regions[0].controls[0]
        expect(control).to(be_a(StoryDemoControl))
        expect(control.story_steps[0].label).to(equal("the Player creates a Character"))
        expect(control.bound_field).to(equal("character"))

    with it("should emit data-bound-field and data-story-steps in HTML"):
        control = demo(HtmlStoryDemoControl, "Create Character", _CREATE, _CREATED, control_type="button", label="Create Character", bound_field="character")
        html = control.html()
        expect('data-bound-field="character"' in html).to(equal(True))
        expect("data-story-steps=" in html).to(equal(True))
        expect("the Player creates a Character" in html).to(equal(True))

    with it("should write in data-story-steps a step its link names by its scenario's path and its place there"):
        control = demo(HtmlStoryDemoControl, "Pay", _PAYS, _PAID, control_type="button", label="Pay", bound_field="")
        expect(control.html()).to(contain('&quot;step&quot;:&quot;check-out/pay/pay-by-card/step-2&quot;'))

    with it("should omit data-story-steps for vanilla Control"):
        control = made(HtmlControl, "Done", 0, control_type="button", label="Done", bound_field="")
        html = control.html()
        expect("data-story-steps" in html).to(equal(False))

    with it("should emit generic bound-list Interactive attrs"):
        control = demo(HtmlStoryDemoControl, "Products", _SELECTS, _CHOSEN, trigger=Interaction.EACH_ITEM, control_type="bound-list", label="Products", bound_field="catalog.products", set_input="product", item_value="name", item_label="{name} . {unitPrice}")
        html = control.html()
        expect("data-bound-list" in html).to(equal(True))
        expect('data-bound-field="catalog.products"' in html).to(equal(True))
        expect('data-set-input="product"' in html).to(equal(True))
        expect("data-item-story-steps=" in html).to(equal(True))
        expect('data-item-value="name"' in html).to(equal(True))

    with it("should emit data-input-field for number controls"):
        control = made(HtmlStoryDemoControl, "Quantity", 0, control_type="number", label="quantity", bound_field="", set_input="quantity")
        html = control.html()
        expect('data-input-field="quantity"' in html).to(equal(True))
        expect('type="number"' in html).to(equal(True))

    with it("should round-trip set_input and the pair each item runs through JSON"):
        ux_map = UxMap.create()
        ux_map.name = "demo"
        screen = made(Screen, "catalog", 0, slug="catalog")
        region = made(Region, "list", 0, area="body")
        region.append_control(
            demo(StoryDemoControl, "Products", _SELECTS, _CHOSEN, trigger=Interaction.EACH_ITEM, control_type="bound-list", label="Products", bound_field="items", set_input="product", item_value="name", item_label="{name}")
        )
        screen.append_region(region)
        ux_map.append_screen(screen)
        parsed = JsonUxMap.create().parse(JsonUxMap.create().render(ux_map))
        control = parsed.screens[0].regions[0].controls[0]
        expect(control).to(be_a(StoryDemoControl))
        expect(control.set_input).to(equal("product"))
        expect((control.item_story_steps[0].label, control.story_steps)).to(equal(("the Customer selects a Product from the Product Catalog", [])))
        expect(control.item_value).to(equal("name"))
        expect(control.item_label).to(equal("{name}"))
