"""The CDD tool's graph rules on the Clean Engineering practice, loaded when the cdd_tool overlay is applied."""

from cdd_guidance.patterns.cdd_tool.practices.clean_engineering.rules.tool_rules import RULES

BY_SLUG = {rule.slug: rule for rule in RULES}

__all__ = ["BY_SLUG", "RULES"]
