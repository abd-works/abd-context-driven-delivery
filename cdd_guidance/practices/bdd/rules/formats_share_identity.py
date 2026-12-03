"""formats-share-identity in Bdd: a describe, context or it block read from one format is the one read from
another when both carry its identity (``FormatsShareIdentity``)."""

from __future__ import annotations

from harness.graph.formats_share_identity import FormatsShareIdentity


class BddFormatsShareIdentity(FormatsShareIdentity):
    node_types = ("Description", "Context", "Observation")
