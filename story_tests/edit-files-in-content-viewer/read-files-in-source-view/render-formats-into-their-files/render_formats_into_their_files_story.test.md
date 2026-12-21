---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Render Formats Into Their Files

#### Scenario: Answer a render that fails as a failure

*Given* the session ++fill-cart++ has its story map written in every chosen format
*And* `.context/story-map.md` was emptied and `.context/story-map.whiteboard` was deleted
*When* the Person aligns the session's formats
*Then* the alignment answers a failure of kind render_failed for `.context/story-map.whiteboard`, saying that `.context/story-map.md` is empty

#### Scenario: Render a chosen code format that has no file

Answered 2026-11-20, the person: "all renders should result in the final output -> file".

*Given* a session working on DDD alone has markdown and python chosen for its domain model
*And* `.context/domain-model.md` holds the bounded context Ordering with the aggregates Cart and Order, and no Python file is there
*When* the Person diagnoses the session's formats
*Then* the diagnosis reports the Python as a missing file, aligned from `.context/domain-model.md`
*When* the Person aligns the session's formats
*Then* the alignment saves `ordering/cart/cart.py` and `ordering/order/order.py`, each holding its aggregate's classes
*And* the diagnosis afterwards holds no Python gap

#### Scenario: Reshape a code file that already has code

Answered 2026-11-21, the person: "render should match files to the new shape, but existing code, comments, whatever exists only in one shape must be preserved".

*Given* a session whose class model holds the class Cart with the operation total, rendered to Python, and a person wrote total's body in `src/ordering/ordering.py`
*And* the operation check_out is added to Cart in `src/ordering/.context/ordering-model.md`
*When* the class model is rendered to Python again
*Then* `src/ordering/ordering.py` holds total with the body the person wrote
*And* it holds check_out, empty
*And* the render lists nothing to migrate

#### Scenario: Keep a member the model no longer holds, for migration

*Given* a session whose class Cart has total with a body in `src/ordering/ordering.py`
*And* total is renamed to subtotal in the class model
*When* the class model is rendered to Python again
*Then* `src/ordering/ordering.py` still holds total and its body, in the class Cart, under a line saying it is no longer in the model
*And* it holds subtotal, empty
*And* the render lists Cart.total to migrate, with Cart.subtotal as what may have replaced it

#### Scenario: Fail a render that would lose a line

*Given* a format that writes onto the existing text itself, and answers a text without a line the file holds
*When* the render is saved
*Then* the render fails, naming the line it would lose
*And* the file is left as it was
