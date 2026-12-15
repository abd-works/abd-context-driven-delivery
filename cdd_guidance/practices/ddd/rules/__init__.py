"""DDD graph rule classes."""

from cdd_guidance.practices.ddd.rules.tactical import (
    EveryClassCarriesDddStereotype,
    ExactlyOneRoot,
    DomainConceptsNotTechnicalNames,
    DomainOperationsCallNoRepository,
    FlaccidDataObject,
    LoadWithIdentityInHand,
    MembersComposedByRoot,
    NoOrphanedObjects,
    OneRepositoryPerRoot,
    PrivateMethodNaming,
    RepositoryIsCollectionLifecycle,
    ScreenInterfaceNotADomainObject,
    ServiceIsHomeless,
)

RULES: tuple = (
    PrivateMethodNaming(),
    FlaccidDataObject(),
    EveryClassCarriesDddStereotype(),
    DomainConceptsNotTechnicalNames(),
    ServiceIsHomeless(),
    RepositoryIsCollectionLifecycle(),
    LoadWithIdentityInHand(),
    OneRepositoryPerRoot(),
    ExactlyOneRoot(),
    MembersComposedByRoot(),
    NoOrphanedObjects(),
    DomainOperationsCallNoRepository(),
    ScreenInterfaceNotADomainObject(),
)

BY_SLUG = {rule.slug: rule for rule in RULES}

__all__ = ["BY_SLUG", "RULES"]
