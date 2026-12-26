"""Download two versions of a PyPI package and compare their APIs (never runs package code)."""
import io
import json
import logging
import os
import tempfile
import time
import urllib.request
from urllib.error import HTTPError, URLError
import zipfile
from functools import lru_cache
from pathlib import PurePosixPath

import griffe

MAX_WHEEL_BYTES = 50 * 1024 * 1024
MAX_EXTRACTED_BYTES = 4 * MAX_WHEEL_BYTES
MAX_WHEEL_FILES = 10000
logging.getLogger("griffe").setLevel(logging.CRITICAL)


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": "Clarion"})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                data = response.read(MAX_WHEEL_BYTES + 1)
            break
        except HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == 1:
                raise
            time.sleep(0.25)
        except URLError:
            if attempt == 1:
                raise
            time.sleep(0.25)
    if len(data) > MAX_WHEEL_BYTES:
        raise ValueError("Download is larger than 50 MB.")
    return data


@lru_cache(maxsize=128)
def package_info(package: str, version: str) -> dict:
    try:
        return json.loads(fetch(f"https://pypi.org/pypi/{package}/{version}/json"))
    except HTTPError as error:
        if error.code == 404:
            raise ValueError(f"{package} {version} was not found on PyPI.") from error
        raise


def _download(package: str, version: str, folder: str) -> list[str]:
    """Extracts the wheel into folder and returns its top-level import names."""
    wheels = [file for file in package_info(package, version)["urls"] if file["filename"].endswith(".whl")]
    if not wheels:
        raise ValueError(f"{package} {version} has no wheel on PyPI.")
    wheels.sort(key=lambda file: not file["filename"].endswith("none-any.whl"))
    with zipfile.ZipFile(io.BytesIO(fetch(wheels[0]["url"]))) as wheel:
        members = wheel.infolist()
        if len(members) > MAX_WHEEL_FILES:
            raise ValueError("Wheel contains too many files.")
        if sum(info.file_size for info in members) > MAX_EXTRACTED_BYTES:
            raise ValueError("Wheel is too large to extract.")
        names = set()
        for info in members:
            path = PurePosixPath(info.filename)
            if (
                path.is_absolute()
                or "\\" in info.filename
                or any(":" in part for part in path.parts)
                or ".." in path.parts
            ):
                raise ValueError("Wheel contains an unsafe file path.")
            if not path.parts or not path.parts[-1].endswith((".py", ".pyi")):
                continue
            target = os.path.abspath(os.path.join(folder, *path.parts))
            if os.path.commonpath((os.path.abspath(folder), target)) != os.path.abspath(folder):
                raise ValueError("Wheel contains an unsafe file path.")
            top = path.parts[0]
            if top.endswith((".dist-info", ".data")):
                continue
            if len(path.parts) > 1:
                names.add(top)
            else:
                names.add(path.name.rsplit(".", 1)[0])
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with wheel.open(info) as source, open(target, "wb") as destination:
                destination.write(source.read(MAX_EXTRACTED_BYTES + 1))
    return sorted(name for name in names if not name.startswith("_"))


def _public(path: str) -> bool:
    return not any(part.startswith("_") and not part.startswith("__") for part in path.split("."))


def _walk(obj):
    for member in obj.members.values():
        yield member
        if not member.is_alias and (member.is_module or member.is_class):
            yield from _walk(member)


def _with_aliases(paths: set[str], aliases: dict[str, str]) -> set[str]:
    names = set(paths)
    changed = True
    while changed:
        changed = False
        for alias, target in aliases.items():
            for name in tuple(names):
                if name == target or name.startswith(target + "."):
                    alias_name = alias + name[len(target):]
                    if alias_name not in names:
                        names.add(alias_name)
                        changed = True
    return names


@lru_cache(maxsize=32)
def compare(package: str, old: str, new: str) -> dict:
    with tempfile.TemporaryDirectory() as old_folder, tempfile.TemporaryDirectory() as new_folder:
        old_names = _download(package, old, old_folder)
        new_names = _download(package, new, new_folder)
        changes, old_aliases, new_aliases = [], {}, {}
        old_api_names, new_api_names = set(old_names), set(new_names)

        for root in old_names:
            if root not in new_names:
                changes.append({"path": root, "kind": "Module was removed", "param": None, "position": None})
                continue
            before = griffe.load(root, search_paths=[old_folder], allow_inspection=False)
            after = griffe.load(root, search_paths=[new_folder], allow_inspection=False)

            new_paths = {member.path for member in _walk(after)}
            for member in _walk(before):
                if member.is_alias:
                    old_aliases[member.path] = member.target_path
                if _public(member.path):
                    old_api_names.add(member.path)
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
            for member in _walk(after):
                if _public(member.path):
                    new_api_names.add(member.path)
                if member.is_alias:
                    new_aliases[member.path] = member.target_path

    # Every public name a change can be imported under
    for change in changes:
        names = {change["path"]}
        change["names"] = sorted(_with_aliases(names, old_aliases))

    unique = {(change["path"], change["kind"], change["param"]): change for change in changes}
    return {
        "import_names": old_names,
        "changes": list(unique.values()),
        "old_api_names": sorted(_with_aliases(old_api_names, old_aliases)),
        "new_api_names": sorted(_with_aliases(new_api_names, new_aliases)),
    }
