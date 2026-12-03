"""formats-share-identity in Ddd: a bounded context or aggregate read from one format is the one read from
another when both carry its identity (``FormatsShareIdentity``)."""

from __future__ import annotations

from harness.graph.formats_share_identity import FormatsShareIdentity


class DddFormatsShareIdentity(FormatsShareIdentity):
    node_types = ("BoundedContext", "Aggregate")
