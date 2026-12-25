"""Find the lines in a cloned repository affected by API changes, using ast."""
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
    elif "moved" in kind:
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


def _scan(tree: ast.AST, by_name: dict, methods: dict, roots: set):
    imports, uses_package = {}, False
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] in roots:
                    uses_package = True
                    imports[alias.asname or alias.name.split(".")[0]] = alias.name if alias.asname else alias.name.split(".")[0]
                    for change in by_name.get(alias.name, []):
                        yield node.lineno, change, "high"
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module \
                and node.module.split(".")[0] in roots:
            uses_package = True
            for alias in node.names:
                full = f"{node.module}.{alias.name}"
                imports[alias.asname or alias.name] = full
                for change in by_name.get(full, []):
                    if change["param"] is None:
                        yield node.lineno, change, "high"

    if not uses_package:
        return
    calls = {id(node.func): node for node in ast.walk(tree) if isinstance(node, ast.Call)}
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Name, ast.Attribute)):
            continue
        path = _dotted(node, imports)
        call = calls.get(id(node))
        if path in by_name:
            for change in by_name[path]:
                confidence = _relevant(change, call)
                if confidence:
                    yield node.lineno, change, confidence
        elif path is None and isinstance(node, ast.Attribute):
            # e.g. app.config.from_json(): the object's type is unknown
            for change in methods.get(node.attr, []):
                if _relevant(change, call):
                    yield node.lineno, change, "possible"


def find_usages(repo_path: str, diff: dict) -> dict:
    by_name, methods = {}, {}
    for change in diff["changes"]:
        for name in change["names"]:
            by_name.setdefault(name, []).append(change)
        parts = change["path"].split(".")
        if len(parts) > 2 and parts[-2][:1].isupper() and not parts[-1].startswith("__"):
            methods.setdefault(parts[-1], []).append(change)

    findings, skipped, scanned = [], [], 0
    for folder, dirs, files in os.walk(repo_path):
        dirs[:] = [directory for directory in dirs if directory not in SKIP]
        for file in files:
            full = os.path.join(folder, file)
            if not file.endswith(".py") or os.path.islink(full):
                continue
            relative = os.path.relpath(full, repo_path)
            try:
                with open(full, encoding="utf-8-sig") as handle:
                    source = handle.read()
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    tree = ast.parse(source)
            except (SyntaxError, ValueError, OSError, RecursionError):
                skipped.append(relative)
                continue
            scanned += 1
            lines, seen = source.split("\n"), set()
            for line, change, confidence in _scan(tree, by_name, methods, set(diff["import_names"])):
                key = (line, change["path"].split(".")[-1], change["kind"], change["param"])
                if key not in seen:
                    seen.add(key)
                    findings.append({"file": relative, "line": line, "code": lines[line - 1].strip()[:200],
                                     "symbol": change["path"], "change": change["kind"],
                                     "parameter": change["param"], "confidence": confidence})
    findings.sort(key=lambda finding: (finding["file"], finding["line"]))
    return {"findings": findings, "files_scanned": scanned, "files_skipped": skipped}
