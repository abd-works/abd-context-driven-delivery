"""A full UX map for the format round-trip specs, and an outline that compares two maps field by field."""

from __future__ import annotations

from typing import Any

from cdd_guidance.practices.stories.model.story_tree import KEY_SEPARATOR
from harness.annotations.name import Name

from cdd_guidance.practices.ux.model.nodes import (
    ContentType,
    Control,
    Interaction,
    NavComponent,
    Region,
    Screen,
    StoryDemoControl,
    Transition,
)
from cdd_guidance.practices.ux.model.ux_map import UxMap


# The story the Catalog shows, its scenario and its step, each a markdown link to its path, as every format writes a
# link to a story.
BROWSE_PATH = "place-new-order/browse-product-catalog"
BROWSE_STORY = f"[Browse Product Catalog](#{BROWSE_PATH})"
BROWSE_SCENARIO = f"[Browse Product Catalog › Products are listed](#{BROWSE_PATH}/products-are-listed)"
BROWSE_STEP = f"[Browse Product Catalog › Products are listed › the Customer opens the catalog](#{BROWSE_PATH}/products-are-listed/step-1)"
# The When→Then pair the Catalog screen carries out itself, set off by no control of it, and where it keeps the screen.
BROWSE_PAIR = {
    "when": BROWSE_STEP,
    "thens": [f"[Browse Product Catalog › Products are listed › the products are listed](#{BROWSE_PATH}/products-are-listed/step-4)"],
}
BROWSE_STATE = {"page": "catalog"}
# The When→Then pair each item of the Products list sets off.
SELECT_PRODUCT_PAIR = {
    "when": f"[Browse Product Catalog › Products are listed › the Customer selects a Product](#{BROWSE_PATH}/products-are-listed/step-5)",
    "thens": [f"[Browse Product Catalog › Products are listed › the Product is chosen](#{BROWSE_PATH}/products-are-listed/step-6)"],
}
# The When→Then pair the Browse control's interaction carries out: the When that opens the cart, and the Then that answers
# it with the And under it.
OPEN_CART_PAIR = {
    "when": f"[Browse Product Catalog › Products are listed › the Customer opens the cart](#{BROWSE_PATH}/products-are-listed/step-2)",
    "thens": [f"[Browse Product Catalog › Products are listed › the cart is shown](#{BROWSE_PATH}/products-are-listed/step-3)",
              f"[Browse Product Catalog › Products are listed › its total is shown](#{BROWSE_PATH}/products-are-listed/step-3/step-1)"],
}


def path_of(epics: str, key: str) -> str:
    """The path of the story or scenario of key, ``Story`` or ``Story › Scenario``, under the epics at path epics in a
    spec's story map: each part of key's kebab name under epics."""
    return "/".join([epics, *(Name(part).kebab for part in key.split(KEY_SEPARATOR))])


def linked(epics: str, key: str, place: int = 0) -> str:
    """The link a format writes to the story, scenario or step of key, ``Story``, ``Story › Scenario`` or
    ``Story › Scenario › Step``, under the epics at path epics in a spec's story map: a markdown link to its path, each
    part of key's kebab name under epics, a step's being its scenario's and its place there, ``…/step-2``."""
    named = KEY_SEPARATOR.join(key.split(KEY_SEPARATOR)[:2]) if place else key
    return f"[{key}](#{path_of(epics, named)}{f'/step-{place}' if place else ''})"


def made(node_type: type, name: str, sequential_order: int, graph: Any = None, **fields: Any) -> Any:
    """A UX node of node_type called name at sequential_order, on graph, with each of fields set on it as a format
    sets them once the node is made."""
    node = node_type(name, sequential_order, graph)
    for field, value in fields.items():
        setattr(node, field, value)
    return node


class OrderingMap:
    """Catalog and Cart screens, a Cart tab that shares the Cart chrome, and every kind of link between them."""

    def build(self, ux_map: UxMap) -> UxMap:
        ux_map.name = "ordering"
        ux_map.scope = "Place New Order"
        ux_map.story_references = ["stories/place_order.js"]
        ux_map.object_references = ["domain/order.js"]
        ux_map.context.notes = ["Keep chrome shared across tabs --> always"]
        ux_map.context.invariants = ["Tab states are separate screens"]
        catalog, cart, saved = self._screens(ux_map)
        catalog.append_region(self._catalog_region(cart))
        ux_map.transitions.append(made(Transition, "opens cart", 0, from_screen=catalog, to_screen=cart, trigger="opens cart", nav_type="action"))
        content_type = made(ContentType, "Product", 0, hierarchy="Catalog > Product")
        content_type.key_actions = ["add to cart"]
        ux_map.content_types.append(content_type)
        nav = made(NavComponent, "Top nav", 0, ux_type="top nav")
        nav.destinations = [catalog, cart]
        ux_map.nav_components.append(nav)
        return ux_map

    def _screens(self, ux_map: UxMap) -> tuple[Screen, Screen, Screen]:
        catalog = made(Screen, "Catalog", 0, slug="catalog", layout="stack", description="Browse products")
        catalog.show_story(BROWSE_STORY)
        catalog.show_scenario(BROWSE_SCENARIO)
        catalog.append_interaction(made(Interaction, "open catalog", 0, trigger="opens", effect="lists the products",
                                        step_pair=BROWSE_PAIR, state=BROWSE_STATE))
        catalog.attach_domain_term("Product")
        catalog.domain_concepts = ["Catalog"]
        catalog.image = "screens/catalog.png"
        catalog.prototype = "screens/catalog.dc.html"
        cart = made(Screen, "Cart", 1, slug="cart", layout="sidebar")
        saved = made(Screen, "Cart - Saved", 2, chrome_of=cart)
        saved.inactive_tabs = ["Current"]
        for screen in (catalog, cart, saved):
            ux_map.append_screen(screen)
        return catalog, cart, saved

    def _catalog_region(self, cart: Screen) -> Region:
        region = made(Region, "product list", 0, area="body")
        browse = made(Control, "Browse", 0, control_type="button", label="Browse <all>", bound_field="")
        browse.states = ["primary"]
        browse.append_interaction(made(Interaction, "open cart", 0, trigger="click", effect="shows the cart", destination=cart,
                                       step_pair=OPEN_CART_PAIR))
        region.append_control(browse)
        products = made(StoryDemoControl, "Products", 1, control_type="bound-list", label="Products", bound_field="catalog.products", set_input="product", item_value="name", item_label="{name}")
        products.append_interaction(made(Interaction, "select product", 0, trigger=Interaction.EACH_ITEM, effect="chooses it",
                                         step_pair=SELECT_PRODUCT_PAIR))
        region.append_control(products)
        return region


def outline(ux_map: UxMap) -> dict[str, Any]:
    """Every field of the map and its nodes, with each link to a screen written as that screen's name."""
    return {
        "name": ux_map.name,
        "scope": ux_map.scope,
        "story_references": ux_map.story_references.as_list(),
        "object_references": ux_map.object_references.as_list(),
        "notes": list(ux_map.context.notes),
        "invariants": list(ux_map.context.invariants),
        "screens": [_screen_outline(screen) for screen in ux_map.screens],
        "transitions": [
            (t.name, _name(t.from_screen), _name(t.to_screen), t.trigger, t.nav_type) for t in ux_map.transitions
        ],
        "content_types": [(c.name, c.hierarchy, list(c.key_actions)) for c in ux_map.content_types],
        "nav_components": [(n.name, n.ux_type, [s.name for s in n.destinations]) for n in ux_map.nav_components],
    }


def _screen_outline(screen: Screen) -> dict[str, Any]:
    return {
        "fields": (screen.name, screen.slug, screen.layout, screen.description, _name(screen.chrome_of),
                   screen.image, screen.prototype),
        "lists": (screen.inactive_tabs, screen.story_keys, screen.scenario_keys,
                  screen.domain_terms, screen.domain_concepts),
        "interactions": [_interaction_outline(i) for i in screen.interactions],
        "regions": [
            (region.name, region.area, [_control_outline(control) for control in region.controls])
            for region in screen.regions
        ],
    }


def _control_outline(control: Control) -> tuple:
    interactions = [_interaction_outline(i) for i in control.interactions]
    fields = (control.semantic_type(), control.name, control.control_type, control.label, control.bound_field,
              list(control.states), interactions)
    if not isinstance(control, StoryDemoControl):
        return fields
    return fields + (control.set_input, control.item_value, control.item_label)


def _interaction_outline(interaction: Interaction) -> tuple:
    return (interaction.name, interaction.trigger, interaction.effect, _name(interaction.destination),
            interaction.step_pair, interaction.state, interaction.example_states)


def _name(screen: Screen | None) -> str:
    return screen.name if screen is not None else ""
