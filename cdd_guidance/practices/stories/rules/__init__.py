"""Story graph rules, one module per fidelity."""

from cdd_guidance.practices.stories.rules.acceptance_tests import (
    CodeStepsInvokeCode,
    DomainFixtureExampleFiles,
    ExampleRoleNames,
    ExamplesExportDataNotRepository,
    StoryTestWritesItsScenariosSteps,
)
from cdd_guidance.practices.stories.rules.scenarios import (
    AndChaining,
    BehavioralAndSystemObservableOutcomes,
    ButMarksMissingState,
    DomainTermsLinkToModel,
    ExamplesTraceDomainModel,
    FlaggedWritesIntendedGwt,
    GivenNamesComplexStateRootFirst,
    GwtStepsTraceToDomainOperations,
    OutlineExamplesFillEveryPlaceholder,
    OutlineHoldsExamplesOfTheSameSteps,
    PersonStoriesShowThePersonActing,
    PlainEnglishGwtSteps,
    RepositoriesCalledOnlyByTheFlow,
    ScenariosDifferInWhenOrOutcome,
    ScenariosNameAStoryOnTheMap,
    ScenariosShape,
    StepSaysMoreThanAnExampleName,
    ThenObservesAnExample,
    WhenHoldsTheOperation,
    WhenNamesIntentNotInterfaceGesture,
)
from cdd_guidance.practices.stories.rules.story_map import (
    BranchOnMechanicalUniqueness,
    ChildCountFitsLayer,
    KebabCasePaths,
    StoryScenariosAtMostSeven,
    RightSizeStoryNodes,
    StoryNameCapturesSystemMechanic,
    VerbNounFormat,
)

RULES: tuple = (
    ChildCountFitsLayer(),
    StoryScenariosAtMostSeven(),
    VerbNounFormat(),
    ScenariosShape(),
    KebabCasePaths(),
    StoryNameCapturesSystemMechanic(),
    PlainEnglishGwtSteps(),
    RightSizeStoryNodes(),
    ExamplesExportDataNotRepository(),
    GwtStepsTraceToDomainOperations(),
    DomainFixtureExampleFiles(),
    CodeStepsInvokeCode(),
    StoryTestWritesItsScenariosSteps(),
    ExampleRoleNames(),
    AndChaining(),
    ButMarksMissingState(),
    WhenHoldsTheOperation(),
    OutlineHoldsExamplesOfTheSameSteps(),
    OutlineExamplesFillEveryPlaceholder(),
    ExamplesTraceDomainModel(),
    DomainTermsLinkToModel(),
    WhenNamesIntentNotInterfaceGesture(),
    BehavioralAndSystemObservableOutcomes(),
    FlaggedWritesIntendedGwt(),
    BranchOnMechanicalUniqueness(),
    GivenNamesComplexStateRootFirst(),
    ScenariosNameAStoryOnTheMap(),
    ThenObservesAnExample(),
    StepSaysMoreThanAnExampleName(),
    ScenariosDifferInWhenOrOutcome(),
    PersonStoriesShowThePersonActing(),
    RepositoriesCalledOnlyByTheFlow(),
)

BY_SLUG = {rule.slug: rule for rule in RULES}

__all__ = ["BY_SLUG", "RULES"]
