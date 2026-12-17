"""The failure examples of the stories under Check CDD Server And Apps In Chat Bar, such as Open Failure From Its Icon's outline, each the failure the chat bar holds as tools/error_display
keeps it (Failure), by the example's name in the outline's Examples table."""
from tools.error_display.failure import Failure

# raised: a failure nobody sent to the chat to be fixed, so FailureFixes holds no stage for it.
raised = Failure.describe("The Story UI did not open", "")
