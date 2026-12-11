from mamba import before, context, description, it
from expects import contain, equal, expect

from cdd_guidance.practices.stories.model.story_section_moved import StorySectionMoved

MODEL = "../../../harness/chat-ui/.context/domain-model.md"
SUB_EPIC = "move-work-forward-from-chat-bar/integrate-apps"
SHARED = f"""---
fidelity: [specification]
---

# Sub-epic: Integrate Apps

### Domain terms

- ++[Side Panel]({MODEL}#side-panel)++ — the pane beside the chat.
- ++[Story UI]({MODEL}#story-ui)++ — the story editor app.
- ++[Kanban]({MODEL}#kanban)++ — the board app.

## Examples

### editor panels

| panel | app |
| --- | --- |
| story ui panel | Story UI |

### panels

| panel | width |
| --- | --- |
| wide panel | 400 |

### Background

*Given* the Person works in a chat with the chat bar

## Story: Open Story UI Side Panel

### Evidence

| Source | Note |
|--------|------|
| `notes.md` | the side panel |

#### Scenario: Press opens the editor

*When* the Person presses the ++[Side Panel]({MODEL}#side-panel)++ button for the [story ui panel](#{SUB_EPIC}/story-ui-panel) in the [wide panel](#{SUB_EPIC}/wide-panel)
*Then* the ++[Story UI]({MODEL}#story-ui)++ opens in [its row](#{SUB_EPIC}/open-story-ui-side-panel/first-row)

## Story: Open Kanban Side Panel

#### Scenario: Press opens the board

*When* the Person presses the ++[Side Panel]({MODEL}#side-panel)++ button for the [wide panel](#{SUB_EPIC}/wide-panel)
*Then* the ++[Kanban]({MODEL}#kanban)++ opens
"""
EXAMPLES = {"editor panels": ["story-ui-panel"], "panels": ["wide-panel"]}
NEW_STORY = "deploy-apps/host-apps/open-story-ui-side-panel"


def _moved(text: str = SHARED) -> StorySectionMoved:
    heading = text.splitlines().index("## Story: Open Story UI Side Panel") + 1
    return StorySectionMoved(text, heading, (SUB_EPIC, f"{SUB_EPIC}/open-story-ui-side-panel", NEW_STORY), (SUB_EPIC, NEW_STORY), EXAMPLES)


def _left(text: str, moved: StorySectionMoved) -> str:
    lines = text.splitlines(keepends=True)
    for first, last in moved.taken_out:
        lines[first - 1:last] = []
    return "".join(lines)


with description("a story's section moved out of the scenarios file it shares with the other stories of its sub-epic, into its own scenarios file (card c2d6d17c39bf)") as self:
    with context("moved under another epic one level deeper, beside a story that links some of what the file shares"):
        with before.all:
            self.moved = _moved()
            self.own = self.moved.own_file
            self.left = _left(SHARED, self.moved)

        with it("should head its own file with the shared file's front matter and its story at the second level"):
            expect(self.own).to(contain("---\nfidelity: [specification]\n---\n\n## Story: Open Story UI Side Panel\n\n"))

        with it("should list the domain terms it links, each link reaching the model from the new folder"):
            expect(self.own).to(contain("### Domain terms\n\n- ++[Side Panel](../../../../harness/chat-ui/.context/domain-model.md#side-panel)++ — the pane beside the chat.\n- ++[Story UI](../../../../harness/chat-ui/.context/domain-model.md#story-ui)++ — the story editor app.\n\n### Evidence"))

        with it("should leave out the domain term it does not link"):
            expect("Kanban" in self.own).to(equal(False))

        with it("should write the Examples tables it links one level below its story, then the Background, before its scenarios"):
            expect(self.own).to(contain("### Examples\n\n#### editor panels\n\n| panel | app |\n| --- | --- |\n| story ui panel | Story UI |\n\n#### panels\n\n| panel | width |\n| --- | --- |\n| wide panel | 400 |\n\n### Background\n\n*Given* the Person works in a chat with the chat bar\n\n#### Scenario: Press opens the editor"))

        with it("should link each example it took and each of its own by the path it has under the story now"):
            expect(self.own).to(contain(f"[story ui panel](#{NEW_STORY}/story-ui-panel) in the [wide panel](#{NEW_STORY}/wide-panel)"))
            expect(self.own).to(contain(f"[its row](#{NEW_STORY}/first-row)"))

        with it("should take its section out of the shared file, and the term and table no other story links"):
            expect(self.left).to(equal(SHARED.replace("## Story: Open Story UI Side Panel" + SHARED.split("## Story: Open Story UI Side Panel")[1].split("## Story: Open Kanban")[0], "").replace(f"- ++[Story UI]({MODEL}#story-ui)++ — the story editor app.\n", "").replace("### editor panels\n\n| panel | app |\n| --- | --- |\n| story ui panel | Story UI |\n\n", "")))

        with it("should keep in the shared file the Background the other story still starts from"):
            expect(self.left).to(contain("### Background\n\n*Given* the Person works in a chat with the chat bar\n\n## Story: Open Kanban Side Panel"))

    with context("the only story of its file"):
        with before.all:
            alone = SHARED.split("## Story: Open Kanban Side Panel")[0].rstrip() + "\n"
            self.moved = _moved(alone)
            self.left = _left(alone, self.moved)

        with it("should leave only the file's heading and what nothing links"):
            expect(self.left).to(equal(f"---\nfidelity: [specification]\n---\n\n# Sub-epic: Integrate Apps\n\n### Domain terms\n\n- ++[Kanban]({MODEL}#kanban)++ — the board app.\n\n"))
