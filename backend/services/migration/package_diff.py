"""Download two versions of a PyPI package and compare their APIs (never runs package code)."""
import io
import json
import logging
import tempfile
import urllib.request
import zipfile

import griffe

MAX_WHEEL_BYTES = 50 * 1024 * 1024
logging.getLogger("griffe").setLevel(logging.CRITICAL)


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Clarion"})
    with urllib.request.urlopen(request, timeout=30) as response:
        data = response.read(MAX_WHEEL_BYTES + 1)
    if len(data) > MAX_WHEEL_BYTES:
        raise ValueError("Download is larger than 50 MB.")
    return data


def package_info(package: str, version: str) -> dict:
    return json.loads(fetch(f"https://pypi.org/pypi/{package}/{version}/json"))


def _download(package: str, version: str, folder: str) -> list[str]:
    """Extracts the wheel into folder and returns its top-level import names."""
    wheels = [file for file in package_info(package, version)["urls"] if file["filename"].endswith(".whl")]
    if not wheels:
        raise ValueError(f"{package} {version} has no wheel on PyPI.")
    wheels.sort(key=lambda file: not file["filename"].endswith("none-any.whl"))
    with zipfile.ZipFile(io.BytesIO(fetch(wheels[0]["url"]))) as wheel:
        if sum(info.file_size for info in wheel.infolist()) > 4 * MAX_WHEEL_BYTES:
            raise ValueError("Wheel is too large to extract.")
        wheel.extractall(folder)
        names = set()
        for path in wheel.namelist():
            top = path.split("/")[0]
            if top.endswith((".dist-info", ".data")):
                continue
            if "/" in path and path.endswith((".py", ".pyi")):
                names.add(top)
            elif "/" not in path and path.endswith(".py"):
                names.add(top[:-3])
    return sorted(name for name in names if not name.startswith("_"))


def _public(path: str) -> bool:
    return not any(part.startswith("_") and not part.startswith("__") for part in path.split("."))


def _walk(obj):
    for member in obj.members.values():
        yield member
        if not member.is_alias and (member.is_module or member.is_class):
            yield from _walk(member)


def compare(package: str, old: str, new: str) -> dict:
    with tempfile.TemporaryDirectory() as old_folder, tempfile.TemporaryDirectory() as new_folder:
        old_names = _download(package, old, old_folder)
        new_names = _download(package, new, new_folder)
        changes, aliases = [], {}

        for root in old_names:
            if root not in new_names:
                changes.append({"path": root, "kind": "Module was removed", "param": None, "position": None})
                continue
            before = griffe.load(root, search_paths=[old_folder], allow_inspection=False)
            after = griffe.load(root, search_paths=[new_folder], allow_inspection=False)

            new_paths = {member.path for member in _walk(after)}
            for member in _walk(before):
                if member.is_alias:
                    aliases[member.path] = member.target_path
                # griffe misses removed re-exports such as `from flask import safe_join`
                if member.path not in new_paths and _public(member.path):
                    internal = not member.is_alias or member.target_path.split(".")[0] == root
                    if internal or member.parent.path == root:
                        changes.append({"path": member.path, "kind": "Public object was removed",
                                        "param": None, "position": None})

            for breakage in griffe.find_breaking_changes(before, after):
                detail = breakage.as_dict()
                path = detail["object_path"]
                if not _public(path):
                    continue
                kind = getattr(detail["kind"], "value", detail["kind"])
                # Dropping `object` or a private base class is not a user-facing break
                if kind == "Base class was removed" and all(
                        str(base) == "object" or str(base).split(".")[-1].startswith("_") for base in detail.get("old_value") or []):
                    continue
                param, position = None, None
                if "parameter" in str(kind).lower():
                    changed_parameter = detail.get("old_value") or detail.get("new_value")
                    param = getattr(changed_parameter, "name", None)
                    signature = before if "removed" in str(kind).lower() else after
                    for part in path.split(".")[1:]:
                        signature = signature.members.get(part)
                        if signature is None:
                            break
                    parameters = getattr(signature, "parameters", None)
                    if param and parameters is not None:
                        order = [item.name for item in parameters if item.name not in ("self", "cls")]
                        position = order.index(param) if param in order else None
                changes.append({"path": path, "kind": str(kind), "param": param, "position": position})

    # Every public name a change can be imported under
    for change in changes:
        names = {change["path"]}
        for _ in range(3):
            for alias, target in aliases.items():
                for known in list(names):
                    if known == target or known.startswith(target + "."):
                        names.add(alias + known[len(target):])
        change["names"] = sorted(names)

    unique = {(change["path"], change["kind"], change["param"]): change for change in changes}
    return {"import_names": old_names, "changes": list(unique.values())}
