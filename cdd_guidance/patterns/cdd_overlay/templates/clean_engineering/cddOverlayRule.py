from __future__ import annotations

from harness.graph.practice_rule import PracticeGraphRule


class {{name}}(PracticeGraphRule):
    """{{slug}}"""

    slug = "{{slug}}"
    node_types = ({{judges|quoted}},)
