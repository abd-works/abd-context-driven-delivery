"""The CDD architecture's graph rules on the Clean Engineering practice, loaded when the cdd_architecture overlay is
applied."""

from cdd_guidance.patterns.cdd_architecture.practices.clean_engineering.rules.access_rules import (
    AdapterIsGenerated,
    AnnotateWhatTypeScriptReads,
    OneClassPerObject,
    StateLivesBehindTheTool,
)
from cdd_guidance.patterns.cdd_architecture.practices.clean_engineering.rules.layer_rules import (
    AppHoldsPageAndLayoutOnly,
    AppImportsThePresentation,
    BaseComponentsOwnNodeBehaviour,
    GeneratedIsNeverEdited,
    LogicIsSubTypedOnce,
    PresentationHoldsNoLogic,
    TypeScriptInItsWebPackage,
)
from cdd_guidance.patterns.cdd_architecture.practices.clean_engineering.rules.architecture_rules import (
    ModelComesFromTheReading,
    PracticeHasItsDocument,
)

RULES: tuple = (
    PracticeHasItsDocument(),
    ModelComesFromTheReading(),
    OneClassPerObject(),
    StateLivesBehindTheTool(),
    AdapterIsGenerated(),
    AnnotateWhatTypeScriptReads(),
    GeneratedIsNeverEdited(),
    BaseComponentsOwnNodeBehaviour(),
    LogicIsSubTypedOnce(),
    PresentationHoldsNoLogic(),
    AppHoldsPageAndLayoutOnly(),
    AppImportsThePresentation(),
    TypeScriptInItsWebPackage(),
)

BY_SLUG = {rule.slug: rule for rule in RULES}

__all__ = ["BY_SLUG", "RULES"]
