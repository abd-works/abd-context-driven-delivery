# ---
# fidelity: tactics
# format: py
# ---
#
# One class per building block. Keep only the operations this type is allowed to have.
# Its decorator says which block it is, so a reader and CDD's tools both find it. An entity that is not its aggregate's root carries the entity decorator alone.
# {DomainName} is the aggregate or the concept the block is about.

@aggregate_root
@entity
class {DomainName}(Entity):
    """Identity stays the same when values change. Members change with it."""

    def __init__(self) -> None:
        self.identity = ""
        self.is_root = False


@value_object
class {DomainName}Value:
    """No setters. create, clone, and mix each return a new instance."""

    def create(self) -> "{DomainName}Value":
        return {DomainName}Value()

    def clone(self) -> "{DomainName}Value":
        return {DomainName}Value()

    def mix(self, other: "{DomainName}Value") -> "{DomainName}Value":
        return {DomainName}Value()


@repository
class {DomainName}Repository:
    """A collection. Keep any of these. search may appear more than once; name it search plus what it searches."""

    def create(self, {domain_name}: {DomainName}) -> {DomainName}:
        ...

    def read(self, identity: str) -> {DomainName}:
        ...

    def update(self, {domain_name}: {DomainName}) -> {DomainName}:
        ...

    def delete(self, identity: str) -> None:
        ...

    def search_by_{criterion}(self, {criterion}: str) -> list[{DomainName}]:
        ...


@domain_service
class {DomainName}Service:
    """No state. The operation is one no domain object can perform."""

    def {operation}(self) -> None:
        ...


@domain_event
class {DomainName}{EventName}:
    """The subject is the state of the event."""

    def __init__(self) -> None:
        self.producer = None
        self.consumers = []
        self.subject = None


@specification
class {DomainName}Specification:
    """True when the candidate matches this rule."""

    def is_satisfied_by(self, candidate: {DomainName}) -> bool:
        ...


@factory
class {DomainName}Factory:
    """Builds the aggregate in a valid state."""

    def create(self) -> {DomainName}:
        ...
