"""checkout-flow as the stories of Track Changes In Git find it in a real browser: the guidance page served for real on
checkout-flow's project (filter_page_browser.FilterPageStack), every file committed, then src/order.py lines 12 to 14 and
the story map's story Place Order changed on disk since that commit, as the scenarios' Background says. src/cart.py is
committed and unchanged until a scenario has the chat write it. The e2e specs of View Changes In Panel and View Changes In
Every UI open it."""

from __future__ import annotations

from filter_page_browser import STORY_MAP, STORY_MAP_TEXT, FilterPageStack

ORDER = "src/order.py"
CART = "src/cart.py"
ORDER_LINES = [
    "class Order:",
    "    def __init__(self) -> None:",
    "        self.lines: list[str] = []",
    "",
    "    def add(self, book: str) -> None:",
    "        self.lines.append(book)",
    "",
    "    def count(self) -> int:",
    "        return len(self.lines)",
    "",
    "    def total(self) -> int:",
    "        price = 10",
    "        books = self.count()",
    "        return price * books",
    "",
    "    def is_empty(self) -> bool:",
    "        return not self.lines",
]
# Interaction: the lines 12 to 14 of src/order.py as the change writes them, the lines before it replaced.
CHANGED_LINES = ["        price = 12", "        books = len(self.lines)", "        return price * books + 1"]
REPLACED_LINE = "price = 10"
CART_TEXT = "class Cart:\n    def add(self, book: str) -> str:\n        return book\n"
# The story the change adds to the story map's sub-epic Fill Cart.
PLACE_ORDER = "Place Order"
STAGES = ("Discovery", "Specification", "Implementation")


def _text(lines: list[str]) -> str:
    return "\n".join(lines) + "\n"


class CheckoutFlowChanges:
    """``stack`` serves the page; ``write_cart`` has the chat change src/cart.py; ``close`` stops and removes it all."""

    def __init__(self) -> None:
        self.stack = FilterPageStack(more_files={ORDER: _text(ORDER_LINES), CART: CART_TEXT})
        changed = ORDER_LINES[:11] + CHANGED_LINES + ORDER_LINES[14:]
        (self.stack.project / ORDER).write_text(_text(changed), encoding="utf-8")
        (self.stack.project / STORY_MAP).write_text(STORY_MAP_TEXT + f"\n### (S) Customer --> {PLACE_ORDER}\n", encoding="utf-8")

    def write_cart(self) -> None:
        """src/cart.py lines 3 to 8 written, as a chat writes them."""
        lines = ["class Cart:", "    def add(self, book: str) -> str:", "        return book", "", "    def remove(self, book: str) -> str:", "        return book", "", "    # the cart's books"]
        (self.stack.project / CART).write_text(_text(lines), encoding="utf-8")

    def close(self) -> None:
        self.stack.close()


def change_count_said(page) -> str:
    """What the panel's Changes chip says to a screen reader, such as "Changes, 2 changed"."""
    return page.locator(".files-shown-toggle").filter(has_text="Δ").get_attribute("aria-label")
