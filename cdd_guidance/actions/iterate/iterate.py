"""Iterate the formal artifacts through the same process as sketch.

Iterate is a standalone action: it runs the sketch's recipe for each listed guidance, writing each round in the
fidelity's own format rather than in a sketch file.
"""
from __future__ import annotations

from cdd_guidance.actions.sketch.sketch import Sketch
from harness.guidance_actions import GuidanceArg, GuidanceAction
from harness.guidance.action_catalogue import TAKES_FORMATS, on_stage
from harness.agent_tools import agent_instructions, agent_toolset, instructions
from harness.installation.files import skill
from harness.mcp.mcp_annotations import mcp

@agent_toolset
class Iterate(GuidanceAction):
    """Iterate the formal artifacts through the same process as sketch, one theme at a time."""

    @on_stage(3, TAKES_FORMATS)
    @mcp
    @skill
    @agent_instructions
    def iterate(self, guidance: GuidanceArg) -> str:
        """Grow each listed guidance's shell one theme at a time, written straight into the artifact the person is iterating rather than a sketch file. Iterate runs the same process as sketch, written in the fidelity's own format instead of a sketch file: the shell at the detail of each listed guidance's Scaffold section, written in every listed guidance in the same turn (the story map and the module map together) into the whole artifact the person is iterating, such as the project's story map, not a separate file, then rendered and published to that artifact's board so the person sees the shell where they already look, then the question of which theme to start, then three or four grill questions on that theme, then those answers written into the same artifacts, which are validated with one fix pass before the review gate. Do not dump the whole product in one cycle. Where the sketch instructions below say the sketch file, save_sketch or the sketch template, read: each listed guidance's own output files, written with generate at the session's format, and that fidelity's template."""
        self._work_on(guidance)
        self.log_running("iterate")
        instructions(self._sketch().sketch)
        "After each theme is written, validate each listed guidance on the files it changed and apply one fix pass, then review_sketch on those files before the next theme."
        return "Iterate complete; sketch process applied to the formal artifacts."

    def _sketch(self) -> Sketch:
        """The sketch whose process each round follows: started inside this iterate, so it works on what the iterate
        lists."""
        return self._inside(Sketch)
