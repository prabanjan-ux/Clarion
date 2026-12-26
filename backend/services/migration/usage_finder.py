"""Find Python package API usages and their migration status using ast."""
import ast
import os
import warnings

SKIP = {".git", "venv", ".venv", "env", "node_modules", "__pycache__", "site-packages", "build", "dist"}


def _dotted(node, imports: dict) -> str | None:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name) or node.id not in imports:
        return None
    return ".".join([imports[node.id], *reversed(parts)])


def _relevant(change: dict, call: ast.Call | None) -> str | None:
    """Returns a confidence level, or None if this use is not affected."""
    param, kind = change["param"], change["kind"].lower()
    if param is None:
        return "high"
    if call is None:
        return "possible"
    keywords = {keyword.arg for keyword in call.keywords}
    unpacked = None in keywords or any(isinstance(arg, ast.Starred) for arg in call.args)
    position = change["position"]
    passed_positionally = position is not None and len(call.args) > position
    if "removed" in kind:
        if param in keywords or passed_positionally:
            return "high"
    elif "moved" in kind or "relocated" in kind:
        if passed_positionally:
            return "high"
    elif "required" in kind:
        if param not in keywords and not passed_positionally:
            return "high" if not unpacked else "possible"
    elif "default" in kind:
        if param not in keywords and not passed_positionally:
            return "possible"
    elif param in keywords or passed_positionally:
        return "possible"
    return "possible" if unpacked else None


def _status(kind: str) -> str:
    normalized = kind.lower()
    if "deprecat" in normalized:
        return "deprecated"
    if "renam" in normalized:
        return "renamed"
    if any(term in normalized for term in ("parameter", "signature", "argument")):
        return "signature_changed"
    if "remov" in normalized:
        return "removed"
    if "relocat" in normalized or "moved" in normalized:
        return "relocated"
    if any(term in normalized for term in ("behavior", "default", "return value")):
        return "behavior_changed"
    return "unverified"


def _variable_types(tree: ast.AST, imports: dict) -> dict[str, str]:
    """Infer simple local class types from annotations and constructor calls."""
    inferred = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            class_path = _dotted(node.annotation, imports)
            if class_path:
                inferred[node.target.id] = class_path
        elif isinstance(node, (ast.Assign, ast.NamedExpr)):
            value = node.value
            if not isinstance(value, ast.Call):
                continue
            class_path = _dotted(value.func, imports)
            if not class_path:
                continue
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                if isinstance(target, ast.Name):
                    inferred[target.id] = class_path
    return inferred


def _context(lines: list[str], line: int, end_line: int) -> str:
    start = max(0, line - 3)
    end = min(len(lines), end_line + 2, start + 15)
    return "\n".join(lines[start:end]).strip()[:1200]


def _scan(tree: ast.AST, source: str, by_name: dict, roots: set, old_api_names: set, new_api_names: set):
    imports, import_refs = {}, []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split(".")[0]
                if root in roots:
                    imports[alias.asname or root] = alias.name if alias.asname else root
                    import_refs.append((node.lineno, node.col_offset, alias.name, None, "high"))
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module.split(".")[0] not in roots:
                continue
            for alias in node.names:
                if alias.name == "*":
                    import_refs.append((node.lineno, node.col_offset, f"{node.module}.*", None, "possible"))
                    continue
                path = f"{node.module}.{alias.name}"
                imports[alias.asname or alias.name] = path
                import_refs.append((node.lineno, node.col_offset, path, None, "high"))

    variable_types = _variable_types(tree, imports)
    calls = {
        id(node.func): node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
    }
    parents = {
        id(child): node
        for node in ast.walk(tree)
        for child in ast.iter_child_nodes(node)
    }
    lines = source.splitlines()
    candidates = {}

    for line, column, path, call, confidence in import_refs:
        candidates[(line, column, path)] = (path, call, confidence, None)

    for node in ast.walk(tree):
        if not isinstance(node, (ast.Name, ast.Attribute)):
            continue
        parent = parents.get(id(node))
        if (
            isinstance(parent, ast.Attribute)
            and parent.value is node
            and _dotted(parent, imports) is not None
        ):
            continue
        path = _dotted(node, imports)
        if path is None and isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            owner = variable_types.get(node.value.id)
            if owner:
                path = f"{owner}.{node.attr}"
        if path and path.split(".")[0] in roots and (path in old_api_names or path in by_name):
            candidates[(node.lineno, node.col_offset, path)] = (
                path, calls.get(id(node)), "high", node
            )

    for node in ast.walk(tree):
        if not isinstance(node, ast.Attribute) or not isinstance(node.value, ast.Name):
            continue
        owner = variable_types.get(node.value.id)
        if not owner:
            continue
        path = f"{owner}.{node.attr}"
        if path in by_name:
            candidates[(node.lineno, node.col_offset, path)] = (
                path, calls.get(id(node)), "possible", node
            )

    findings = []
    for (line, column, path), (_, call, confidence, source_node) in candidates.items():
        location_node = call or source_node
        end_line = getattr(location_node, "end_lineno", line)
        code = (
            ast.get_source_segment(source, location_node)
            if location_node is not None
            else None
        )
        if not code:
            code = lines[line - 1].strip() if 0 < line <= len(lines) else ""
        context = _context(lines, line, end_line)
        changes = by_name.get(path, [])
        relevant = []
        for change in changes:
            level = _relevant(change, call)
            if level:
                relevant.append((change, level))
        if relevant:
            for change, level in relevant:
                findings.append({
                    "line": line,
                    "end_line": end_line,
                    "column": column,
                    "code": code[:1200],
                    "context": context,
                    "symbol": change["path"],
                    "change": change["kind"],
                    "parameter": change["param"],
                    "status": _status(change["kind"]),
                    "confidence": "possible" if confidence == "possible" or level == "possible" else "high",
                })
        elif path in old_api_names and path in new_api_names:
            findings.append({
                "line": line,
                "end_line": end_line,
                "column": column,
                "code": code[:1200],
                "context": context,
                "symbol": path,
                "change": "No incompatible change detected in the API comparison.",
                "parameter": None,
                "status": "supported",
                "confidence": "high",
            })
        else:
            findings.append({
                "line": line,
                "end_line": end_line,
                "column": column,
                "code": code[:1200],
                "context": context,
                "symbol": path,
                "change": "The API could not be verified in both package versions.",
                "parameter": None,
                "status": "unverified",
                "confidence": "unverified",
            })

    return findings


def find_usages(repo_path: str, diff: dict) -> dict:
    by_name = {}
    roots = set(diff.get("import_names", []))
    for change in diff.get("changes", []):
        for name in change.get("names", [change["path"]]):
            by_name.setdefault(name, []).append(change)
    old_api_names = set(diff.get("old_api_names", []))
    new_api_names = set(diff.get("new_api_names", []))
    findings, skipped, scanned = [], [], 0

    for folder, dirs, files in os.walk(repo_path):
        dirs[:] = [directory for directory in dirs if directory not in SKIP]
        for file in files:
            full = os.path.join(folder, file)
            if not file.endswith((".py", ".pyi")) or os.path.islink(full):
                continue
            relative = os.path.relpath(full, repo_path)
            try:
                with open(full, encoding="utf-8-sig") as handle:
                    source = handle.read()
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    tree = ast.parse(source)
            except (SyntaxError, ValueError, OSError, RecursionError, UnicodeError):
                skipped.append(relative)
                continue
            scanned += 1
            findings.extend(
                {"file": relative, **finding}
                for finding in _scan(
                    tree, source, by_name, roots, old_api_names, new_api_names
                )
            )

    unique = {}
    for finding in findings:
        key = (
            finding["file"], finding["line"], finding["column"], finding["symbol"],
            finding["status"], finding["parameter"],
        )
        unique[key] = finding
    findings = sorted(unique.values(), key=lambda finding: (finding["file"], finding["line"], finding["column"], finding["symbol"]))
    return {
        "findings": findings,
        "files_scanned": scanned,
        "files_skipped": skipped,
        "total_usages": len(findings),
    }
