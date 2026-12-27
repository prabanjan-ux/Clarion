"""Collect official release evidence for a version range and search it per symbol."""
import json
import logging
import re
import zlib
from urllib.parse import quote, urljoin, urlsplit

from packaging.version import InvalidVersion, Version

from services.migration import cache, net
from services.migration.package_diff import pypi_json

log = logging.getLogger(__name__)
EVIDENCE_VERSION = 3
MAX_RELEASE_PAGES = 10
MAX_FILES = 40
MAX_DOC_BYTES = 5 * 1024 * 1024
MIN_NOTES = 20
LONG_BODY = 600

NOTES_NAME = re.compile(r"(?i)^(change.?log|changes|history|news|what'?s.?new|release.?notes?|"
                        r"migrat\w*|upgrad\w*)([-_.].*)?\.(md|rst|txt)$")
NOTES_FOLDERS = {"whatsnew", "changes", "changelog", "releases", "release", "release_notes",
                 "release-notes", "migration", "migrating"}
FILE_VERSION = re.compile(r"(?<![\d.])v?(\d+\.\d+(?:\.\d+)?)(?![\d])")
HEADING_VERSION = re.compile(r"(?:^|\b(?:version|release|in)\s+|\[)v?(\d+\.\d+(?:\.\d+)?)\b", re.I)
BREAKING = re.compile(r"(?i)backward|breaking|incompatib|behaviou?r|api change|remov|deprecat|"
                      r"expired|\bchanged\b|migrat|upgrad")
NOT_BREAKING = re.compile(r"(?i)bug ?fix|fixed|performance|enhancement|new feature|contributor")


def _version(text) -> Version | None:
    try:
        return Version(text)
    except InvalidVersion:
        return None


def clean_markup(text: str) -> str:
    text = re.sub(r":[\w:]+:`~?([^`<]+?)(?:\s*<[^>]*>)?`", r"`\1`", text)
    return text.replace("``", "`")


def split_sections(text: str) -> list[dict]:
    """[{heading: [parents..., own], body}] for markdown or reStructuredText."""
    lines = text.splitlines()
    headings = []  # (line index, lines used, level, title)
    underline_levels = []
    index = 0
    while index < len(lines):
        line = lines[index]
        markdown = re.match(r"^(#{1,5})\s+(.*)", line)
        following = lines[index + 1] if index + 1 < len(lines) else ""
        if markdown:
            headings.append((index, 1, len(markdown.group(1)), markdown.group(2).strip()))
        elif (line.strip() and not line.startswith((" ", "\t", "..", "- ", "* "))
              and re.fullmatch(r"([=\-~^\"'*+#])\1{2,}\s*", following)
              and len(following.strip()) >= len(line.strip()) - 2):
            mark = following[0]
            if mark not in underline_levels:
                underline_levels.append(mark)
            headings.append((index, 2, underline_levels.index(mark) + 1, line.strip()))
            index += 1
        index += 1
    sections, stack = [], []
    if not headings or headings[0][0] > 0:
        end = headings[0][0] if headings else len(lines)
        sections.append({"heading": [], "body": "\n".join(lines[:end]).strip()})
    for position, (start, used, level, title) in enumerate(headings):
        end = headings[position + 1][0] if position + 1 < len(headings) else len(lines)
        while stack and stack[-1][0] >= level:
            stack.pop()
        stack.append((level, title))
        sections.append({"heading": [t for _, t in stack],
                         "body": "\n".join(lines[start + used:end]).strip()})
    return sections


def document_sections(text: str, url: str, kind: str, file_version, old: Version, new: Version):
    found = []
    for section in split_sections(clean_markup(text)):
        version = file_version
        for title in section["heading"]:
            match = HEADING_VERSION.search(title.strip("*_` "))
            if match and _version(match.group(1)):
                version = _version(match.group(1))
        if version is None or not old < version <= new:
            continue
        if section["body"] or section["heading"]:
            found.append({"type": kind, "url": url, "version": str(version),
                          "heading": " / ".join(section["heading"]),
                          "text": section["body"][:60000]})
    return found


def github_repo(info: dict) -> str | None:
    urls = info.get("project_urls") or {}
    preferred = sorted(urls.items(), key=lambda item: not re.search(
        r"(?i)source|repo|code|home|changelog|release", item[0]))
    for link in [value for _, value in preferred] + [info.get("home_page") or ""]:
        match = re.match(r"https?://(?:www\.)?github\.com/([\w.-]+)/([\w.-]+)", link or "")
        if match and match.group(1).lower() != "sponsors":
            return f"{match.group(1)}/{match.group(2).removesuffix('.git')}"
    return None


def _releases(repo: str, old: Version, new: Version):
    found = []
    for page in range(1, MAX_RELEASE_PAGES + 1):
        batch = json.loads(net.fetch(
            f"https://api.github.com/repos/{repo}/releases?per_page=100&page={page}"))
        older = 0
        for release in batch:
            tag = str(release.get("tag_name", ""))
            match = FILE_VERSION.search(tag)
            version = _version(tag) or (match and _version(match.group(1)))
            if version is None:
                continue
            older += version <= old
            if old < version <= new:
                found.append((version, release.get("body") or "", release.get("html_url")
                              or f"https://github.com/{repo}/releases"))
        if len(batch) < 100 or older == len(batch):
            break
    return found


def _note_files(repo: str, old: Version, new: Version) -> list[tuple[str, object]]:
    tree = json.loads(net.fetch(
        f"https://api.github.com/repos/{repo}/git/trees/HEAD?recursive=1"))
    general, versioned = [], []
    for item in tree.get("tree", []):
        path = item.get("path", "")
        if item.get("type") != "blob" or not path.lower().endswith((".md", ".rst", ".txt")):
            continue
        parts = path.split("/")
        in_docs = parts[0].lower() in ("doc", "docs")
        if not (len(parts) == 1 or in_docs):
            continue
        name = parts[-1]
        folder_match = in_docs and any(p.lower() in NOTES_FOLDERS for p in parts[1:-1])
        match = FILE_VERSION.search(name)
        if folder_match and match:
            version = _version(match.group(1))
            if version and old < version <= new:
                versioned.append((path, version))
        elif NOTES_NAME.match(name) or (folder_match and not match):
            general.append((path, None))
    general.sort(key=lambda item: item[0].count("/"))
    versioned.sort(key=lambda item: item[1], reverse=True)
    return (versioned + general)[:MAX_FILES]


def _inventory(data: bytes, base: str) -> dict:
    """Parse a Sphinx objects.inv into {dotted name: url}."""
    header = data.split(b"\n", 4)
    if len(header) < 5 or b"version 2" not in header[0]:
        return {}
    inflater = zlib.decompressobj()
    body = inflater.decompress(header[4], MAX_DOC_BYTES * 8).decode("utf-8", "replace")
    links = {}
    for line in body.splitlines():
        match = re.match(r"(.+?)\s+py:\w+\s+-?\d+\s+(\S+)\s+.*", line)
        if match:
            name, uri = match.groups()
            url = urljoin(base, uri.replace("$", quote(name)))
            if url.startswith("https://"):
                links[name] = url
    return links


def documentation_hosts(info: dict) -> list[str]:
    urls = [*(info.get("project_urls") or {}).values(), info.get("home_page") or ""]
    return sorted({urlsplit(u).hostname for u in urls
                   if u and u.startswith("https://") and urlsplit(u).hostname})


def _doc_links(info: dict) -> dict:
    urls = info.get("project_urls") or {}
    bases = [u for k, u in urls.items() if re.search(r"(?i)doc|api ref", k)]
    bases += [info.get("docs_url") or "", info.get("home_page") or ""]
    hosts = documentation_hosts(info)
    for base in [b for b in bases if b.startswith("https://")][:2]:
        base = base.rstrip("/") + "/"
        for suffix in ("objects.inv", "en/stable/objects.inv", "en/latest/objects.inv"):
            try:
                data = net.fetch(urljoin(base, suffix), extra_hosts=hosts, limit=MAX_DOC_BYTES)
                links = _inventory(data, urljoin(base, suffix.removesuffix("objects.inv")))
            except Exception:
                continue
            if links:
                return links
    return {}


def released_versions(package: str, old: Version, new: Version) -> list[Version]:
    releases = pypi_json(package).get("releases", {})
    found = []
    for text, files in releases.items():
        version = _version(text)
        if (version and old < version <= new and not version.is_prerelease and files
                and not all(f.get("yanked") for f in files)):
            found.append(version)
    return sorted(found)


def collect(package: str, current: str, target: str) -> dict:
    cached = cache.get("evidence", EVIDENCE_VERSION, package, current, target)
    if cached is not None:
        return cached
    old, new = Version(current), Version(target)
    sections, warnings, complete = [], [], True
    info = pypi_json(package, target)["info"]
    try:
        versions = released_versions(package, old, new)
    except Exception:
        versions, complete = [new], False
        warnings.append("Could not list the releases in this range from PyPI.")
    repo = github_repo(info)
    if not repo:
        warnings.append("PyPI metadata names no GitHub repository, so no release notes were read.")
    else:
        try:
            for version, body, url in _releases(repo, old, new):
                # A body that only links elsewhere is not readable notes
                if (re.search(r"(?m)^\s*[-*+]\s+\S", body)
                        or len(re.sub(r"https?://\S+", "", body).strip()) >= LONG_BODY):
                    sections.extend(document_sections(
                        body, url, "release_notes", version, old, new))
        except Exception as error:
            complete = False
            warnings.append(f"GitHub Releases could not be read: {error}")
        try:
            files = _note_files(repo, old, new)
        except Exception as error:
            complete = False
            warnings.append(f"Repository file list could not be read: {error}")
            files = [(name, None) for name in (
                "CHANGELOG.md", "CHANGES.rst", "CHANGES.md", "CHANGELOG.rst", "HISTORY.md")]
        for path, version in files:
            raw = f"https://raw.githubusercontent.com/{repo}/HEAD/{quote(path)}"
            try:
                text = net.fetch(raw, limit=MAX_DOC_BYTES).decode("utf-8", "replace")
            except net.NotFound:
                continue
            except Exception as error:
                complete = False
                warnings.append(f"Could not read {path}: {error}")
                continue
            sections.extend(document_sections(
                text, f"https://github.com/{repo}/blob/HEAD/{quote(path)}",
                "changelog", version, old, new))
    covered = set()
    size = {}
    for section in sections:
        size[section["version"]] = size.get(section["version"], 0) + len(section["text"])
    covered = {Version(v) for v, length in size.items() if length >= MIN_NOTES}
    result = {
        "sections": sections,
        "uncovered": [str(v) for v in versions if v not in covered],
        "doc_links": _doc_links(info),
        "warnings": warnings,
    }
    if complete:
        cache.put("evidence", result, EVIDENCE_VERSION, package, current, target)
    return result


def _blocks(text: str) -> list[str]:
    """Bullets and paragraphs."""
    blocks, current = [], []
    for line in text.splitlines():
        if not line.strip() or re.match(r"^\s*([-*+]|\d+\.)\s+", line):
            if current:
                blocks.append(" ".join(current))
            current = [line.strip()] if line.strip() else []
        else:
            current.append(line.strip())
    if current:
        blocks.append(" ".join(current))
    return blocks


def mention_pattern(symbol: str, kind: str) -> re.Pattern | None:
    """How a passage has to name a symbol for it to count."""
    parts = symbol.split(".")
    name = re.escape(parts[-1])
    options = [re.escape(symbol)]
    if kind == "method" or (kind == "attribute" and len(parts) > 2):
        options.append(re.escape(".".join(parts[-2:])))
    elif kind == "function":
        options += [rf"`~?(?:[\w.]*\.)?{name}(?:\(\))?`", rf"(?<![\w.]){name}\("]
    elif kind == "bare_constructor":  # no arguments: notes about inputs cannot apply
        options.append(rf"(?<![\w.]){name}\(\)")
    elif kind == "constructor":
        options += [rf"(?<![\w.]){name}\(", rf"`(?:[\w.]*\.)?{name}` constructor"]
    elif len(parts) == 1:
        return None
    return re.compile(rf"(?<![\w])(?:{'|'.join(options)})(?![\w])")


<<<<<<< HEAD
SPECIAL_TYPE = re.compile(r"`(?:\w+\.)*([A-Z][a-z0-9]+(?:[A-Z][a-z0-9]*)+)`")


def search(sections: list[dict], symbol: str, kind: str, passed: set[str],
           literal_only: bool = False) -> list[dict]:
=======
def search(sections: list[dict], symbol: str, kind: str, passed: set[str]) -> list[dict]:
>>>>>>> origin/migration-upgrade
    """Breaking-change passages that name `symbol` and can affect this call."""
    pattern = mention_pattern(symbol, kind)
    if pattern is None:
        return []
    found = []
    for section in sections:
        heading = section["heading"]
        breaking = bool(BREAKING.search(heading))
        if NOT_BREAKING.search(heading) and not breaking:
            continue
        for block in _blocks(section["text"]):
            match = pattern.search(block)
            if not match or not (breaking or BREAKING.search(block)):
                continue
            named = set(re.findall(r"\b(\w+)=", block))
            named |= set(re.findall(r"`(\w+)`\s+(?:argument|keyword|parameter)", block))
            named |= set(re.findall(r"(?:argument|keyword|parameter)s?\s+`(\w+)`", block))
            if named and not named & passed:
                continue
<<<<<<< HEAD
            # Plain literals cannot contain an instance of a special class the note is about
            if literal_only and set(SPECIAL_TYPE.findall(block)) - set(symbol.split(".")):
                continue
=======
>>>>>>> origin/migration-upgrade
            start = max(0, match.start() - 150)
            found.append({"type": section["type"], "url": section["url"],
                          "version": section["version"], "excerpt": block[start:start + 500]})
            break
        if len(found) >= 3:
            break
    return found
