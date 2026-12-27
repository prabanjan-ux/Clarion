"""Decide the status of every usage. Deterministic: no model is involved."""
<<<<<<< HEAD
import ast
=======
>>>>>>> origin/migration-upgrade
import hashlib
import json
import re
from urllib.parse import quote

from services.migration.evidence import search
from services.migration.type_resolver import signatures

STATUSES = ("supported", "deprecated", "removed", "renamed_or_relocated",
            "signature_changed", "behavior_changed", "unverified")
SENTINEL = re.compile(r"(?i)no_?default|no_?value|sentinel|missing|unset|^object\(|^<")
RENAMED = re.compile(r"(?i)(?:renamed to|moved to|has moved to|now available (?:as|at|from))\s+"
                     r"[`'\":a-z]*?([A-Za-z_][\w.]*)")


class Evidence:
    """Evidence items with content-derived ids, so they are stable across reports."""

    def __init__(self):
        self.items = {}

    def add(self, type_: str, url: str, version: str, excerpt: str) -> str:
        identity = json.dumps([type_, url, version, excerpt])
        key = "e" + hashlib.sha1(identity.encode()).hexdigest()[:10]
        self.items[key] = {"id": key, "type": type_, "url": url, "version": version,
                           "excerpt": excerpt[:600]}
        return key


def bind(params: list, positional: int, keywords: set, unpacked: bool) -> list[str]:
    """Why a call with this shape would not bind to this signature."""
    slots = [p for p in params if p["k"] in ("pos", "any")]
    variadic = any(p["k"] == "var" for p in params)
    catch_all = any(p["k"] == "varkw" for p in params)
    by_name = {p["n"]: p for p in params if p["k"] in ("any", "kwonly")}
    problems = []
    if positional > len(slots) and not variadic:
        problems.append(f"Too many positional arguments ({positional}; accepts {len(slots)})")
    filled = {p["n"] for p in slots[:positional]}
    for name in sorted(keywords):
        if name in filled:
            problems.append(f"`{name}` is given both positionally and by keyword")
        elif name not in by_name and not catch_all:
            problems.append(f"Parameter `{name}` is not accepted")
    if not unpacked:
        for index, parameter in enumerate(params):
            if (parameter["k"] in ("pos", "any", "kwonly") and parameter["d"] is None
                    and parameter["n"] not in filled and parameter["n"] not in keywords):
                problems.append(f"Required parameter `{parameter['n']}` is missing")
    return problems


def compare_call(old_sigs, new_sigs, usage) -> dict:
    """Judge the call as written against the old and new signatures."""
    positional, keywords = len(usage["args"]), set(usage["keywords"])
    unpacked = usage["star_args"] or usage["star_kwargs"]
    result = {"breaks": [], "unsure": [], "removed_params": [], "bound": set(keywords),
              "defaults": []}

    def best(sigs):
        return min(sigs, key=lambda s: len(bind(s["params"], positional, keywords, unpacked)))

    old, new = best(old_sigs)["params"], best(new_sigs)["params"]
    old_slots = [p["n"] for p in old if p["k"] in ("pos", "any")]
    new_slots = [p["n"] for p in new if p["k"] in ("pos", "any")]
    old_names, new_names = {p["n"] for p in old}, {p["n"] for p in new}
    result["bound"] |= set(new_slots[:positional]) | set(old_slots[:positional])
    if bind(old, positional, keywords, unpacked):
        result["unsure"].append("The call does not match the current version's signature")
    for problem in bind(new, positional, keywords, unpacked):
        match = re.match(r"Parameter `(\w+)` is not accepted", problem)
        if match and match.group(1) in old_names:
            result["removed_params"].append(match.group(1))
            result["breaks"].append(f"Parameter `{match.group(1)}` was removed")
        else:
            result["breaks"].append(problem)
    for index in range(min(positional, len(old_slots), len(new_slots))):
        before, after = old_slots[index], new_slots[index]
        if before == after:
            continue
        if before in new_names or after in old_names:
            result["breaks"].append(
                f"Positional argument {index + 1} now binds to `{after}` instead of `{before}`")
        else:
            result["unsure"].append(f"Positional parameter `{before}` became `{after}`")
    catch_all = any(p["k"] == "varkw" for p in new)
    for name in sorted(keywords):
        if catch_all and name in old_names and name not in new_names:
            result["unsure"].append(f"`{name}` is no longer explicit and is absorbed by **kwargs")
    if unpacked:
        result["unsure"].append("*args or **kwargs prevents checking how arguments bind")
    new_defaults = {p["n"]: p["d"] for p in new}
    for index, parameter in enumerate(old):
        name, before = parameter["n"], parameter["d"]
        after = new_defaults.get(name)
        supplied = name in keywords or name in old_slots[:positional]
        if (not supplied and before and after and before != after
                and not SENTINEL.search(before) and not SENTINEL.search(after)):
            result["defaults"].append(f"Default of `{name}` changed from {before} to {after}")
    return result


def _names_parameter(message: str, names: set) -> str | None:
    for name in sorted(names):
        if re.search(rf"['`\"]{name}['`\"=]|\b{name}\s+(?:keyword|argument|parameter)|"
                     rf"(?:keyword|argument|parameter)\s+{name}\b|\b{name}=", message):
            return name
    return None


<<<<<<< HEAD
def deprecations(entry: dict, passed: set, literal: bool = False) -> tuple[list[str], list[str]]:
=======
def deprecations(entry: dict, passed: set) -> tuple[list[str], list[str]]:
>>>>>>> origin/migration-upgrade
    """(deprecations that apply to this call, ones that might)."""
    applies, might = [], []
    for item in entry.get("doc", []):
        if item["param"] is None or item["param"] in passed:
            applies.append(item["message"])
    for warning in entry.get("warn", []):
<<<<<<< HEAD
        if literal and warning.get("special"):
            continue  # plain literals can never be an instance of that class
=======
>>>>>>> origin/migration-upgrade
        named = _names_parameter(warning["message"], passed)
        if not warning["conditional"]:
            (applies if warning["kind"] == "deprecation" else might).append(warning["message"])
        elif set(warning["params"]) & passed:
            if named and warning["kind"] == "deprecation":
                applies.append(warning["message"])
            else:
                might.append(warning["message"] or "A conditional deprecation warning may apply")
    return applies, might


class Classifier:
    def __init__(self, package, current, target, old_api, new_api, release: dict):
        self.package, self.current, self.target = package, current, target
        self.old, self.new = old_api, new_api
        self.release = release
        self.evidence = Evidence()

    def _url(self, version):
        return f"https://pypi.org/project/{quote(self.package)}/{quote(version)}/"

    def _source(self, type_, entry, version, message):
        where = f"{entry.get('file', '')}:{entry.get('line', '')}"
        return self.evidence.add(type_, self._url(version), version, f"{message} ({where})")

    def _source_evidence(self, entry, version, passed) -> list[str]:
        ids = []
        for warning in entry.get("warn", []):
            if warning["message"] and (not warning["params"] or set(warning["params"]) & passed
                                       or _names_parameter(warning["message"], passed)):
                ids.append(self._source("source_warning", entry, version, warning["message"]))
        for item in entry.get("doc", []):
            if item["param"] is None or item["param"] in passed:
                type_ = "source_decorator" if item.get("decorator") else "source_docstring"
                ids.append(self._source(type_, entry, version, item["message"]))
        return ids[:4]

    def _replacement_name(self, symbol, texts) -> str | None:
        """An explicit 'renamed/moved to X' where X exists in the target."""
        for text in texts:
            match = RENAMED.search(text)
            if not match:
                continue
            name = match.group(1).strip(".")
            parent = symbol.rpartition(".")[0]
            for candidate in (name, f"{parent}.{name}", f"{self.new.roots[0]}.{name}"
                              if self.new.roots else name):
                if candidate != symbol and self.new.resolve(candidate)["entry"]:
                    return candidate
        return None

    def classify(self, usage: dict) -> dict:
        symbol, reasons, ids = usage["symbol"], [], []
        passed = set(usage["keywords"])

        def done(status, reason=None, confidence=None):
            if reason:
                reasons.insert(0, reason)
            if confidence is None:
                confidence = "low" if status == "unverified" else "high"
            link = self.release["doc_links"].get(symbol)
            if link:
                ids.append(self.evidence.add("api_doc", link, self.target,
                                             f"API reference for {symbol}"))
            return {**usage, "status": status, "reasons": list(dict.fromkeys(reasons)),
                    "change": reasons[0] if reasons else "No incompatible change found",
                    "confidence": confidence, "evidence_ids": list(dict.fromkeys(ids))}

        if usage["parse_fallback"]:
            return done("unverified", "The file could not be parsed with `ast`")
        if usage["resolution"] == "ambiguous":
            return done("unverified", "The receiver type is unknown; it could be: "
                        + ", ".join(usage["candidates"][:8]))

        before, after = self.old.resolve(symbol), self.new.resolve(symbol)
        old, new = before["entry"], after["entry"]
        if old and old["k"] == "tombstone":
            old = None
        removal_note = None
        if new and new["k"] == "tombstone":
            removal_note = new["message"]
            if removal_note:
                ids.append(self._source("source_warning", new, self.target, removal_note))
            new = None
        if old is None:
            if new is None:
                return done("unverified", "Inherited from outside the package or set at run "
                            "time, so static analysis cannot see it" if before["dynamic"]
                            else "Not found in either version by static analysis")
            return done("unverified", f"Not found in {self.current} by static analysis")

        ids.extend(self._source_evidence(old, self.current, passed))
        if new is None:
            if after["dynamic"] and not removal_note:
                return done("unverified", "The target resolves this name dynamically or in "
                            "compiled code, so static analysis cannot see it")
            texts = [w["message"] for w in old.get("warn", [])] + [removal_note or ""]
            notes = search(self.release["sections"], symbol, usage["kind"], passed)
            ids.extend(self.evidence.add(**{"type_": n["type"], "url": n["url"],
                       "version": n["version"], "excerpt": n["excerpt"]}) for n in notes)
            renamed = self._replacement_name(symbol, texts + [n["excerpt"] for n in notes])
            ids.append(self.evidence.add(
                "signature_diff", self._url(self.target), self.target,
                f"{symbol} exists in {self.current} and is absent from {self.target}."))
            if renamed:
                return done("renamed_or_relocated", f"`{symbol}` is now `{renamed}`")
            return done("removed", f"`{symbol}` was removed")

        old_call = new_call = None
        unsure = []
        if usage["is_call"] and old["k"] != "lazy" and new["k"] != "lazy":
            _, old_call = signatures(self.old, symbol)
            _, new_call = signatures(self.new, symbol)
            if not old_call or not new_call:
                unsure.append("The signature is not visible to static analysis")
        comparison = None
        if old_call and new_call:
            comparison = compare_call(old_call, new_call, usage)
            passed = comparison["bound"]
            unsure.extend(comparison["unsure"])
            if comparison["breaks"]:
                ids.extend(self._source_evidence(old, self.current, passed))
                ids.append(self.evidence.add(
                    "signature_diff", self._url(self.target), self.target,
                    f"{symbol}: " + "; ".join(comparison["breaks"])))
                reasons.extend(comparison["breaks"][1:] + comparison["defaults"])
                return done("signature_changed", comparison["breaks"][0])
        elif not usage["is_call"] and old["k"] == "func" and new["k"] == "func" \
                and not old.get("property") and old["sigs"] != new["sigs"]:
            unsure.append("Referenced without a call, and its signature changed")
        if not usage["is_call"] and old["k"] == "attr" and new["k"] == "func":
            unsure.append("It changed from an attribute to a function")
        if old["k"] != new["k"] and {old["k"], new["k"]} & {"module", "external"}:
            unsure.append("The kind of object behind this name changed")
        if new["k"] == "external" or after["dynamic"]:
            unsure.append("Defined outside the package or dynamically")

<<<<<<< HEAD
        literal = _only_literals(usage)
        applies, might = deprecations(new, passed, literal)
        if comparison is not None and new["k"] == "class":
            member, _ = signatures(self.new, symbol)
            if member is not None and member is not new:
                more, maybe = deprecations(member, passed, literal)
=======
        applies, might = deprecations(new, passed)
        if comparison is not None and new["k"] == "class":
            member, _ = signatures(self.new, symbol)
            if member is not None and member is not new:
                more, maybe = deprecations(member, passed)
>>>>>>> origin/migration-upgrade
                applies, might = applies + more, might + maybe
        if applies:
            ids.extend(self._source_evidence(new, self.target, passed))
            if not ids:
                ids.append(self._source("source_warning", new, self.target, applies[0]))
            reasons.extend(applies[1:])
            return done("deprecated", applies[0] or f"`{symbol}` is deprecated")

        if usage["is_call"]:
            kind = usage["kind"]
            if kind == "constructor" and not (usage["args"] or usage["keywords"] or
                                              usage["star_args"] or usage["star_kwargs"]):
                kind = "bare_constructor"
<<<<<<< HEAD
            notes = search(self.release["sections"], symbol, kind, passed, literal)
=======
            notes = search(self.release["sections"], symbol, kind, passed)
>>>>>>> origin/migration-upgrade
            if notes:
                ids.extend(self.evidence.add(n["type"], n["url"], n["version"], n["excerpt"])
                           for n in notes)
                return done("behavior_changed",
                            f"Release notes for {notes[0]['version']} flag this API", "medium")

        unsure.extend(might)
        if comparison:
            unsure.extend(comparison["defaults"])
        if self.release["uncovered"]:
            unsure.append("No readable release notes for: "
                          + ", ".join(self.release["uncovered"][:8]))
        elif not self.release["sections"]:
            unsure.append("No release notes were read")
        if unsure:
            reasons.extend(unsure[1:])
            return done("unverified", unsure[0])
        return done("supported")


<<<<<<< HEAD
def _only_literals(usage: dict) -> bool:
    """True when every argument is written out as plain constants."""
    values = [*usage["args"], *usage["keywords"].values()]
    if not values or usage["star_args"] or usage["star_kwargs"]:
        return False
    try:
        for value in values:
            ast.literal_eval(value["code"])
    except (ValueError, SyntaxError, TypeError):
        return False
    return True


=======
>>>>>>> origin/migration-upgrade
def rule_id(symbol: str, status: str, change: str) -> str:
    return "r" + hashlib.sha1(json.dumps([symbol, status, change]).encode()).hexdigest()[:10]
