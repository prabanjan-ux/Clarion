"""Run the pipeline and assemble the report."""
import logging
import time

from config import GEMINI_MAX_CALLS, GEMINI_MIGRATION_MODEL
from services.migration import evidence as evidence_module
from services.migration.classifier import STATUSES, Classifier, rule_id
from services.migration.explainer import explain
from services.migration.package_diff import Api, load_index
from services.migration.usage_finder import Project, find_usages

log = logging.getLogger(__name__)
<<<<<<< HEAD
=======

DEFAULT_EXPLANATION = {
    "supported": "The call matches the target version and nothing in the release notes flags it.",
    "deprecated": "The target version still has this API but marks it as deprecated.",
    "removed": "The target version no longer provides this API.",
    "renamed_or_relocated": "Official evidence says this API has a new name or location.",
    "signature_changed": "This call, as written, does not fit the target signature.",
    "behavior_changed": "The release notes flag a change that can affect this call.",
    "unverified": "Static analysis could not confirm that this is safe.",
}
>>>>>>> origin/migration-upgrade

def build_report(repo_path: str, package: str, current: str, target: str,
                 progress=lambda stage: None, llm=None, use_llm: bool = True) -> dict:
    progress("download")
    old_api, new_api = Api(load_index(package, current)), Api(load_index(package, target))
    import_names = sorted(set(old_api.roots) | set(new_api.roots))

<<<<<<< HEAD
    progress("scan")
    scan = find_usages(repo_path, import_names, old_api, new_api)
    warnings = []
    if scan["fallback_files"]:
        warnings.append(f"{len(scan['fallback_files'])} file(s) could not be parsed with `ast`; "
                        "their usages are unverified.")

    progress("diff")
    release = {"sections": [], "uncovered": [], "doc_links": {}, "warnings": []}
    if scan["usages"]:
        progress("evidence")
        try:
            release = evidence_module.collect(package, current, target)
        except Exception as error:
            log.warning("Evidence collection failed: %s", error)
            release["warnings"] = [f"Release evidence could not be collected: {error}"]
    warnings.extend(release["warnings"])
    if release["uncovered"]:
        warnings.append("No readable release notes for: " + ", ".join(release["uncovered"]))

    progress("classify")
    classifier = Classifier(package, current, target, old_api, new_api, release)
    findings = [classifier.classify(usage) for usage in scan["usages"]]

    rules = {}
    for finding in findings:
        identifier = rule_id(finding["symbol"], finding["status"], finding["change"])
        rule = rules.setdefault(identifier, {
            "rule_id": identifier, "symbol": finding["symbol"], "status": finding["status"],
            "change": finding["change"], "evidence_ids": [], "usages": [],
            "explanation": finding["change"]})
        rule["evidence_ids"] = list(dict.fromkeys(rule["evidence_ids"] + finding["evidence_ids"]))
        finding.update(replacement_code=None, required_imports=[], notes="",
                       manual_review=finding["status"] != "supported")
        rule["usages"].append(finding)
    rules = list(rules.values())
    evidence = classifier.evidence.items

    if use_llm and any(r["status"] != "supported" for r in rules):
        progress("explain")
        try:
            if llm is None:
                from services.llm_service import LLMService
                llm = LLMService(model=GEMINI_MIGRATION_MODEL)
            project = Project(repo_path, import_names)
            warnings.extend(explain(
                rules, evidence, project, old_api, new_api,
                {"package": package, "current": current, "target": target}, llm, GEMINI_MAX_CALLS))
        except Exception:
            log.exception("Explanation step failed")
            warnings.append("Gemini explanations are unavailable; findings are deterministic.")

    summary = {status: 0 for status in STATUSES}
    for finding in findings:
        summary[finding["status"]] += 1
    summary.update(
        total_usages=len(findings), files_scanned=scan["files_scanned"],
        incompatible=(summary["removed"] + summary["renamed_or_relocated"]
                      + summary["signature_changed"]),
        affected_files=len({f["file"] for f in findings if f["status"] != "supported"}))

=======
def build_report(repo_path: str, package: str, current: str, target: str,
                 progress=lambda stage: None, llm=None, use_llm: bool = True) -> dict:
    progress("download")
    old_api, new_api = Api(load_index(package, current)), Api(load_index(package, target))
    import_names = sorted(set(old_api.roots) | set(new_api.roots))

    progress("scan")
    scan = find_usages(repo_path, import_names, old_api, new_api)
    warnings = []
    if scan["fallback_files"]:
        warnings.append(f"{len(scan['fallback_files'])} file(s) could not be parsed with `ast`; "
                        "their usages are unverified.")

    progress("diff")
    release = {"sections": [], "uncovered": [], "doc_links": {}, "warnings": []}
    if scan["usages"]:
        progress("evidence")
        try:
            release = evidence_module.collect(package, current, target)
        except Exception as error:
            log.warning("Evidence collection failed: %s", error)
            release["warnings"] = [f"Release evidence could not be collected: {error}"]
    warnings.extend(release["warnings"])
    if release["uncovered"]:
        warnings.append("No readable release notes for: " + ", ".join(release["uncovered"]))

    progress("classify")
    classifier = Classifier(package, current, target, old_api, new_api, release)
    findings = [classifier.classify(usage) for usage in scan["usages"]]

    rules = {}
    for finding in findings:
        identifier = rule_id(finding["symbol"], finding["status"], finding["change"])
        rule = rules.setdefault(identifier, {
            "rule_id": identifier, "symbol": finding["symbol"], "status": finding["status"],
            "change": finding["change"], "evidence_ids": [], "usages": [],
            "explanation": f"{finding['change']}. {DEFAULT_EXPLANATION[finding['status']]}"})
        rule["evidence_ids"] = list(dict.fromkeys(rule["evidence_ids"] + finding["evidence_ids"]))
        finding.update(replacement_code=None, required_imports=[], notes="",
                       manual_review=finding["status"] != "supported")
        rule["usages"].append(finding)
    rules = list(rules.values())
    evidence = classifier.evidence.items

    if use_llm and any(r["status"] != "supported" for r in rules):
        progress("explain")
        try:
            if llm is None:
                from services.llm_service import LLMService
                llm = LLMService(model=GEMINI_MIGRATION_MODEL)
            project = Project(repo_path, import_names)
            warnings.extend(explain(
                rules, evidence, project, old_api, new_api,
                {"package": package, "current": current, "target": target}, llm, GEMINI_MAX_CALLS))
        except Exception:
            log.exception("Explanation step failed")
            warnings.append("Gemini explanations are unavailable; findings are deterministic.")

    summary = {status: 0 for status in STATUSES}
    for finding in findings:
        summary[finding["status"]] += 1
    summary.update(
        total_usages=len(findings), files_scanned=scan["files_scanned"],
        incompatible=(summary["removed"] + summary["renamed_or_relocated"]
                      + summary["signature_changed"]),
        affected_files=len({f["file"] for f in findings if f["status"] != "supported"}))
    warnings.append("Static analysis cannot see every dynamic use. A clean report does not "
                    "prove the upgrade is safe.")

>>>>>>> origin/migration-upgrade
    output = []
    for rule in rules:
        occurrences = []
        for usage in rule["usages"]:
            # An unverified finding always says why, even if the model replaced the explanation
            reasons = usage["reasons"] if rule["status"] == "unverified" else usage["reasons"][1:]
            notes = " ".join(filter(None, ["; ".join(reasons), usage["notes"]]))
            occurrences.append({
                **{k: usage[k] for k in ("file", "line", "end_line", "column", "replacement_code",
                                         "required_imports", "confidence", "resolution",
                                         "manual_review")},
                "original_code": usage["code"], "notes": notes})
        output.append({k: rule[k] for k in ("rule_id", "symbol", "status", "explanation",
                                            "evidence_ids")} | {"occurrences": occurrences})
    used = {i for rule in output for i in rule["evidence_ids"]}
    result = {"summary": summary, "rules": output,
              "evidence": [item for key, item in evidence.items() if key in used],
              "skipped_files": scan["skipped_files"], "warnings": warnings}
    result["markdown"] = to_markdown(package, current, target, result)
    return result


def _cell(value) -> str:
    return " ".join(str(value).split()).replace("|", "\\|")


<<<<<<< HEAD
def merge_occurrences(occurrences: list[dict]) -> list[dict]:
    """One entry per distinct fix and code. Uses without a fix share one example line."""
    merged = {}
    for item in occurrences:
        fix = "\n".join([*item["required_imports"], item["replacement_code"]]) \
            if item["replacement_code"] else None
        entry = merged.setdefault((item["original_code"], fix) if fix else (None, None),
                                  {"code": item["original_code"], "fix": fix, "places": []})
        entry["places"].append(f"{item['file']}:{item['line']}")
    return list(merged.values())


def to_markdown(package, current, target, report) -> str:
    s = report["summary"]
    lines = [f"# {package} {current} → {target}", "",
             f"{s['total_usages']} usage(s), {s['incompatible']} incompatible. "
             "A clean report does not prove the upgrade is safe.", ""]
    for rule in report["rules"]:
        if rule["status"] == "supported":
            continue
        lines += [f"## {_cell(rule['symbol'])} — {rule['status'].replace('_', ' ')}", "",
                  _cell(rule["explanation"])]
        for entry in merge_occurrences(rule["occurrences"]):
            fence = "````" if "```" in entry["code"] + (entry["fix"] or "") else "```"
            lines += ["", _cell(", ".join(entry["places"])), f"{fence}python", entry["code"]]
            if entry["fix"]:
                lines += ["# change to (not applied):", entry["fix"]]
            lines.append(fence)
        lines.append("")
    if report["warnings"]:
        lines += ["## Warnings", "", *[f"- {_cell(w)}" for w in report["warnings"]]]
=======
def to_markdown(package, current, target, report) -> str:
    s = report["summary"]
    lines = [f"# {package} {current} → {target}", "",
             f"{s['total_usages']} usage(s) in {s['files_scanned']} Python file(s).", "",
             " · ".join(f"{name.replace('_', ' ')}: {s[name]}" for name in STATUSES), ""]
    if not report["rules"]:
        lines.append("No usages of this package were found. This does not prove the upgrade is safe.")
    for rule in report["rules"]:
        lines += [f"## {_cell(rule['symbol'])} — {rule['status'].replace('_', ' ')}", "",
                  rule["explanation"], ""]
        for item in rule["occurrences"]:
            code = item["original_code"]
            lines.append(f"- {_cell(item['file'])}:{item['line']} ({item['confidence']} confidence"
                         f"{', manual review' if item['manual_review'] else ''})")
            if rule["status"] == "supported":
                continue
            fence = "````" if "```" in code else "```"
            lines += ["", f"  {fence}python", *[f"  {c}" for c in code.splitlines()], f"  {fence}"]
            if item["replacement_code"]:
                suggestion = [*item["required_imports"], *item["replacement_code"].splitlines()]
                lines += ["", "  Suggested (not applied):", "", "  ```python",
                          *[f"  {c}" for c in suggestion], "  ```"]
            if item["notes"]:
                lines.append(f"  {_cell(item['notes'])}")
        links = [e["url"] for e in report["evidence"] if e["id"] in rule["evidence_ids"]]
        if links:
            lines += ["", "Evidence: " + " ".join(dict.fromkeys(links))]
        lines.append("")
    lines += ["## Warnings", "", *[f"- {_cell(w)}" for w in report["warnings"]]]
>>>>>>> origin/migration-upgrade
    return "\n".join(lines)
