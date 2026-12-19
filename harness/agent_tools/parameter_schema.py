"""The parameters of one tool's callable, read from its Python type hints: the JSON Schema MCP publishes for it, and
the arguments a call sends turned back into the Python types the callable declares."""
from __future__ import annotations

import functools
import inspect
import types as py_types
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, NotRequired, Required, Union, get_args, get_origin, get_type_hints, is_typeddict

# What a type hint is at run time. Python gives a type hint no one class: it is a class such as ``str``, a union such as
# ``str | None``, an alias such as ``list[str]``, a ``TypedDict``, or a typing form such as ``Any`` or
# ``NotRequired[int]``, so it is read through ``get_origin`` and ``get_args`` rather than by its class.
type TypeHint = object

# Python sets this flag on a built-in type, which keeps no attributes of its own (Py_TPFLAGS_IMMUTABLETYPE).
_IMMUTABLE_TYPE_FLAG = 1 << 8


def is_built_in(hint_class: type) -> bool:
    """Whether hint_class is a type Python builds in, such as ``str`` or ``datetime``, rather than a class of the
    program's: it names no object a tool acts on, and it keeps no attributes of its own."""
    return bool(hint_class.__flags__ & _IMMUTABLE_TYPE_FLAG)


_UNION_ORIGINS = {Union, py_types.UnionType}
_ARRAY_ORIGINS = {list, tuple, Sequence}
_OBJECT_ORIGINS = {dict, Mapping}
_SCALAR_SCHEMAS: dict[object, dict[str, Any]] = {
    str: {"type": "string"},
    int: {"type": "integer"},
    float: {"type": "number"},
    bool: {"type": "boolean"},
    type(None): {"type": "null"},
    Path: {"type": "string", "description": "Filesystem path"},
    bytes: {"type": "string"},
}


class ParameterSchema:
    """The parameters a caller passes to one callable, as their type hints declare them. Every reader of a tool's
    parameter types goes through here, so the schema MCP publishes and the arguments it hands on always agree."""

    def __init__(self, callable: Callable[..., object]) -> None:
        self._callable = callable

    @functools.cached_property
    def json_schema(self) -> dict[str, Any]:
        """The JSON Schema of the parameters a caller passes, read once; ``self`` and ``cls`` are not among them."""
        hints = self._hints()
        properties: dict[str, Any] = {}
        required: list[str] = []
        for name, param in self._parameters().items():
            properties[name] = self._parameter_schema(hints, name, param)
            if param.default is inspect.Parameter.empty:
                required.append(name)
        result: dict[str, Any] = {"type": "object", "properties": properties}
        if required:
            result["required"] = required
        return result

    @functools.cached_property
    def names(self) -> tuple[str, ...]:
        """The name of each parameter a caller passes, in the order the callable declares them."""
        return tuple(self._parameters())

    @functools.cached_property
    def takes_any_name(self) -> bool:
        """Whether the callable takes arguments of any name (``**named``), or its signature cannot be read, so no name a
        caller passes can be said to be one it does not take."""
        try:
            signature = inspect.signature(self._callable)
        except (TypeError, ValueError):
            return True
        return any(param.kind is inspect.Parameter.VAR_KEYWORD for param in signature.parameters.values())

    @functools.cached_property
    def defaults(self) -> dict[str, object]:
        """The default of each parameter a caller may leave out, by name, read once."""
        return {name: param.default for name, param in self._parameters().items() if param.default is not inspect.Parameter.empty}

    def with_defaults(self, arguments: Mapping[str, object]) -> dict[str, object]:
        """arguments with each parameter the call left out given its default, as the callable itself would see them: an
        MCP client sends only the arguments it was told are required."""
        return {**self.defaults, **arguments}

    def coerced(self, arguments: Mapping[str, object]) -> dict[str, object]:
        """arguments with each text sent for a ``Path`` parameter made a ``Path``, because JSON carries paths as text."""
        hints = self._hints()
        coerced = dict(arguments)
        for name, param in self._parameters().items():
            value = coerced.get(name)
            if isinstance(value, str) and self._uses_path(hints.get(name, param.annotation)):
                coerced[name] = Path(value)
        return coerced

    def _parameters(self) -> dict[str, inspect.Parameter]:
        try:
            signature = inspect.signature(self._callable)
        except (TypeError, ValueError):
            return {}
        return {name: param for name, param in signature.parameters.items() if self._is_passed(name, param)}

    def _is_passed(self, name: str, param: inspect.Parameter) -> bool:
        if name in {"self", "cls"}:
            return False
        return param.kind in (inspect.Parameter.POSITIONAL_OR_KEYWORD, inspect.Parameter.KEYWORD_ONLY)

    def _uses_path(self, annotation: TypeHint) -> bool:
        if annotation is Path:
            return True
        if get_origin(annotation) in _UNION_ORIGINS:
            return any(self._uses_path(arg) for arg in get_args(annotation))
        return False

    def _hints(self) -> dict[str, Any]:
        function = getattr(self._callable, "__func__", self._callable)
        try:
            return get_type_hints(function)
        except (NameError, TypeError, AttributeError):
            return self._hints_one_by_one(function)

    def _hints_one_by_one(self, function: Callable[..., object]) -> dict[str, Any]:
        """Each annotation read on its own, so one naming a class imported only for type checking, as a return type
        often does to break a circular import, leaves the parameters' types readable. One that cannot be read is left
        out."""
        hints: dict[str, Any] = {}
        module_names = getattr(function, "__globals__", {})
        for name, annotation in getattr(function, "__annotations__", {}).items():
            try:
                hints[name] = eval(annotation, module_names) if isinstance(annotation, str) else annotation
            except NameError:
                continue
        return hints

    def _parameter_schema(self, hints: dict[str, Any], name: str, param: inspect.Parameter) -> dict[str, Any]:
        annotation = hints.get(name, param.annotation)
        if annotation is inspect.Parameter.empty:
            return {"type": "string"}
        return self._annotation_schema(annotation)

    def _annotation_schema(self, annotation: TypeHint) -> dict[str, Any]:
        annotation = self._unwrap_required(annotation)
        if annotation is Any:
            return {}
        if is_typeddict(annotation):
            return self._typed_dict_schema(annotation)
        origin = get_origin(annotation)
        if origin in _UNION_ORIGINS:
            return self._union_schema(annotation)
        if annotation is list or origin in _ARRAY_ORIGINS:
            return self._array_schema(annotation)
        if annotation is dict or origin in _OBJECT_ORIGINS:
            return self._object_schema(annotation)
        return self._scalar_schema(annotation)

    def _unwrap_required(self, annotation: TypeHint) -> TypeHint:
        if get_origin(annotation) in {NotRequired, Required}:
            args = get_args(annotation)
            if args:
                return args[0]
        return annotation

    def _typed_dict_schema(self, annotation: TypeHint) -> dict[str, Any]:
        """A TypedDict as an object of its keys; a key it requires, by ``total`` or ``Required``, is required, and a key
        marked ``NotRequired`` is not. The marks are read from the hints as well as from ``__required_keys__``, because a
        TypedDict declared under ``from __future__ import annotations`` keeps every key in ``__required_keys__``."""
        hints = get_type_hints(annotation, include_extras=True)
        properties = {name: self._annotation_schema(self._unwrap_required(hint)) for name, hint in hints.items()}
        required = [name for name, hint in hints.items() if self._is_required_key(annotation, name, hint)]
        schema: dict[str, Any] = {"type": "object", "properties": properties, "additionalProperties": False}
        if required:
            schema["required"] = required
        return schema

    def _is_required_key(self, annotation: TypeHint, name: str, hint: TypeHint) -> bool:
        """Whether the TypedDict requires the key: marked ``Required``, or not marked ``NotRequired`` and kept by
        ``total``."""
        if get_origin(hint) is Required:
            return True
        if get_origin(hint) is NotRequired:
            return False
        return name in annotation.__required_keys__

    def _union_schema(self, annotation: TypeHint) -> dict[str, Any]:
        variants = [self._annotation_schema(arg) for arg in get_args(annotation)]
        if len(variants) == 1:
            return variants[0]
        return {"anyOf": variants}

    def _array_schema(self, annotation: TypeHint) -> dict[str, Any]:
        args = get_args(annotation)
        item_schema = self._annotation_schema(args[0]) if args else {"type": "string"}
        return {"type": "array", "items": item_schema}

    def _object_schema(self, annotation: TypeHint) -> dict[str, Any]:
        args = get_args(annotation)
        schema: dict[str, Any] = {"type": "object"}
        if len(args) >= 2:
            schema["additionalProperties"] = self._annotation_schema(args[1])
        return schema

    def _scalar_schema(self, annotation: TypeHint) -> dict[str, Any]:
        """A class the schema has no word for is an object; anything else it cannot name is sent as text."""
        if annotation in _SCALAR_SCHEMAS:
            return dict(_SCALAR_SCHEMAS[annotation])
        if inspect.isclass(annotation):
            return {"type": "object"}
        return {"type": "string"}
