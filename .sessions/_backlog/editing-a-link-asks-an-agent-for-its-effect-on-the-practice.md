# Editing a link asks an agent for its effect on the practice

The person, 2026-12-15: "editing any edge should invoke AI to generate impact practice acc to edge and recreate the edges properly".

When a link between nodes is added, changed or removed (such as a screen's domain terms, a control's bound property, a step naming a class, a story demonstrating a model node), CDD asks an agent to work out what that change means in the practice the link reaches, by the kind of link: which nodes in that practice must change with it. The agent then makes those changes through the node tools, so the links that depend on the edited one are made again correctly rather than left naming something that no longer fits.

Context: links are now declared in each practice's schema (written: blocks, read through WrittenBlocks), and the domain terms and bound property became links only (card 4c3d4c306457), so every link edit goes through one link tool where this can start.
