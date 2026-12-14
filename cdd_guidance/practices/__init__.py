"""The practices CDD ships. Importing this package registers them with the framework's practice catalogue, in the order
the approach walks them, and the supplements that add to them, such as TDD and the Performance overlay, so the framework works with the practices
without naming them."""

from pathlib import Path

from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.markdown import SOURCE_STAMPS

from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.ddd.ddd import Ddd
from cdd_guidance.practices.ux.ux import Ux
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.bdd.bdd import Bdd
from cdd_guidance.practices.tdd.tdd import Tdd
from cdd_guidance.practices.performance.performance import Performance

PRACTICE_CATALOGUE.register(Stories, Ddd, Ux, CleanEngineering, Bdd)
# Supplements add to the practices' fidelities and are never listed among them.
PRACTICE_CATALOGUE.register_supplements(Tdd, Performance)
# The guidance CDD ships is edited by hand, not by the actions that read it, so its files are looked at again at most once
# a second rather than on every read.
SOURCE_STAMPS.hold_steady(Path(__file__).resolve().parent.parent)
