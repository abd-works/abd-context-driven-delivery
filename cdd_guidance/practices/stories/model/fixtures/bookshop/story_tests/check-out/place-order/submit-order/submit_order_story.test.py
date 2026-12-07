from __future__ import annotations

from story_test import and_, but_, given, scenario, story, then, when

# Epic: Check Out <!-- id:ep-3khsch -->
# Sub-epic: Place Order <!-- id:ep-8tdrkl -->
# Map: ../../../../.context/story-map.md#s-customer----submit-order
# Model: ../../../../.context/domain-model.md

# Story: Submit Order <!-- id:st-he5vcx -->
# Actor: Customer
with story("Submit Order"):  # id:st-he5vcx
    with scenario("Submit a cart with one book"):  # id:sc-c84juu
        with given("the Customer has [Cart](../../../../.context/domain-model.md#cart-aggregate-root-entity) cart with Tiny Tales"):
            pass
        with when("the Customer submits the [Order](../../../../.context/domain-model.md#order-aggregate-root-entity)"):
            # Order.submit(cart)
            #   -> Cart.total
            #   <- Order
            pass
        with then("the Bookshop keeps [Order](../../../../.context/domain-model.md#order-aggregate-root-entity) order 1001 with status submitted"):
            pass
        with and_("the Order total is 5"):
            pass
    with scenario("Refuse an empty cart"):  # id:sc-84db85
        with given("the Customer has [Cart](../../../../.context/domain-model.md#cart-aggregate-root-entity) empty cart"):
            pass
        with when("the Customer submits the [Order](../../../../.context/domain-model.md#order-aggregate-root-entity)"):
            pass
        with then("the Bookshop refuses with \"the cart is empty\""):
            pass
        with but_("no [Order](../../../../.context/domain-model.md#order-aggregate-root-entity) is kept"):
            pass
