"""What a name or expression in user code refers to.

A value is one of:
  Ref(path)        a module, class, function or attribute of the package
  Inst(classes)    an instance of one of these package classes
  Other(label)     proven not to come from the package
  None             unknown
"""
import ast
from dataclasses import dataclass

BUILTIN_TYPES = {"list", "dict", "set", "tuple", "str", "bytes", "int", "float", "bool",
                 "complex", "frozenset", "bytearray", "deque", "defaultdict", "Counter",
                 "OrderedDict", "range", "object_", "None"}


@dataclass(frozen=True)
class Ref:
    path: str


@dataclass(frozen=True)
class Inst:
    classes: frozenset
    local_members: frozenset = frozenset()  # names overridden by a local subclass


@dataclass(frozen=True)
class Other:
    label: str = "other"


@dataclass(frozen=True)
class SelfRef:
    cls: str  # key into the walker's table of local classes


@dataclass(frozen=True)
class Local:
    """A function or class defined in the repository."""
    returns: object = None
    cls: str | None = None


def merge(first, second):
    """Value of a name after two control-flow paths."""
    if first == second:
        return first
    if isinstance(first, Inst) and isinstance(second, Inst):
        return Inst(first.classes | second.classes, first.local_members & second.local_members)
    return None


def instance_of(api, path: str):
    found = api.resolve(path)
    if found["entry"] and found["entry"]["k"] == "class":
        return Inst(frozenset({found["path"]}))
    return None


def return_value(api, entry: dict, receiver: str | None = None):
    """Type a call returns, from the package's annotations or stubs."""
    classes, unresolved = set(), False
    returns = entry.get("ret") or []
    builtins = 0
    for name in returns:
        if name == "Self" and receiver:
            classes.add(receiver)
            continue
        value = instance_of(api, name)
        if value:
            classes |= value.classes
        elif name.split(".")[-1] in BUILTIN_TYPES:
            builtins += 1
        else:
            unresolved = True
    # One member we cannot name means the receiver could be anything
    if unresolved:
        return None
    if classes:
        return Inst(frozenset(classes))
    if returns and builtins == len(returns):
        return Other("builtin")
    return None


def signatures(api, path: str):
    """(entry, signatures) for calling `path`; signatures is None if unknowable."""
    found = api.resolve(path)
    entry = found["entry"]
    if not entry:
        return None, None
    if entry["k"] == "func":
        return entry, entry["sigs"]
    if entry["k"] == "class":
        if entry["opaque"]:
            return entry, None
        for name in ("__init__", "__new__"):
            member = api.member(found["path"], name)
            if member["entry"] and member["entry"]["k"] == "func":
                return member["entry"], member["entry"]["sigs"]
            if member["dynamic"]:
                return entry, None
        return entry, [{"params": []}]
    return entry, None


def argument_type(node, value) -> str:
    """A short description of an argument's shape, for choosing a replacement."""
    if isinstance(node, ast.Dict) or isinstance(node, ast.DictComp):
        return "dict"
    if isinstance(node, (ast.List, ast.ListComp)):
        return "list"
    if isinstance(node, ast.Tuple):
        return "tuple"
    if isinstance(node, ast.Constant):
        return type(node.value).__name__
    if isinstance(value, Inst):
        return "|".join(sorted(c.split(".")[-1] for c in value.classes))
    return "unknown"
