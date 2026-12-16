class MissingFromServedCode(Exception):
    """A failure meaning a call named something the code its server runs does not have: a tool it does not publish, an app no module of it registers, a line of a file that other code wrote. The cdd server answers such a failure with the code each lane runs and what to do (harness/mcp's ServedCodeLacks), since it comes from a caller built from other code than the server runs."""

    pass
