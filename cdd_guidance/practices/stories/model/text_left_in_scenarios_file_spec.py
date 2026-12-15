from mamba import description, context, it
from expects import contain_exactly, equal, expect

from cdd_guidance.practices.stories.model.text_left_in_scenarios_file import TextLeftInScenariosFile

_STORY = "## Story: Open Board\n\n#### Scenario: Press opens the board\n\n*When* the Person presses the board button\n"
_NOTE = "The panels open beside the chat.\n"
_TERM = "- ++[Dock](../model.md#dock)++ — where a panel sits,\n  left or right.\n"
_TABLE = "### docks\n\n| dock | side |\n| --- | --- |\n| left dock | left |\n"
_LEFT = f"# Sub-epic: Open Panels\n\n{_NOTE}\n### Domain terms\n\n{_TERM}\n## Examples\n\n{_TABLE}"

with description("the text a scenarios file still writes once it heads no story, joined to another scenarios file of its sub-epic (card b49f00b5b0f2)"):
    with context("with the other file writing a note, terms and examples of its own above its stories"):
        with it("should put each after the other file's own, under the heading it stood under"):
            into = "# Sub-epic: Open Panels\n\nBoards are apps.\n\n### Domain terms\n\n- ++board++ — an app.\n\n## Examples\n\n### boards\n\n| board |\n| --- |\n| queue |\n\n### Background\n\n*Given* a chat\n\n"
            joined = TextLeftInScenariosFile(_LEFT, into + _STORY).joined
            expect(joined).to(equal(into.replace("apps.\n", f"apps.\n\n{_NOTE}").replace("an app.\n", f"an app.\n{_TERM}").replace("### Background", f"{_TABLE}\n### Background") + _STORY))

    with context("with the other file writing nothing above its first story"):
        with it("should put each above that story under a heading of its own"):
            front = "---\nformat: md\n---\n\n"
            joined = TextLeftInScenariosFile(front + _LEFT, front + _STORY).joined
            expect(joined).to(equal(f"{front}{_NOTE}\n## Domain terms\n\n{_TERM}\n## Examples\n\n{_TABLE}\n{_STORY}"))

    with context("with the other file writing the same text already"):
        with it("should leave the other file as it was"):
            into = f"{_LEFT}\n{_STORY}"
            expect(TextLeftInScenariosFile(_LEFT, into).changes).to(equal([]))

    with context("with the other file saying something else of the same term, the same table and the front matter"):
        with it("should name each as text it has no place for"):
            into = "---\nformat: md\n---\n\n" + _LEFT.replace("where a panel sits", "an edge of the window").replace("| left dock | left |", "| right dock | right |") + "\n" + _STORY
            text = TextLeftInScenariosFile("---\nowner: Ann\n---\n\n" + _LEFT, into)
            expect(text.with_no_place).to(contain_exactly('front matter: "owner: Ann"', 'Domain terms: "- ++[Dock](../model.md#dock)++ — where a panel sits, left or right."', 'docks: "| dock | side | | --- | --- | | left dock | left |"'))

    with context("with a heading inside a fenced block"):
        with it("should put the block whole in the other file"):
            fenced = "```\n# Not a heading\n\n- not a term\n```\n"
            joined = TextLeftInScenariosFile(f"# Sub-epic: Open Panels\n\n{fenced}", _STORY).joined
            expect(joined).to(equal(f"{fenced}\n{_STORY}"))
