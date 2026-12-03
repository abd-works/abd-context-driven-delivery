"""formats-share-identity on the story map and its scenarios: an epic, story, scenario, step, example or increment read
from one format is the one read from another when both carry its identity (``FormatsShareIdentity``)."""

from __future__ import annotations

from harness.graph.formats_share_identity import FormatsShareIdentity


class StoriesFormatsShareIdentity(FormatsShareIdentity):
    node_types = ("Epic", "SubEpic", "Story", "Increment", "Scenario", "Given", "When", "Then", "Example")
