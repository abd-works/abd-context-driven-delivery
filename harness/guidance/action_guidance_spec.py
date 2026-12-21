"""An overlay's action guidance: the ### blocks of its document's Action guidance section, each a ```yaml fence naming the
practice, fidelity and action it applies to, then the prose that action follows there (card 3dc24bb100e7)."""

from expects import be_empty, contain, equal, expect
from mamba import before, description, it

from cdd_guidance.actions.generate.generate import Generate
from cdd_guidance.actions.validate.validate import Validate
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.guidance.action_guidance import ActionGuidanceBlocks
from harness.markdown.markdown import MarkdownText

_DOCUMENT = """## Overview

What the overlay lays over.

## Action guidance

### Model the domain as resources

```yaml
practice: clean_engineering
fidelity: model
action: generate
```

Put each operation on the resource that owns its data.

### Check the code against the model

```yaml
practice: clean_engineering
fidelity: code
action: [generate, validate]
```

Read the model before the code.

## Shared rules

- **`a-rule`** — A rule.
"""


with description("an overlay's action guidance") as self:
    with before.all:
        self.practice = CleanEngineering()
        self.model = self.practice.fidelities.called("model")
        self.code = self.practice.fidelities.called("code")

    with description("with an Action guidance section of two blocks"):
        with before.all:
            self.blocks = ActionGuidanceBlocks(MarkdownText(_DOCUMENT))

        with it("should read each block's heading"):
            expect([block.heading for block in self.blocks]).to(equal(["Model the domain as resources", "Check the code against the model"]))

        with it("should read where each block applies from its fence"):
            expect([(block.practice, block.fidelity, block.actions) for block in self.blocks]).to(equal(
                [("clean_engineering", "model", ("generate",)), ("clean_engineering", "code", ("generate", "validate"))]))

        with it("should keep each block's prose without its fence"):
            expect([block.text for block in self.blocks]).to(equal(
                ["Put each operation on the resource that owns its data.", "Read the model before the code."]))

        with it("should give generate at the model the block for the model"):
            expect([block.heading for block in self.blocks.applying_to(self.model, Generate())]).to(equal(["Model the domain as resources"]))

        with it("should give validate at the model nothing"):
            expect(self.blocks.applying_to(self.model, Validate())).to(be_empty)

        with it("should give each action a block names its block"):
            expect([len(self.blocks.applying_to(self.code, action)) for action in (Generate(), Validate())]).to(equal([1, 1]))

        with it("should hand the agent a block as its heading and its prose"):
            expect(self.blocks.applying_to(self.model, Generate())[0].instructions).to(contain(
                "### Model the domain as resources\n\nPut each operation on the resource that owns its data."))

    with description("with no Action guidance section"):
        with it("should hold no block"):
            expect(list(ActionGuidanceBlocks(MarkdownText("## Overview\n\nNothing more.\n")))).to(be_empty)
