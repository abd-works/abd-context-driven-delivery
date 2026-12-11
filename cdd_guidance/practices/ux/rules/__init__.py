"""UX graph rule classes."""

from cdd_guidance.practices.ux.rules.canvas_rules import (
    EveryScenarioHasAState,
    EveryScenarioInScopeReachesAScreen,
    EveryScenarioOfAShownStoryReachesAScreen,
    ScenarioListedOnce,
    ScreenFollowsScenario,
    ScreenIsAPrototype,
)
from cdd_guidance.practices.ux.rules.canvas_source_rules import ColoursFromTheTheme, PositionsHoldNoData, ScreenFilesFromProduction
from cdd_guidance.practices.ux.rules.screen_rules import (
    InteractionCarriesAWholePair,
    InteractionNamesAreUnique,
    StepLinksReachAStep,
    StepsReachAScreenThroughPairs,
    ShownLinksNameANode,
    ScreenIsACombinationOfViews,
    ScreenNamesUseDomainTerms,
    ScreenStoryBudget,
)

RULES: tuple = (
    ScreenStoryBudget(),
    ScreenNamesUseDomainTerms(),
    ScreenIsAPrototype(),
    ScreenFollowsScenario(),
    EveryScenarioHasAState(),
    EveryScenarioOfAShownStoryReachesAScreen(),
    EveryScenarioInScopeReachesAScreen(),
    ScenarioListedOnce(),
    ScreenFilesFromProduction(),
    PositionsHoldNoData(),
    InteractionCarriesAWholePair(),
    InteractionNamesAreUnique(),
    StepsReachAScreenThroughPairs(),
    StepLinksReachAStep(),
    ShownLinksNameANode(),
    ScreenIsACombinationOfViews(),
    ColoursFromTheTheme(),
)
BY_SLUG = {rule.slug: rule for rule in RULES}

__all__ = ["BY_SLUG", "RULES"]
