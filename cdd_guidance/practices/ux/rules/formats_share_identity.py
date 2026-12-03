"""formats-share-identity in Ux: a screen, region, control, interaction, transition, content type or navigation component read from one format is the one read from
another when both carry its identity (``FormatsShareIdentity``)."""

from __future__ import annotations

from harness.graph.formats_share_identity import FormatsShareIdentity


class UxFormatsShareIdentity(FormatsShareIdentity):
    node_types = ("Screen", "Region", "Control", "StoryDemoControl", "Interaction", "Transition", "ContentType", "NavComponent")
