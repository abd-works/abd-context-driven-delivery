"""The strategies and goals the planning stories and specs use."""
from __future__ import annotations

from pathlib import Path

NEW_USER_STORY = "new-user-story"
NEW_THIN_SLICE = "new-thin-slice"
BUG_FIX = "bug-fix"
REGULATORY = "regulatory-compliance-heavy"
WATERFALL = "waterfall"
PAY_BY_INVOICE = "Let a customer pay by invoice"
PAY_BY_INVOICE_INCREMENT = "Pay By Invoice"

# A strategy whose file says when it fits and its cards, and leaves every other part out.
HALF_WRITTEN_FILE = Path("strategies") / "half-written.md"
HALF_WRITTEN = "# Half written\n\n**When it fits:** never.\n\n## Cards\nOne card.\n"

# A whole strategy, with one part of its work done by the lead alone, one by bots, and one strategy linked twice.
WHOLE_FILE = Path("strategies") / "tidy-up.md"
WHOLE = """# Tidy up

**When it fits:** a module has grown untidy.

**Increment:** none. It delivers no story.

## Context
The module's card.

## Bots
| When | Bots |
|---|---|
| One module | None. The lead tidies it |
| Several modules | One bot for each module, three at a time |

Two modules that share a file go to one bot.

## Cards
One card for each module.

## Practices
`clean-engineering-code`.

## Tests
- Each module: its own unit specs, when it is finished.

## Checks
- The finished module.

## Rules
- Change no behaviour. See the [guide](../planning.md).

## Change strategy when
- A defect turns up: [bug fix](bug-fix.md).
- Behaviour has to change: [new user story](new-user-story.md), or [bug fix](bug-fix.md) when it was wrong.
"""
