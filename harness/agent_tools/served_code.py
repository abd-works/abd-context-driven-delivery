class MissingFromServedCode(Exception):
    """A failure meaning a call named something the code its server runs does not have: a tool it does not publish, or an app no module of it registers. The cdd server answers such a failure with the code each lane runs and what to do (harness/mcp's ServedCodeLacks), since it comes from a caller built from other code than the server runs, or, when both lanes lack it, says it is missing from both (MissingFromBothLanes). A file damaged on disk is not one: reloading or restarting does not mend it, so it keeps its own failure, naming the file and line."""

    pass
