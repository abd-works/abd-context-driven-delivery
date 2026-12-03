"""formats-share-identity in Clean Engineering: a class read from one format is the one read from
another when both carry its identity (``FormatsShareIdentity``)."""

from __future__ import annotations

from harness.graph.formats_share_identity import FormatsShareIdentity


class CleanEngineeringFormatsShareIdentity(FormatsShareIdentity):
    node_types = ("OoadClass",)
