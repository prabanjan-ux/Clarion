"""Find every use of a package in every Python file of a repository (static only)."""
import ast
import os
import sys
import warnings

from services.migration.classifier import compare_call, deprecations
from services.migration.type_resolver import (
    Inst, Local, Other, Ref, SelfRef, argument_type, merge, return_value, signatures,
)

SKIP = {".git", "venv", ".venv", "env", "node_modules", "__pycache__", "site-packages",
        "build", "dist"}
MAX_FILE_BYTES = 2 * 1024 * 1024
BUILTIN_CALLS = {"list", "dict", "set", "tuple", "str", "int", "float", "bool", "bytes",
                 "len", "range", "sorted", "open", "frozenset", "sum", "print", "repr"}
STDLIB = set(sys.stdlib_module_names)


class Project:
    """The repository: its files and the package names its modules re-export."""

    def __init__(self, root: str, import_names):
        self.root = root
        self.import_names = tuple(import_names)
        self.files, self.skipped = {}, []
        for folder, directories, names in os.walk(root):
            directories[:] = sorted(d for d in directories if d not in SKIP
                                    and not os.path.islink(os.path.join(folder, d)))
            for name in sorted(names):
                full = os.path.join(folder, name)
                if not name.endswith((".py", ".pyi")) or os.path.islink(full):
                    continue
                relative = os.path.relpath(full, root).replace(os.sep, "/")
                try:
                    if os.path.getsize(full) > MAX_FILE_BYTES:
                        raise ValueError
                    with open(full, "rb") as handle:
                        self.files[relative] = handle.read().decode("utf-8-sig")
                except (OSError, ValueError, UnicodeError):
                    self.skipped.append(relative)
        self.trees = {}
        for relative, source in self.files.items():
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    self.trees[relative] = ast.parse(source)
            except (SyntaxError, ValueError, RecursionError):
                pass
        self.modules = {}  # dotted local module name -> file
        for relative in self.files:
            parts = relative.rsplit(".", 1)[0].split("/")
            if parts[-1] == "__init__":
                parts = parts[:-1]
            if parts:
                self.modules.setdefault(".".join(parts), relative)
                if parts[0] in ("src", "backend", "lib") and len(parts) > 1:
                    self.modules.setdefault(".".join(parts[1:]), relative)
        self.exports = {}
        for _ in range(3):  # follow re-export chains
            for relative, tree in self.trees.items():
                bound = {}
                for node in tree.body:
                    if isinstance(node, (ast.Import, ast.ImportFrom)):
                        bound.update(self.bindings(relative, node))
                self.exports[relative] = {k: v for k, v in bound.items() if isinstance(v, Ref)}
        self.uses_package = any(
            isinstance(value, Ref)
            for tree in self.trees.values() for node in ast.walk(tree)
            if isinstance(node, (ast.Import, ast.ImportFrom))
            for value in self.bindings("", node).values())

    def is_target(self, module: str) -> bool:
        return any(module == n or module.startswith(n + ".") for n in self.import_names)

    def shadowed(self, relative: str, module: str) -> bool:
        head = module.split(".")[0]
        folder = relative.rpartition("/")[0]
        for base in {"", folder + "/" if folder else ""}:
            for candidate in (f"{base}{head}.py", f"{base}{head}/__init__.py"):
                if candidate != relative and candidate in self.files:
                    return True
        return False

    def local_file(self, relative: str, module: str, level: int) -> str | None:
        if level:
            parts = relative.split("/")[:-level]
            module = ".".join([*parts, *([module] if module else [])])
            return self.modules.get(module)
        folder = relative.rpartition("/")[0].replace("/", ".")
        return (self.modules.get(f"{folder}.{module}") if folder else None) or self.modules.get(module)

    def bindings(self, relative: str, node) -> dict:
        """name -> value for one import statement."""
        bound = {}
        if isinstance(node, ast.Import):
            for alias in node.names:
                name = alias.asname or alias.name.split(".")[0]
                if self.shadowed(relative, alias.name):
                    bound[name] = Other("local module")
                elif self.is_target(alias.name):
                    bound[name] = Ref(alias.name if alias.asname else alias.name.split(".")[0])
                elif not alias.asname and any(n.startswith(alias.name + ".") for n in self.import_names):
                    bound[name] = Ref(name)
                else:
                    bound[name] = Other("module")
            return bound
        module = node.module or ""
        local = None
        if node.level or self.shadowed(relative, module) or not self.is_target(module):
            local = self.local_file(relative, module, node.level)
        for alias in node.names:
            if alias.name == "*":
                if local:
                    bound.update(self.exports.get(local, {}))
                continue
            name = alias.asname or alias.name
            full = f"{module}.{alias.name}" if module else alias.name
            if local:
                value = self.exports.get(local, {}).get(alias.name)
                bound[name] = value if value else None
            elif not node.level and self.shadowed(relative, module):
                bound[name] = Other("local module")
            elif not node.level and (self.is_target(module) or self.is_target(full)):
                bound[name] = Ref(full)
            else:
                submodule = self.local_file(relative, f"{module}.{alias.name}".strip("."), node.level)
                external = not node.level and module.split(".")[0] not in self.modules
                bound[name] = Other("module") if external and not submodule else None
        return bound


class Walker:
    """Walk one file in scope order, tracking what each name refers to."""

    def __init__(self, project: Project, relative: str, old_api, new_api, changed_cache: dict):
        self.project, self.file = project, relative
        self.old, self.new = old_api, new_api
        self.changed_cache = changed_cache
        self.source = project.files[relative]
        self.raw_lines = self.source.encode("utf-8").splitlines(keepends=True)
        self.lines = self.source.splitlines()
        self.usages = {}
        self.deferred = []
        self.classes = {}  # local class key -> {"bases": [...], "attrs": {}, "members": set()}
        self.record = True
        self.scope_name = "<module>"

    # -------------------------------------------------------- recording
    def segment(self, node) -> str:
        return ast.get_source_segment(self.source, node) or ""

    def emit(self, node, symbol, kind, resolution, *, call=None, receiver=None,
             candidates=(), env=None, name_end=None):
        if not self.record:
            return
        location = call or node
        line, end_line = location.lineno, getattr(location, "end_lineno", location.lineno)
        anchor = name_end or node
        key = (getattr(anchor, "end_lineno", line), getattr(anchor, "end_col_offset", 0), symbol)
        args, keywords, star, kwstar = [], {}, False, False
        if call is not None:
            for argument in call.args:
                if isinstance(argument, ast.Starred):
                    star = True
                    continue
                args.append({"code": self.segment(argument)[:200],
                             "type": argument_type(argument, self.peek(argument, env))})
            for keyword in call.keywords:
                if keyword.arg is None:
                    kwstar = True
                    continue
                keywords[keyword.arg] = {"code": self.segment(keyword.value)[:200],
                                         "type": argument_type(keyword.value, self.peek(keyword.value, env))}
        first = max(0, line - 3)
        self.usages[key] = {
            "file": self.file, "line": line, "end_line": end_line,
            "column": location.col_offset, "end_column": location.end_col_offset,
            "symbol": symbol, "name": symbol.rsplit(".", 1)[-1], "kind": kind,
            "code": (self.segment(location) or self.lines[line - 1].strip())[:2000],
            "context": "\n".join(self.lines[first:min(end_line + 2, first + 15)])[:1500],
            "scope": self.scope_name, "resolution": resolution, "receiver_type": receiver,
            "candidates": list(candidates), "is_call": call is not None, "args": args,
            "keywords": keywords, "star_args": star, "star_kwargs": kwstar,
            "parse_fallback": False,
        }

    def peek(self, node, env):
        """Value of an argument without recording it a second time."""
        previous, self.record = self.record, False
        try:
            return self.value(node, env if env is not None else {})
        finally:
            self.record = previous

    # -------------------------------------------------------- expressions
    def lookup(self, name, env):
        while env is not None:
            if name in env:
                return env[name]
            env = env.get("<parent>")
        return Other("builtin") if name in BUILTIN_CALLS else None

    def kind_of(self, path, is_call):
        entry = self.old.resolve(path)["entry"] or self.new.resolve(path)["entry"]
        kind = entry["k"] if entry else None
        if kind == "class":
            return "constructor" if is_call else "class"
        if kind in ("func", "lazy") and is_call:
            parent = self.old.resolve(path.rpartition(".")[0])["entry"]
            return "method" if parent and parent["k"] == "class" else "function"
        if entry is None:
            return "function" if is_call else "attribute"
        return "attribute"

    def changed_members(self, name):
        """(path, old entry, new entry) for public classes whose member `name` differs.

        A class that itself vanished is skipped: its construction is what gets reported.
        """
        if name not in self.changed_cache:
            changed = []
            for cls in self.old.classes_with(name):
                after_class = self.new.resolve(cls)["entry"]
                if not after_class or after_class["k"] != "class":
                    continue
                path = f"{cls}.{name}"
                before, after = self.old.resolve(path), self.new.resolve(path)
                old_entry, new_entry = before["entry"], after["entry"]
                if not old_entry or old_entry["k"] != "func":
                    continue
                if new_entry is None:
                    if not after["dynamic"]:
                        changed.append((path, old_entry, None))
                elif new_entry["k"] == "func" and (old_entry["sigs"] != new_entry["sigs"]
                                                   or new_entry["warn"] or new_entry["doc"]):
                    changed.append((path, old_entry, new_entry))
            self.changed_cache[name] = changed
        return self.changed_cache[name]

    def affects(self, candidate, call) -> bool:
        """Could this candidate's change break this particular use?"""
        _, before, after = candidate
        if after is None:
            return True
        keywords = {k.arg: {} for k in call.keywords if k.arg} if call else {}
        if deprecations(after, set(keywords))[0]:
            return True
        if call is None:
            return False
        shape = {"args": [a for a in call.args if not isinstance(a, ast.Starred)],
                 "keywords": keywords,
                 "star_args": any(isinstance(a, ast.Starred) for a in call.args),
                 "star_kwargs": any(k.arg is None for k in call.keywords)}
        return bool(compare_call(before["sigs"], after["sigs"], shape)["breaks"])

    def attribute(self, node, env, call=None, record=True):
        """Value of `x.attr`, recording the usage."""
        inner = node.value
        if isinstance(inner, ast.Attribute):
            base = self.attribute(inner, env, record=False)
        elif isinstance(inner, ast.Name):
            base = self.lookup(inner.id, env)
        else:
            base = self.value(inner, env)
        if isinstance(base, SelfRef):
            info = self.classes[base.cls]
            if node.attr in info["attrs"]:
                return info["attrs"][node.attr]
            if node.attr in info["members"]:
                return Local()
            base = Inst(frozenset(info["bases"])) if info["bases"] else Other("local")
        if isinstance(base, Local) and base.cls:  # `MySubclass.inherited_method()`
            info = self.classes[base.cls]
            if info["bases"] and node.attr not in info["members"]:
                base = Inst(frozenset(info["bases"]), frozenset(info["members"]))
        if isinstance(base, Ref):  # an annotated module-level object, e.g. `request: Request`
            found = self.old.resolve(base.path)
            entry = found["entry"]
            if entry and entry["k"] == "attr" and entry.get("type"):
                typed = return_value(self.old, {"ret": entry["type"]})
                if isinstance(typed, Inst):
                    base = typed
        # `x.columns.tolist()`: the intermediate attribute is itself a usage
        if isinstance(inner, ast.Attribute) and isinstance(base, (Inst, type(None))):
            self.attribute(inner, env)

        if isinstance(base, Ref):
            path = f"{base.path}.{node.attr}"
            found = self.old.resolve(path)
            if not found["entry"]:
                found = self.new.resolve(path)
            module = found["entry"] and found["entry"]["k"] == "module"
            if record and not module:
                self.emit(node, path, self.kind_of(path, call is not None), "exact",
                          call=call, env=env)
            return Ref(path)

        if isinstance(base, Inst):
            if node.attr in base.local_members:
                return Local()
            holders = []
            for cls in sorted(base.classes):
                if self.old.member(cls, node.attr)["entry"] or self.new.member(cls, node.attr)["entry"]:
                    holders.append(cls)
            classes = holders or sorted(base.classes)
            symbols = [f"{self.old.public_path(c)}.{node.attr}" for c in classes]
            if not node.attr.startswith("__") and record:
                kind = "method" if call is not None else "attribute"
                receiver = "|".join(self.old.public_path(c) for c in sorted(base.classes))
                self.emit(node, symbols[0], kind,
                          "ambiguous" if len(symbols) > 1 else "inferred", call=call,
                          receiver=receiver, candidates=symbols if len(symbols) > 1 else (), env=env)
            if len(holders) != 1:
                return None
            member = self.old.member(holders[0], node.attr)
            if not member["entry"]:
                member = self.new.member(holders[0], node.attr)
            entry = member["entry"]
            if entry and entry["k"] == "func":
                if entry.get("property"):
                    return return_value(self.old, entry, holders[0])
                return ("method", entry, holders[0])
            if entry and entry["k"] == "attr":
                value = return_value(self.old, {"ret": entry.get("type")}, holders[0])
                return value
            return None

        if base is None and record and self.project.uses_package and not node.attr.startswith("_"):
            candidates = [c for c in self.changed_members(node.attr) if self.affects(c, call)]
            if candidates:
                candidates = [c[0] for c in candidates]
                unknown = f"{candidates[0].split('.')[0]}.<unknown>.{node.attr}"
                self.emit(node, unknown, "method" if call is not None else "attribute",
                          "ambiguous", call=call, candidates=candidates, env=env)
        return Other("attribute") if isinstance(base, Other) else None

    def call(self, node, env):
        func = node.func
        if isinstance(func, ast.Attribute):
            target = self.attribute(func, env, call=node)
        elif isinstance(func, ast.Name):
            target = self.lookup(func.id, env)
            if isinstance(target, Ref):
                self.emit(func, target.path, self.kind_of(target.path, True), "exact",
                          call=node, env=env)
        else:
            target = self.value(func, env)
        for argument in node.args:
            self.value(argument, env)
        for keyword in node.keywords:
            self.value(keyword.value, env)

        if isinstance(target, tuple):
            return return_value(self.old, target[1], target[2])
        if isinstance(target, Ref):
            entry = self.old.resolve(target.path)["entry"]
            found = self.old.resolve(target.path)
            if not entry:
                found = self.new.resolve(target.path)
                entry = found["entry"]
            if not entry:
                return None
            if entry["k"] == "class":
                return Inst(frozenset({found["path"]}))
            if entry["k"] == "func":
                owner = self.old.resolve(target.path.rpartition(".")[0])
                is_class = owner["entry"] and owner["entry"]["k"] == "class"
                return return_value(self.old, entry, owner["path"] if is_class else None)
            return None
        if isinstance(target, Local):
            if target.cls:
                info = self.classes[target.cls]
                if info["bases"]:
                    return Inst(frozenset(info["bases"]), frozenset(info["members"]))
                return Other("local class")
            return target.returns
        if isinstance(target, Other):
            builtin = isinstance(func, ast.Name) and func.id in BUILTIN_CALLS
            if builtin:
                return Other("builtin")
            root = func
            while isinstance(root, ast.Attribute):
                root = root.value
            if isinstance(root, ast.Name) and root.id in STDLIB:
                return Other("stdlib")
        return None

    def value(self, node, env):
        if node is None:
            return None
        if isinstance(node, ast.Name):
            found = self.lookup(node.id, env)
            if isinstance(found, Ref) and isinstance(node.ctx, ast.Load):
                entry = self.old.resolve(found.path)["entry"]
                if not entry or entry["k"] != "module":
                    self.emit(node, found.path, self.kind_of(found.path, False), "exact", env=env)
            return found
        if isinstance(node, ast.Attribute):
            return self.attribute(node, env)
        if isinstance(node, ast.Call):
            return self.call(node, env)
        if isinstance(node, ast.NamedExpr):
            value = self.value(node.value, env)
            env[node.target.id] = value
            return value
        if isinstance(node, ast.IfExp):
            self.value(node.test, env)
            return merge(self.value(node.body, env), self.value(node.orelse, env))
        if isinstance(node, ast.Await):
            return self.value(node.value, env)
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            inner = {"<parent>": env}
            for generator in node.generators:
                self.value(generator.iter, inner)
                self.bind(generator.target, None, inner)
                for condition in generator.ifs:
                    self.value(condition, inner)
            for part in ("elt", "key", "value"):
                if hasattr(node, part):
                    self.value(getattr(node, part), inner)
            return Other("builtin")
        if isinstance(node, ast.Lambda):
            inner = {"<parent>": env}
            for argument in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]:
                inner[argument.arg] = None
            self.value(node.body, inner)
            return Local()
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.expr):
                self.value(child, env)
        if isinstance(node, (ast.Constant, ast.List, ast.Dict, ast.Set, ast.Tuple, ast.JoinedStr)):
            return Other("literal")
        return None

    def annotation(self, node, env):
        """The instance type an annotation promises."""
        if node is None:
            return None
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            try:
                parsed = ast.parse(node.value, mode="eval").body
            except SyntaxError:
                return None
            ast.copy_location(parsed, node)
            previous, self.record = self.record, False
            try:
                return self.annotation(parsed, env)
            finally:
                self.record = previous
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
            sides = [self.annotation(node.left, env), self.annotation(node.right, env)]
            real = [s for s in sides if s != Other("none")]
            return real[0] if len(real) == 1 else merge(*sides)
        if isinstance(node, ast.Constant) and node.value is None:
            return Other("none")
        if isinstance(node, ast.Subscript):
            outer = self.segment(node.value).split(".")[-1]
            if outer == "Optional":
                return self.annotation(node.slice, env)
            self.value(node.slice, env)
            if outer in ("list", "dict", "set", "tuple", "List", "Dict", "Set", "Tuple"):
                return Other("builtin")
            return self.annotation(node.value, env)
        value = self.value(node, env)
        if isinstance(value, Ref):
            found = self.old.resolve(value.path)
            if found["entry"] and found["entry"]["k"] == "class":
                return Inst(frozenset({found["path"]}))
            return None
        if isinstance(value, Local) and value.cls:
            info = self.classes[value.cls]
            return (Inst(frozenset(info["bases"]), frozenset(info["members"]))
                    if info["bases"] else Other("local class"))
        if isinstance(node, ast.Name) and node.id in BUILTIN_CALLS:
            return Other("builtin")
        return value if isinstance(value, Other) else None

    # -------------------------------------------------------- statements
    def bind(self, target, value, env):
        if isinstance(target, ast.Name):
            env[target.id] = value
        elif isinstance(target, (ast.Tuple, ast.List)):
            for element in target.elts:
                self.bind(element, None, env)
        elif isinstance(target, ast.Starred):
            self.bind(target.value, None, env)
        elif isinstance(target, ast.Attribute):
            owner = self.lookup(target.value.id, env) if isinstance(target.value, ast.Name) else None
            if isinstance(owner, SelfRef):
                attrs = self.classes[owner.cls]["attrs"]
                attrs[target.attr] = merge(attrs[target.attr], value) if target.attr in attrs else value
            elif isinstance(owner, Ref) or (isinstance(owner, Inst) and any(
                    self.old.member(c, target.attr)["entry"]
                    or self.new.member(c, target.attr)["entry"] for c in owner.classes)):
                self.attribute(target, env)
            else:
                self.value(target.value, env)
        else:
            self.value(target, env)

    def branches(self, bodies, env):
        results = []
        for body in bodies:
            branch = dict(env)
            self.block(body, branch)
            results.append(branch)
        for name in {n for r in results for n in r if n != "<parent>"}:
            values = [r.get(name, env.get(name)) for r in results]
            value = values[0]
            for other in values[1:]:
                value = merge(value, other)
            env[name] = value

    def block(self, statements, env):
        for node in statements:
            self.statement(node, env)

    def statement(self, node, env):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            bound = self.project.bindings(self.file, node)
            env.update(bound)
            for alias in node.names:
                name = alias.asname or alias.name.split(".")[0]
                value = bound.get(name)
                if not isinstance(value, Ref):
                    continue
                if isinstance(node, ast.Import):
                    path = alias.name
                elif not node.level and self.project.is_target(node.module or ""):
                    path = f"{node.module}.{alias.name}"
                else:
                    continue  # re-exported by a local wrapper, counted where it is used
                if isinstance(node, ast.ImportFrom) or self.project.is_target(path):
                    self.emit(node, path, "import", "exact", name_end=alias)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for decorator in node.decorator_list:
                self.value(decorator, env)
            arguments = node.args
            for default in [*arguments.defaults, *arguments.kw_defaults]:
                self.value(default, env)
            types = {a.arg: self.annotation(a.annotation, env)
                     for a in [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs]}
            for extra in (arguments.vararg, arguments.kwarg):
                if extra:
                    self.annotation(extra.annotation, env)
                    types[extra.arg] = Other("builtin")
            env[node.name] = Local(returns=self.annotation(node.returns, env))
            self.deferred.append((node, env, types, None, self.scope_name))
        elif isinstance(node, ast.ClassDef):
            self.class_definition(node, env)
        elif isinstance(node, ast.Assign):
            value = self.value(node.value, env)
            for target in node.targets:
                self.bind(target, value, env)
        elif isinstance(node, ast.AnnAssign):
            declared = self.annotation(node.annotation, env)
            value = self.value(node.value, env)
            self.bind(node.target, declared or value, env)
        elif isinstance(node, ast.If):
            self.value(node.test, env)
            self.branches([node.body, node.orelse], env)
        elif isinstance(node, (ast.For, ast.AsyncFor, ast.While)):
            if isinstance(node, ast.While):
                self.value(node.test, env)
            else:
                self.value(node.iter, env)
                self.bind(node.target, None, env)
            self.branches([node.body + node.orelse, []], env)
        elif isinstance(node, ast.Try) or type(node).__name__ == "TryStar":
            self.branches([node.body + node.orelse,
                           *[handler.body for handler in node.handlers]], env)
            for handler in node.handlers:
                self.value(handler.type, env)
            self.block(node.finalbody, env)
        elif isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                value = self.value(item.context_expr, env)
                if item.optional_vars is not None:
                    self.bind(item.optional_vars, value, env)
            self.block(node.body, env)
        elif isinstance(node, ast.Match):
            self.value(node.subject, env)
            self.branches([case.body for case in node.cases] + [[]], env)
        else:
            for child in ast.iter_child_nodes(node):
                if isinstance(child, ast.expr):
                    self.value(child, env)

    def class_definition(self, node, env):
        key = f"{node.name}@{node.lineno}:{node.col_offset}"
        info = {"bases": [], "attrs": {}, "members": {
            s.name for s in node.body if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef))}}
        self.classes[key] = info
        for decorator in node.decorator_list:
            self.value(decorator, env)
        for base in node.bases:
            value = self.value(base, env)
            if isinstance(value, Ref):
                found = self.old.resolve(value.path)
                if found["entry"] and found["entry"]["k"] == "class":
                    info["bases"].append(found["path"])
            elif isinstance(value, Local) and value.cls:
                info["bases"].extend(self.classes[value.cls]["bases"])
        env[node.name] = Local(cls=key)
        class_env = {"<parent>": env}
        methods = [s for s in node.body if isinstance(s, (ast.FunctionDef, ast.AsyncFunctionDef))]
        for statement in node.body:
            if statement not in methods:
                self.statement(statement, class_env)
        # Learn `self.x = ...` before any method body is analysed
        previous, self.record = self.record, False
        saved = len(self.deferred)
        for method in sorted(methods, key=lambda m: m.name != "__init__"):
            self.statement(method, class_env)
        for queued in self.deferred[saved:]:
            self.function_body(queued[0], env, queued[2], key)
        del self.deferred[saved:]
        self.record = previous
        for method in methods:
            self.statement(method, class_env)
            function, _, types, _, _ = self.deferred.pop()
            self.deferred.append((function, env, types, key, node.name))

    def function_body(self, node, env, types, class_key):
        local = {"<parent>": env, **types}
        arguments = [*node.args.posonlyargs, *node.args.args]
        static = any(getattr(d, "id", "") == "staticmethod" for d in node.decorator_list)
        if class_key and arguments and not static and types.get(arguments[0].arg) is None:
            local[arguments[0].arg] = SelfRef(class_key)
        self.block(node.body, local)

    def run(self, tree):
        module_env = {}
        self.block(tree.body, module_env)
        while self.deferred:  # bodies run late, so they see every module-level name
            node, env, types, class_key, scope = self.deferred.pop(0)
            self.scope_name = f"{scope}.{node.name}" if scope != "<module>" else node.name
            self.function_body(node, env, types, class_key)
        return sorted(self.usages.values(), key=lambda u: (u["line"], u["column"]))


def _fallback(project: Project, relative: str) -> list[dict] | None:
    """Tree-sitter pass for files `ast` cannot parse. Everything here is unverified."""
    try:
        from tree_sitter_language_pack import get_parser
        data = project.files[relative].encode("utf-8")
        root = get_parser("python").parse(data).root_node
    except Exception:
        return None
    text = lambda node: data[node.start_byte:node.end_byte].decode("utf-8", "replace")
    aliases, usages, stack = {}, [], [root]
    lines = project.files[relative].splitlines()
    while stack:
        node = stack.pop()
        if node.type in ("import_statement", "import_from_statement"):
            try:
                statement = ast.parse(text(node).strip()).body[0]
                for name, value in project.bindings(relative, statement).items():
                    if isinstance(value, Ref):
                        aliases[name] = value.path
                        usages.append((node, value.path, "import"))
            except (SyntaxError, IndexError):
                pass
            continue
        if node.type in ("attribute", "identifier"):
            parts = text(node).split(".")
            if parts[0] in aliases and (len(parts) > 1 or node.type == "identifier"):
                symbol = ".".join([aliases[parts[0]], *parts[1:]])
                if symbol not in project.import_names:
                    usages.append((node, symbol, "attribute"))
                continue
        stack.extend(reversed(node.children))
    result = []
    for node, symbol, kind in usages:
        line, end = node.start_point[0] + 1, node.end_point[0] + 1
        result.append({
            "file": relative, "line": line, "end_line": end, "column": node.start_point[1],
            "end_column": node.end_point[1], "symbol": symbol, "name": symbol.rsplit(".", 1)[-1],
            "kind": kind, "code": text(node)[:2000],
            "context": "\n".join(lines[max(0, line - 3):end + 2])[:1500], "scope": "<unparsed>",
            "resolution": "ambiguous", "receiver_type": None, "candidates": [], "is_call": False,
            "args": [], "keywords": {}, "star_args": False, "star_kwargs": False,
            "parse_fallback": True})
    return sorted(result, key=lambda u: (u["line"], u["column"]))


def find_usages(repo_path: str, import_names, old_api, new_api) -> dict:
    project = Project(repo_path, import_names)
    usages, skipped, warned = [], list(project.skipped), []
    changed_cache, scanned = {}, 0
    for relative in project.files:
        tree = project.trees.get(relative)
        if tree is not None:
            try:
                usages.extend(Walker(project, relative, old_api, new_api, changed_cache).run(tree))
                scanned += 1
                continue
            except RecursionError:
                pass
        found = _fallback(project, relative)
        if found is None:
            skipped.append(relative)
        else:
            usages.extend(found)
            scanned += 1
            warned.append(relative)
    return {"usages": usages, "files_scanned": scanned, "skipped_files": skipped,
            "fallback_files": warned}
