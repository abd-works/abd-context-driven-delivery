"""Generate Fidelity Outputs at the server tier: the shared scenarios through the generate.generate prompt, on a cdd
server started on a throwaway project."""

from space.kanban.session_board_tiers import ServerTier
from space.kanban.story_test import load_shared, replay

# FidelityGuidance.output_paths is not a cdd tool of its own: generate.generate folds the paths into its instructions.
NO_TOOL_FOR_OUTPUT_PATHS = "no cdd tool returns a fidelity's output paths on their own; generate.generate writes them into its instructions"

LEFT_OUT = {
    "resolve-fidelity-output-paths/put-a-fidelity-s-files-under-its-practice-s-folder": NO_TOOL_FOR_OUTPUT_PATHS,
    "resolve-fidelity-output-paths/rename-a-single-file-output-and-keep-a-pattern": NO_TOOL_FOR_OUTPUT_PATHS,
}

# The domain tier proves every scenario's behaviour; this tier proves the cdd tools reach it, so it replays only
# the fewest scenarios that between them call each tool these scenarios use once.
WIRING = [
    "generate-fidelity-output/count-a-generate-line-as-generate-done",
]

globals().update(replay(load_shared(__file__, "generate-fidelity-outputs"), ServerTier(), LEFT_OUT, only=WIRING))
