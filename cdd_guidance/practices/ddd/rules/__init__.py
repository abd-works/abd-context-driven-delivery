"""DDD graph rule classes."""

from cdd_guidance.practices.ddd.rules.formats_share_identity import DddFormatsShareIdentity
from cdd_guidance.practices.ddd.rules.tactical import (
    EveryClassCarriesDddStereotype,
    DomainConceptsNotTechnicalNames,
    DomainOperationsCallNoRepository,
    FlaccidDataObject,
    LoadWithIdentityInHand,
    NoOrphanedObjects,
    PrivateMethodNaming,
    RepositoryIsCollectionLifecycle,
    ScreenInterfaceNotADomainObject,
    ServiceIsHomeless,
)

RULES: tuple = (
    DddFormatsShareIdentity(),
    PrivateMethodNaming(),
    FlaccidDataObject(),
    EveryClassCarriesDddStereotype(),
    DomainConceptsNotTechnicalNames(),
    ServiceIsHomeless(),
    RepositoryIsCollectionLifecycle(),
    LoadWithIdentityInHand(),
    NoOrphanedObjects(),
    DomainOperationsCallNoRepository(),
    ScreenInterfaceNotADomainObject(),
)

BY_SLUG = {rule.slug: rule for rule in RULES}

__all__ = ["BY_SLUG", "RULES"]
