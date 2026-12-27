"""Download a wheel, build a static API index of it and resolve names in it.

Nothing from the package is ever imported or executed. Names are resolved on
demand with a visited set, so self-referencing aliases such as
pandas.pandas -> pandas cannot expand combinatorially.
"""
import ast
import io
import json
import os
import re
import tempfile
import warnings
import zipfile
from pathlib import PurePosixPath

from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

from services.migration import cache, net
from services.migration.errors import MigrationError, UnsupportedPackage

MAX_WHEEL_BYTES = 50 * 1024 * 1024
MAX_EXTRACTED_BYTES = 4 * MAX_WHEEL_BYTES
MAX_WHEEL_FILES = 10000
MAX_DEPTH = 25
<<<<<<< HEAD
INDEX_VERSION = 4
=======
INDEX_VERSION = 3
>>>>>>> origin/migration-upgrade
TEST_PARTS = {"tests", "test", "_tests", "testing_data", "__pycache__"}


# ---------------------------------------------------------------- PyPI
def pypi_json(package: str, version: str | None = None) -> dict:
    suffix = f"/{version}" if version else ""
    try:
        return json.loads(net.fetch(f"https://pypi.org/pypi/{package}{suffix}/json"))
    except net.NotFound as error:
        label = f"{package} {version}" if version else package
        raise MigrationError(f"{label} was not found on PyPI.") from error


def choose_wheel(info: dict, package: str, version: str) -> dict:
    wheels = [f for f in info.get("urls", []) if f["filename"].endswith(".whl")]
    if not wheels:
        raise UnsupportedPackage(f"{package} {version} has no wheel on PyPI.")

    def rank(wheel):
        name = wheel["filename"]
        return (not name.endswith("none-any.whl"), "manylinux" not in name,
                "x86_64" not in name, "-cp31" not in name, name)

    wheel = min(wheels, key=rank)
    if wheel.get("size", 0) > MAX_WHEEL_BYTES:
        raise UnsupportedPackage(f"{package} {version} wheel is larger than 50 MB.")
    return wheel


def validate_request(package: str, current: str, target: str) -> tuple[str, str, str]:
    """PEP 440 versions, current < target, both on PyPI with a usable wheel."""
    try:
        old, new = Version(current), Version(target)
    except InvalidVersion as error:
        raise MigrationError("Enter valid PEP 440 package versions.") from error
    if new <= old:
        raise MigrationError("Target version must be newer than the current version.")
    package = canonicalize_name(package)
    for version in (str(old), str(new)):
        choose_wheel(pypi_json(package, version), package, version)
    return package, str(old), str(new)


# ---------------------------------------------------------------- wheel
def extract_wheel(data: bytes, folder: str) -> None:
    """Extract only .py/.pyi sources, plus empty markers for compiled modules."""
    with zipfile.ZipFile(io.BytesIO(data)) as wheel:
        members = wheel.infolist()
        if len(members) > MAX_WHEEL_FILES:
            raise UnsupportedPackage("Wheel contains too many files.")
        if sum(member.file_size for member in members) > MAX_EXTRACTED_BYTES:
            raise UnsupportedPackage("Wheel is too large to extract.")
        for member in members:
            path = PurePosixPath(member.filename)
            if (path.is_absolute() or "\\" in member.filename or ".." in path.parts
                    or any(":" in part for part in path.parts)):
                raise UnsupportedPackage("Wheel contains an unsafe file path.")
            if not path.parts or path.parts[0].endswith((".dist-info", ".data", ".libs")):
                continue
            compiled = path.suffix in (".so", ".pyd")
            if not (compiled or path.suffix in (".py", ".pyi")):
                continue
            target = os.path.abspath(os.path.join(folder, *path.parts))
            if os.path.commonpath((os.path.abspath(folder), target)) != os.path.abspath(folder):
                raise UnsupportedPackage("Wheel contains an unsafe file path.")
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as destination:
                if not compiled:
                    with wheel.open(member) as source:
                        destination.write(source.read(MAX_EXTRACTED_BYTES + 1))


# ---------------------------------------------------------------- indexing
def _dotted(node) -> str | None:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    return ".".join([node.id, *reversed(parts)])


def _message(node, variables=None) -> str:
    """Render a warning message without evaluating anything."""
    variables = variables or {}
    if isinstance(node, ast.Constant):
        return node.value if isinstance(node.value, str) else ""
    if isinstance(node, ast.JoinedStr):
        return "".join(
            _message(v, variables) if isinstance(v, ast.Constant)
            else variables.get(_dotted(v.value), "{" + (_dotted(v.value) or "...") + "}")
            for v in node.values)
    if isinstance(node, ast.BinOp):
        return _message(node.left, variables) + _message(node.right, variables)
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("format", "dedent"):
            return _message(node.func.value, variables)
        return _message(node.args[0], variables) if node.args else ""
    return ""


DEPRECATION_CATEGORY = re.compile(r"Deprecat|FutureWarning|Removed")


def _warning_call(call: ast.Call, variables=None) -> dict | None:
    if (_dotted(call.func) or "").split(".")[-1] != "warn" or not call.args:
        return None
    first = call.args[0]
    category = next((k.value for k in call.keywords if k.arg == "category"), None)
    category = category or (call.args[1] if len(call.args) > 1 else None)
    if category is None and isinstance(first, ast.Call):
        category = first.func
    if isinstance(category, ast.Call):
        category = category.func
    name = (_dotted(category) or "").split(".")[-1] if category is not None else ""
    if not DEPRECATION_CATEGORY.search(name):
        return None
    text = " ".join(_message(first, variables).split())
    if name == "FutureWarning" and not re.search(r"deprecat|remov|renam|no longer", text, re.I):
        kind = "behavior"
    else:
        kind = "deprecation"
    return {"category": name, "message": text[:600], "kind": kind, "line": call.lineno}


<<<<<<< HEAD
def _requires_special_type(test) -> bool:
    """True if the branch only runs for an instance of a non-builtin class."""
    if isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And):
        return any(_requires_special_type(value) for value in test.values)
    if not (isinstance(test, ast.Call) and _dotted(test.func) == "isinstance" and len(test.args) == 2):
        return False
    kinds = test.args[1].elts if isinstance(test.args[1], ast.Tuple) else [test.args[1]]
    names = [(_dotted(kind) or "").split(".")[-1] for kind in kinds]
    return bool(names) and all(name[:1].isupper() for name in names)


=======
>>>>>>> origin/migration-upgrade
def _function_warnings(node) -> list[dict]:
    """Deprecation warnings in a body, with the parameters their conditions test."""
    arguments = node.args
    parameters = {a.arg for a in [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs]}
    parameters -= {"self", "cls"}
    found = []

<<<<<<< HEAD
    def visit(statement, tested, conditional, special=False):
=======
    def visit(statement, tested, conditional):
>>>>>>> origin/migration-upgrade
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return
        if isinstance(statement, ast.Call):
            warning = _warning_call(statement)
            if warning:
<<<<<<< HEAD
                warning.update(conditional=conditional, params=sorted(tested), special=special)
                found.append(warning)
        if isinstance(statement, (ast.If, ast.While)):
            names = {n.id for n in ast.walk(statement.test) if isinstance(n, ast.Name)}
            visit(statement.test, tested, conditional, special)
            narrowed = special or _requires_special_type(statement.test)
            for child in statement.body:
                visit(child, tested | (names & parameters), True, narrowed)
            for child in statement.orelse:
                visit(child, tested | (names & parameters), True, special)
            return
        conditional = conditional or isinstance(statement, (ast.For, ast.ExceptHandler))
        for child in ast.iter_child_nodes(statement):
            visit(child, tested, conditional, special)
=======
                warning.update(conditional=conditional, params=sorted(tested))
                found.append(warning)
        if isinstance(statement, (ast.If, ast.While)):
            names = {n.id for n in ast.walk(statement.test) if isinstance(n, ast.Name)}
            visit(statement.test, tested, conditional)
            for child in [*statement.body, *statement.orelse]:
                visit(child, tested | (names & parameters), True)
            return
        conditional = conditional or isinstance(statement, (ast.For, ast.ExceptHandler))
        for child in ast.iter_child_nodes(statement):
            visit(child, tested, conditional)
>>>>>>> origin/migration-upgrade

    for statement in node.body:
        visit(statement, set(), False)
    return found[:12]


def _docstring_deprecations(node) -> list[dict]:
    lines = (ast.get_docstring(node, clean=True) or "").splitlines()
    found, parameter, in_parameters = [], None, False
    for index, line in enumerate(lines):
        stripped = line.strip()
        if index + 1 < len(lines) and re.fullmatch(r"-{3,}", lines[index + 1].strip()):
            in_parameters = stripped in ("Parameters", "Other Parameters")
            parameter = None
        header = re.match(r"^(\*{0,2}\w+)\s*:", line)
        if in_parameters and header:
            parameter = header.group(1).lstrip("*")
        if stripped.startswith(".. deprecated::"):
            indent = len(line) - len(line.lstrip())
            body = [stripped.split("::", 1)[1].strip()]
            for following in lines[index + 1:index + 8]:
                if not following.strip() or len(following) - len(following.lstrip()) <= indent:
                    break
                body.append(following.strip())
            found.append({"message": "Deprecated since " + " ".join(body)[:500],
                          "param": parameter if in_parameters else None, "line": node.lineno})
    return found


def _signature(node, is_method: bool) -> dict:
    arguments = node.args
    decorators = [(_dotted(d) or "").split(".")[-1] for d in node.decorator_list]
    positional = [*arguments.posonlyargs, *arguments.args]
    defaults = [None] * (len(positional) - len(arguments.defaults)) + list(arguments.defaults)
    parameters = []

    def add(argument, kind, default=None):
        parameters.append({"n": argument.arg, "k": kind,
                           "d": None if default is None else ast.unparse(default)[:80]})

    for index, (argument, default) in enumerate(zip(positional, defaults)):
        add(argument, "pos" if index < len(arguments.posonlyargs) else "any", default)
    if arguments.vararg:
        add(arguments.vararg, "var")
    for argument, default in zip(arguments.kwonlyargs, arguments.kw_defaults):
        add(argument, "kwonly", default)
    if arguments.kwarg:
        add(arguments.kwarg, "varkw")
    if is_method and "staticmethod" not in decorators and parameters:
        parameters = parameters[1:]
    return {"params": parameters}


class _Module:
    def __init__(self, name: str, is_package: bool, file: str):
        self.name, self.is_package, self.file = name, is_package, file
        self.package = name if is_package else name.rpartition(".")[0]
        self.data = {"names": {}, "stars": [], "all": None, "file": file,
                     "dynamic": False, "compiled": False}
        self.constants = {}

    def absolute(self, module: str | None, level: int) -> str:
        if not level:
            return module or ""
        parts = self.package.split(".")
        parts = parts[:len(parts) - level + 1]
        return ".".join(parts + ([module] if module else []))

    def annotation(self, node, scope: dict) -> list[str]:
        if node is None:
            return []
        if isinstance(node, ast.Constant):
            if not isinstance(node.value, str):
                return []
            try:
                node = ast.parse(node.value, mode="eval").body
            except SyntaxError:
                return []
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            return self.annotation(node.left, scope) + self.annotation(node.right, scope)
        if isinstance(node, ast.Subscript):
            base = (_dotted(node.value) or "").split(".")[-1]
            if base in ("Optional", "Annotated", "Union"):
                items = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
                items = items[:1] if base == "Annotated" else items
                return [t for item in items for t in self.annotation(item, scope)]
            return self.annotation(node.value, scope)
        name = _dotted(node)
        if not name or name in ("None",):
            return []
        if name.split(".")[-1] == "Self":
            return ["Self"]
        head, _, rest = name.partition(".")
        entry = scope.get(head)
        if entry and entry["k"] == "alias":
            head = entry["t"]
        elif entry or head[:1].isupper():
            head = f"{self.name}.{head}"
        return [head + ("." + rest if rest else "")]

    def function(self, node, scope: dict, existing: dict | None, is_method: bool) -> dict:
        decorators = [(_dotted(d.func if isinstance(d, ast.Call) else d) or "").split(".")[-1]
                      for d in node.decorator_list]
        signature = _signature(node, is_method)
        if "overload" in decorators:
            if existing and existing["k"] == "func" and not existing.get("overload"):
                return existing
            entry = existing if existing and existing.get("overload") else {
                "k": "func", "overload": True, "sigs": [], "warn": [], "doc": [], "ret": [],
                "line": node.lineno, "file": self.file}
            entry["sigs"].append(signature)
            entry["ret"] = sorted(set(entry["ret"] + self.annotation(node.returns, scope)))
            return entry
        if {"setter", "deleter"} & set(decorators) and existing:
            return existing
        found = _function_warnings(node)
        documented = _docstring_deprecations(node)
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                decorator = ast.Call(func=decorator, args=[], keywords=[])
            name = (_dotted(decorator.func) or "").split(".")[-1]
            texts = [_message(a) for a in [*decorator.args, *[k.value for k in decorator.keywords]]]
            if name in ("deprecated", "deprecate"):
                documented.append({"message": " ".join(t for t in texts if t)[:500] or "Marked @deprecated",
                                   "param": None, "line": node.lineno, "decorator": True})
            elif name in ("deprecate_kwarg", "deprecated_parameter", "deprecate_parameter"):
                old = next((t for t in texts if t), None)
                if old:
                    documented.append({"message": f"Parameter '{old}' is deprecated.", "param": old,
                                       "line": node.lineno, "decorator": True})
        entry = {"k": "func", "sigs": [signature], "warn": found, "doc": documented,
                 "ret": self.annotation(node.returns, scope), "line": node.lineno, "file": self.file}
        if {"property", "cached_property", "cache_readonly"} & set(decorators):
            entry["property"] = True
        return entry

    def klass(self, node, scope: dict) -> dict:
        members = {}
        entry = {"k": "class", "bases": [], "members": members, "line": node.lineno,
                 "file": self.file, "doc": _docstring_deprecations(node), "warn": [],
                 "opaque": any((_dotted(d.func if isinstance(d, ast.Call) else d) or "")
                               .split(".")[-1] in ("dataclass", "define", "attrs", "attr.s")
                               for d in node.decorator_list)
                 or any(k.arg == "metaclass" for k in node.keywords)}
        for base in node.bases:
            entry["bases"].extend(self.annotation(base, scope)[:1]
                                  or ([] if _dotted(base) == "object" else ["?"]))
        local = dict(scope)
        for statement in _statements(node.body):
            if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
                members[statement.name] = self.function(statement, local, members.get(statement.name), True)
                if statement.name in ("__init__", "__new__"):
                    entry["warn"].extend(members[statement.name]["warn"])
            elif isinstance(statement, ast.ClassDef):
                members[statement.name] = self.klass(statement, local)
            elif isinstance(statement, (ast.Assign, ast.AnnAssign)):
                targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
                for target in targets:
                    if not isinstance(target, ast.Name):
                        continue
                    source = _dotted(statement.value) if statement.value is not None else None
                    if source in members:
                        members[target.id] = members[source]
                    else:
                        members[target.id] = {
                            "k": "attr", "file": self.file, "line": statement.lineno,
                            "type": self.annotation(getattr(statement, "annotation", None), local)}
        init = members.get("__init__")
        if init:  # self.x = ... attributes exist on instances
            for child in ast.walk(node):
                if (isinstance(child, ast.Attribute) and isinstance(child.ctx, ast.Store)
                        and isinstance(child.value, ast.Name) and child.value.id == "self"):
                    members.setdefault(child.attr, {"k": "attr", "type": [], "file": self.file,
                                                    "line": child.lineno})
        return entry

    def lazy_exports(self, node) -> None:
        """Read a module __getattr__: which names it serves, and which it rejects."""
        if not node.args.args:
            return
        argument = node.args.args[0].arg
        understood = False

        def names_in(test):
            found = []
            for child in ast.walk(test):
                if not (isinstance(child, ast.Compare) and isinstance(child.left, ast.Name)
                        and child.left.id == argument and len(child.ops) == 1):
                    continue
                right = child.comparators[0]
                if isinstance(child.ops[0], ast.Eq) and isinstance(right, ast.Constant):
                    found.append((right.value, ""))
                elif isinstance(child.ops[0], ast.In):
                    values = self.constants.get(_dotted(right))
                    if values is None:
                        values = _constant_names(right)
                    found.extend((values or {}).items())
            return found

        for branch in [n for n in ast.walk(node) if isinstance(n, ast.If)]:
            served = names_in(branch.test)
            if not served:
                continue
            understood = True
            inner = [n for s in branch.body for n in ast.walk(s)]
            raises = any(isinstance(n, ast.Raise) for n in inner) and not any(
                isinstance(n, ast.Return) for n in inner)
            for name, text in served:
                variables = {argument: name}
                messages = [w for n in inner if isinstance(n, ast.Call)
                            for w in [_warning_call(n, variables)] if w]
                for raised in [n for n in inner if isinstance(n, ast.Raise) and n.exc is not None]:
                    rendered = " ".join(_message(raised.exc, variables).split())
                    text = text or rendered
                if raises:
                    self.data["names"][name] = {"k": "tombstone", "message": text[:600],
                                                "file": self.file, "line": branch.lineno}
                else:
                    self.data["names"][name] = {
                        "k": "lazy", "file": self.file, "line": branch.lineno, "doc": [],
                        "warn": [{**w, "conditional": False, "params": []} for w in messages]}
        # A __getattr__ that does anything we cannot enumerate makes absence unprovable
        returns = [n for n in ast.walk(node) if isinstance(n, ast.Return) and n.value is not None]
        if returns and not understood:
            self.data["dynamic"] = True
        if any(isinstance(n.value, ast.Call) and (_dotted(n.value.func) or "") == "getattr"
               for n in returns):
            self.data["dynamic"] = True

    def index(self, tree: ast.Module) -> dict:
        names = self.data["names"]
        lazy = None
        for statement in _statements(tree.body):
            if isinstance(statement, ast.Import):
                for alias in statement.names:
                    bound = alias.asname or alias.name.split(".")[0]
                    names[bound] = {"k": "alias", "t": alias.name if alias.asname else bound}
            elif isinstance(statement, ast.ImportFrom):
                module = self.absolute(statement.module, statement.level)
                for alias in statement.names:
                    if alias.name == "*":
                        self.data["stars"].append(module)
                    else:
                        names[alias.asname or alias.name] = {"k": "alias", "t": f"{module}.{alias.name}"}
            elif isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if statement.name == "__getattr__":
                    lazy = statement
                else:
                    names[statement.name] = self.function(statement, names, names.get(statement.name), False)
            elif isinstance(statement, ast.ClassDef):
                names[statement.name] = self.klass(statement, names)
            elif isinstance(statement, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
                targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
                value = statement.value
                for target in targets:
                    if not isinstance(target, ast.Name):
                        continue
                    if target.id == "__all__":
                        values = _constant_names(value)
                        if values is not None:
                            self.data["all"] = sorted(set(self.data["all"] or []) | set(values))
                        continue
                    constants = _constant_names(value)
                    if constants is not None:
                        self.constants[target.id] = constants
                    source = _dotted(value) if value is not None else None
                    head = source.partition(".")[0] if source else None
                    if head in names and names[head]["k"] != "attr":
                        base = names[head]["t"] if names[head]["k"] == "alias" else f"{self.name}.{head}"
                        names[target.id] = {"k": "alias", "t": base + source[len(head):]}
                    else:
                        names[target.id] = {
                            "k": "attr", "file": self.file, "line": statement.lineno,
                            "type": self.annotation(getattr(statement, "annotation", None), names)}
        if lazy is not None:
            self.lazy_exports(lazy)
        return self.data


def _statements(body):
    """Module or class statements, including those inside if/try/with blocks."""
    for statement in body:
        if isinstance(statement, ast.If):
            # the TYPE_CHECKING branch goes first so runtime definitions win
            yield from _statements(statement.body)
            yield from _statements(statement.orelse)
        elif isinstance(statement, ast.Try):
            for handler in statement.handlers:
                yield from _statements(handler.body)
            yield from _statements([*statement.body, *statement.orelse, *statement.finalbody])
        elif isinstance(statement, ast.With):
            yield from _statements(statement.body)
        else:
            yield statement


def _constant_names(node) -> dict | None:
    """{name: message} for a literal list, set, tuple or dict of strings."""
    if isinstance(node, ast.Call) and len(node.args) == 1:
        node = node.args[0]
    if isinstance(node, ast.Dict):
        pairs = [(k, _message(v)) for k, v in zip(node.keys, node.values)]
    elif isinstance(node, (ast.List, ast.Set, ast.Tuple)):
        pairs = [(k, "") for k in node.elts]
    else:
        return None
    if not all(isinstance(k, ast.Constant) and isinstance(k.value, str) for k, _ in pairs):
        return None
    return {k.value: text for k, text in pairs}


def build_index(folder: str) -> dict:
    modules, roots, stubs, compiled = {}, [], {}, []
    files = []
    for current, directories, names in os.walk(folder):
        directories[:] = sorted(d for d in directories if d not in TEST_PARTS)
        for name in sorted(names):
            relative = os.path.relpath(os.path.join(current, name), folder).replace(os.sep, "/")
            files.append(relative)
    packages = {f.rsplit("/", 1)[0] for f in files if f.endswith(("/__init__.py", "/__init__.pyi"))}
    for relative in files:
        path = PurePosixPath(relative)
        parts = [*path.parts[:-1], path.name.split(".")[0]]
        is_package = parts[-1] == "__init__"
        if is_package:
            parts = parts[:-1]
        name = ".".join(parts)
        if path.suffix in (".so", ".pyd"):
            compiled.append(name)
            continue
        try:
            with open(os.path.join(folder, relative), "rb") as handle:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    tree = ast.parse(handle.read())
            data = _Module(name, is_package, relative).index(tree)
        except (SyntaxError, ValueError, RecursionError):
            data = {"names": {}, "stars": [], "all": None, "file": relative,
                    "dynamic": True, "compiled": False}
        (stubs if path.suffix == ".pyi" else modules)[name] = data
    for name, stub in stubs.items():
        module = modules.get(name)
        if module is None:
            modules[name] = stub
            continue
        for key, entry in stub["names"].items():  # stubs fill gaps and add return types
            present = module["names"].get(key)
            if present is not None and present["k"] == "alias" and entry["k"] != "alias":
                present["stub"] = entry
            elif present is None or present["k"] == "attr":
                module["names"][key] = entry
            elif present["k"] == "class" and entry["k"] == "class":
                for member, value in entry["members"].items():
                    present["members"].setdefault(member, value)
    for name in compiled:
        modules.setdefault(name, {"names": {}, "stars": [], "all": None, "file": name,
                                  "dynamic": True, "compiled": True})
    for name in list(modules):  # namespace packages have no __init__
        parts = name.split(".")
        for length in range(1, len(parts)):
            modules.setdefault(".".join(parts[:length]), {
                "names": {}, "stars": [], "all": None, "file": "", "dynamic": False,
                "compiled": False, "namespace": True})
    for name in sorted(modules, key=lambda n: n.count(".")):
        if name.startswith("_") or modules[name].get("namespace"):
            continue
        if not any(name.startswith(root + ".") for root in roots):
            roots.append(name)
    return {"roots": sorted(roots), "modules": modules, "directories": sorted(packages)}


def load_index(package: str, version: str) -> dict:
    index = cache.get("index", INDEX_VERSION, package, version)
    if index is None:
        wheel = choose_wheel(pypi_json(package, version), package, version)
        data = net.fetch(wheel["url"], limit=MAX_WHEEL_BYTES)
        with tempfile.TemporaryDirectory() as folder:
            extract_wheel(data, folder)
            index = build_index(folder)
        cache.put("index", index, INDEX_VERSION, package, version)
    return index


# ---------------------------------------------------------------- resolution
class Api:
    """Resolve dotted names in one index."""

    def __init__(self, index: dict):
        self.modules = index["modules"]
        self.roots = index["roots"]
        self._cache = {}
        self._public = None
        self._by_member = None

    def resolve(self, path: str, seen: frozenset = frozenset()):
        """Returns {"entry", "path" (canonical), "dynamic"}; entry None if not found."""
        if path in self._cache:
            return self._cache[path]
        if path in seen or len(seen) > MAX_DEPTH:
            return {"entry": None, "path": path, "dynamic": True}
        result = self._resolve(path, seen | {path})
        if not seen:
            self._cache[path] = result
        return result

    def _resolve(self, path, seen):
        missing = {"entry": None, "path": path, "dynamic": False}
        parts = path.split(".")
        current = None
        for length in range(1, len(parts) + 1):  # shortest module prefix that exists
            if ".".join(parts[:length]) in self.modules:
                current = ".".join(parts[:length])
                break
        if current is None:
            return missing
        rest = parts[length:]
        node = {"entry": {"k": "module"}, "path": current, "dynamic": False}
        for part in rest:
            kind = node["entry"]["k"]
            if kind == "module":
                node = self._member_of_module(node["path"], part, seen)
            elif kind == "class":
                node = self.member(node["path"], part, seen)
            else:
                return {"entry": None, "path": path, "dynamic": True}
            if node["entry"] is None:
                return {**node, "path": path}
        return node

    def _member_of_module(self, module, name, seen):
        data = self.modules[module]
        child = f"{module}.{name}"
        entry = data["names"].get(name)
        if entry is not None:
            if entry["k"] != "alias":
                return {"entry": entry, "path": child, "dynamic": False}
            target = entry["t"]
            if target == child or target in self.modules:
                if target in self.modules:
                    return {"entry": {"k": "module"}, "path": target, "dynamic": False}
            elif target.split(".")[0] not in self.modules:
                return {"entry": {"k": "external"}, "path": target, "dynamic": True}
            else:
                found = self.resolve(target, seen)
                if found["entry"] is not None:
                    return found
                if "stub" in entry:
                    return {"entry": entry["stub"], "path": child, "dynamic": False}
                # The module imports this name, so it exists even though we cannot see its
                # definition (compiled code or computed exports). Never call that "removed".
                return {"entry": {"k": "external"}, "path": target, "dynamic": True}
        if child in self.modules:
            return {"entry": {"k": "module"}, "path": child, "dynamic": False}
        for star in data["stars"]:
            if star in self.modules and not name.startswith("_") and f"*{star}.{name}" not in seen:
                exported = self.modules[star]["all"]
                if exported is not None and name not in exported:
                    continue
                found = self._member_of_module(star, name, seen | {f"*{star}.{name}"})
                if found["entry"] is not None:
                    return found
        external_star = any(star not in self.modules for star in data["stars"])
        return {"entry": None, "path": child,
                "dynamic": data["dynamic"] or data["compiled"] or external_star}

    def member(self, class_path, name, seen=frozenset()):
        """Look up a class member along its bases."""
        queue, visited, dynamic, getattr_ = [class_path], set(), False, False
        while queue:
            current = queue.pop(0)
            if current in visited or current == "object":
                continue
            visited.add(current)
            found = self.resolve(current, seen)
            entry = found["entry"]
            if not entry or entry["k"] != "class":
                dynamic = True
                continue
            if name in entry["members"]:
                return {"entry": entry["members"][name], "path": f"{found['path']}.{name}",
                        "dynamic": False, "owner": found["path"]}
            # __getattr__ on a class cannot hide the removal of a method that was
            # defined statically, so it is reported separately from `dynamic`
            getattr_ = getattr_ or "__getattr__" in entry["members"]
            dynamic = dynamic or entry["opaque"]
            queue.extend(entry["bases"])
        return {"entry": None, "path": f"{class_path}.{name}", "dynamic": dynamic,
                "getattr": getattr_}

    def public_names(self) -> dict:
        """canonical class/function path -> shortest public path (each module visited once)."""
        if self._public is None:
            self._public, queue, visited = {}, list(self.roots), set()
            while queue:
                module = queue.pop(0)
                if module in visited or module not in self.modules:
                    continue
                visited.add(module)
                data = self.modules[module]
                names = set(data["names"])
                for star in data["stars"]:
                    names |= set(self.modules.get(star, {}).get("names", {}))
                for name in sorted(names):
                    if name.startswith("_") or name in ("test", "tests", "testing"):
                        continue
                    found = self._member_of_module(module, name, frozenset())
                    if found["entry"] is None:
                        continue
                    if found["entry"]["k"] == "module":
                        if found["path"].startswith(module + "."):
                            queue.append(found["path"])
                    else:
                        self._public.setdefault(found["path"], f"{module}.{name}")
                prefix = module + "."
                queue.extend(sorted(m for m in self.modules if m.startswith(prefix)
                                    and "." not in m[len(prefix):] and not m[len(prefix):].startswith("_")))
        return self._public

    def public_path(self, canonical: str) -> str:
        return self.public_names().get(canonical, canonical)

    def classes_with(self, member: str) -> list[str]:
        """Public classes that define `member` themselves or inherit it."""
        if self._by_member is None:
            self._by_member = {}
        if member not in self._by_member:
            found = set()
            for canonical, public in self.public_names().items():
                entry = self.resolve(canonical)["entry"]
                if entry and entry["k"] == "class" and self.member(canonical, member)["entry"]:
                    found.add(public)
            self._by_member[member] = sorted(found)
        return self._by_member[member]
