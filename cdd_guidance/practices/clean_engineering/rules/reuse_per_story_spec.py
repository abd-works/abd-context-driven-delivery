"""increase-reuse-per-story: the stories for every thousand lines of production code and for every module, the reuse
facts a change should raise, are listed for a judge to compare with the same facts before the change."""

from pathlib import Path
import sys

_REPO_ROOT = Path(__file__).resolve().parents[4]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_true, equal, expect
from mamba import description, it

from cdd_guidance.practices.clean_engineering.rules import BY_SLUG
from cdd_guidance.practices.clean_engineering.rules.reuse_per_story import ReusePerStory

with description("Reuse per story") as self:
    with it("counts the stories for every thousand lines of production code"):
        expect(ReusePerStory(stories=12, code_lines=4000, modules=3).stories_per_thousand_lines).to(equal(3.0))

    with it("counts the stories for every module"):
        expect(ReusePerStory(stories=12, code_lines=4000, modules=3).stories_per_module).to(equal(4.0))

    with it("rises when a story is added and reuses the code already there"):
        before = ReusePerStory(stories=12, code_lines=4000, modules=3)
        after = ReusePerStory(stories=13, code_lines=4000, modules=3)
        expect(after.stories_per_thousand_lines > before.stories_per_thousand_lines).to(be_true)

    with it("answers nothing per line or per module when there is no code"):
        expect(ReusePerStory(stories=5, code_lines=0, modules=0).stories_per_module).to(equal(0.0))

    with it("is judged over the whole working copy"):
        rule = BY_SLUG["increase-reuse-per-story"]
        expect((rule.requires_judge, rule.scope)).to(equal((True, "all")))
