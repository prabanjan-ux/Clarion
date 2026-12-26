"""Fetch the release notes between two versions from the package's GitHub repository."""
import json
import re
from functools import lru_cache

from packaging.version import InvalidVersion, Version

from services.migration.package_diff import fetch, package_info

FILES = ("CHANGES.rst", "CHANGELOG.md", "CHANGES.md", "CHANGELOG.rst", "HISTORY.md", "HISTORY.rst")
HEADING = re.compile(r"^(?:#{1,3}\s*)?(?:\[|Version\s+|Release\s+)?v?(\d+\.\d+(?:\.\d+)?)\b")


def _release_notes(repo: str, old: str, new: str) -> str:
    """Notes from GitHub Releases, for projects whose changelog file is out of date."""
    notes = []
    try:
        releases = json.loads(fetch(f"https://api.github.com/repos/{repo}/releases?per_page=100"))
    except Exception:
        return ""
    for release in releases:
        try:
            version = Version(release["tag_name"])
        except InvalidVersion:
            continue
        if Version(old) < version <= Version(new):
            notes.append(f"## {release['tag_name']}\n{release.get('body') or ''}")
    return "\n".join(notes)


def _result(url: str, text: str, limit: int, incomplete: bool = False) -> dict:
    return {"url": url, "text": text[:limit], "truncated": len(text) > limit, "incomplete": incomplete}


@lru_cache(maxsize=64)
def fetch_changelog(package: str, old: str, new: str, limit: int = 8000) -> dict:
    info = package_info(package, new)["info"]
    links = " ".join([*(info.get("project_urls") or {}).values(), info.get("home_page") or ""])
    repos = [repo for repo in re.findall(r"github\.com/([\w.-]+/[\w.-]+)", links)
             if not repo.startswith("sponsors/")]

    partial = None
    for repo in dict.fromkeys(repo.removesuffix(".git") for repo in repos):
        for name in FILES:
            url = f"https://raw.githubusercontent.com/{repo}/HEAD/{name}"
            try:
                text = fetch(url).decode("utf-8", "replace")
            except Exception:
                continue
            kept, keep, newest = [], False, None
            for line in text.splitlines():
                match = HEADING.match(line)
                if match:
                    try:
                        version = Version(match.group(1))
                    except InvalidVersion:
                        keep = False
                    else:
                        keep = Version(old) < version <= Version(new)
                        newest = version if newest is None else max(newest, version)
                if keep:
                    kept.append(line)
            if kept:
                if newest >= Version(new):
                    return _result(url, "\n".join(kept), limit)
                partial = partial or (url, "\n".join(kept))

        released = _release_notes(repo, old, new)
        if released:
            return _result(f"https://github.com/{repo}/releases", released, limit)

    if partial:
        return _result(*partial, limit, incomplete=True)
    return {"url": None, "text": "", "truncated": False, "incomplete": False}
