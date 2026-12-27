"""Section 2 regressions, extraction, type inference and classification."""
import json

import pytest

from fake_package import OLD
from services.migration import cache, evidence, package_diff
from services.migration.report_builder import build_report
from services.migration.usage_finder import find_usages


def usages(repo_path, apis):
    return find_usages(repo_path, ["acme"], *apis)["usages"]


def report(repo_path):
    return build_report(repo_path, "acme-tools", "1.0.0", "2.0.0", use_llm=False)


def by_line(result):
    return {(o["line"], r["symbol"]): (r["status"], o) for r in result["rules"]
            for o in r["occurrences"]}


# ------------------------------------------------ section 2 fixes
def test_self_referencing_aliases_stay_bounded(apis):
    old, _ = apis
    deep = "acme." + "acme._testing.pd." * 30 + "Table"
    assert old.resolve(deep)["path"] in ("acme.core.Table", deep)
    assert old.public_path("acme.core.Table") == "acme.Table"
    assert len(old.public_names()) < 40
    assert old.resolve("acme.Client")["path"] == "acme.core.Client"  # re-exports still resolve


def test_alias_cycle_terminates():
    api = package_diff.Api({"roots": ["p"], "modules": {"p": {
        "names": {"a": {"k": "alias", "t": "p.b"}, "b": {"k": "alias", "t": "p.a"}},
        "stars": [], "all": None, "dynamic": False, "compiled": False}}})
    assert api.resolve("p.a")["dynamic"]  # terminates, and is never "removed"


def test_lazy_export_removal_is_reported(repo, pypi, notes):
    found = by_line(report(repo({"a.py": "import acme\nx = acme.LegacyIndex([1])\n"})))
    assert found[2, "acme.LegacyIndex"][0] == "removed"


def test_name_in_neither_version_is_unverified_not_dropped(repo, pypi, notes):
    found = by_line(report(repo({"a.py": "import acme\nacme.nothing_here()\n"})))
    assert found[2, "acme.nothing_here"][0] == "unverified"


def test_receiver_types(repo, apis):
    path = repo({"a.py": """
        import acme
        from acme import Table

        t = Table()
        t = t.append(1)

        def add(frame: acme.Table, row):
            return frame.append(row)

        def quoted(frame: "acme.Table | None"):
            frame.copy().append(1)

        class Holder:
            def use(self):
                self.table.append(2)

            def __init__(self):
                self.table = acme.concat([])

        acme.Client().get("u").append(3)
        items = []
        items.append(1)
        log = acme.core.Log()
        log.append("x")
    """})
    appends = {u["line"]: (u["symbol"], u["resolution"]) for u in usages(path, apis)
               if u["name"] == "append"}
    assert {line for line, (symbol, _) in appends.items() if symbol == "acme.Table.append"} \
        == {6, 9, 12, 16, 21}
    assert all(resolution == "inferred" for symbol, resolution in appends.values())
    assert 23 not in appends                      # a plain list is rejected
    assert appends[25][0] == "acme.core.Log.append"  # same method name, different owner


def test_two_owners_on_one_line_do_not_collapse(repo, apis):
    path = repo({"a.py": "import acme\nacme.Table().append(1); acme.core.Log().append(1)\n"
                         "acme.Table().append(1).append(2)\n"})
    symbols = [(u["line"], u["symbol"]) for u in usages(path, apis) if u["name"] == "append"]
    assert symbols.count((3, "acme.Table.append")) == 2
    assert (2, "acme.Table.append") in symbols and (2, "acme.core.Log.append") in symbols


def test_one_finding_per_call_and_passed_defaults_do_not_count(repo, pypi, notes):
    found = report(repo({"a.py": """
        from acme import default_changed, drop_param
        default_changed(1)
        default_changed(1, mode="fast")
        drop_param(1, legacy=True)
        drop_param(1)
    """}))
    at = {line: (status, o) for (line, _), (status, o) in by_line(found).items() if line > 2}
    assert [at[n][0] for n in (3, 4, 5, 6)] == [
        "unverified", "supported", "signature_changed", "supported"]
    assert found["summary"]["total_usages"] == 6  # 2 imports, 4 calls


# ------------------------------------------------ extraction
def test_shadowing_wrappers_and_local_modules(repo, apis):
    path = repo({
        "compat.py": "import acme as ac\nfrom acme import Table\n",
        "a.py": "from compat import ac, Table\nac.gone()\nTable().append(1)\n",
        "pkg/__init__.py": "", "pkg/base.py": "from acme import stable\n",
        "pkg/use.py": "from .base import stable\nstable(1)\n",
        "b.py": "import acme\nacme = object()\nacme.gone()\n",
        "c.py": "import acme\ndef f(acme):\n    acme.gone()\n",
    })
    seen = {(u["file"], u["line"], u["symbol"]) for u in usages(path, apis)}
    assert {("a.py", 2, "acme.gone"), ("a.py", 3, "acme.Table.append"),
            ("pkg/use.py", 2, "acme.stable")} <= seen
    assert not {s for s in seen if s[0] in ("b.py", "c.py") and s[2] == "acme.gone"}


def test_local_module_with_the_package_name_is_not_the_package(repo, apis):
    path = repo({"acme.py": "def gone(): ...\n", "a.py": "import acme\nacme.gone()\n"})
    assert usages(path, apis) == []


def test_unknown_receiver_is_ambiguous_with_candidates(repo, apis):
    path = repo({"a.py": "import acme\ndef f(thing):\n    thing.append(1)\n"})
    (usage,) = [u for u in usages(path, apis) if u["line"] == 3]
    assert usage["resolution"] == "ambiguous" and "acme.Table.append" in usage["candidates"]


def test_unparseable_file_falls_back_to_tree_sitter(repo, pypi, notes):
    pytest.importorskip("tree_sitter_language_pack")
    found = report(repo({"old.py": "import acme\nprint 'python 2'\nacme.gone()\n"}))
    status, occurrence = by_line(found)[3, "acme.gone"]
    assert status == "unverified" and occurrence["confidence"] == "low"


# ------------------------------------------------ classification
def test_every_change_kind(repo, pypi, notes):
    source = """
        import acme
        acme.gone()
        acme.old_name(1)
        acme.move_me(1)
        acme.drop_param(1, legacy=True)
        acme.rename_param(size=2)
        acme.reorder(1, 2)
        acme.required(1)
        acme.soft(1)
        acme.stable(1)
        acme.stable(1, strict=True)
        acme.Table().add(1)
        acme.turbo()
        args = [1]
        acme.stable(*args)
    """
    result = report(repo({"a.py": source}))
    statuses = {line: status for (line, _), (status, _) in by_line(result).items()}
    assert statuses == {
        2: "supported", 3: "removed", 4: "renamed_or_relocated", 5: "renamed_or_relocated",
        6: "signature_changed", 7: "signature_changed", 8: "signature_changed",
        9: "signature_changed", 10: "deprecated", 11: "supported", 12: "behavior_changed",
        13: "behavior_changed", 14: "unverified", 16: "unverified"}
    summary = result["summary"]
    assert summary["total_usages"] == sum(summary[s] for s in (
        "supported", "deprecated", "removed", "renamed_or_relocated", "signature_changed",
        "behavior_changed", "unverified")) == 15  # line 13 has Table() and .add()
    assert summary["incompatible"] == 7
    ids = {item["id"] for item in result["evidence"]}
    assert all(set(rule["evidence_ids"]) <= ids for rule in result["rules"])


def test_no_evidence_means_unverified(repo, pypi, notes):
    notes["sections"], notes["uncovered"] = [], ["2.0.0"]
    found = by_line(report(repo({"a.py": "import acme\nacme.stable(1)\n"})))
    assert found[2, "acme.stable"][0] == "unverified"


def test_package_not_used(repo, pypi, notes):
    result = report(repo({"a.py": "print('hello')\n"}))
    assert result["summary"]["total_usages"] == 0 and result["rules"] == []


# ------------------------------------------------ evidence and cache
def test_sections_and_symbol_search():
    from packaging.version import Version
    text = ("Version 2.0.0\n=============\n\nBackwards incompatible changes\n"
            "------------------------------\n\n- :meth:`~acme.Table.add` now copies.\n"
            "  Second line.\n\nBug fixes\n---------\n\n- Fixed ``stable()`` crashing.\n\n"
            "Version 0.9\n===========\n\n- Removed ``stable()``.\n")
    sections = evidence.document_sections(
        text, "https://github.com/a/b", "changelog", None, Version("1.0"), Version("2.0"))
    assert {s["version"] for s in sections} == {"2.0.0"}
    assert evidence.search(sections, "acme.Table.add", "method", set())
    assert not evidence.search(sections, "acme.stable", "function", set())


def test_collect_reads_releases_and_changelog_and_records_gaps(monkeypatch):
    responses = {
        "releases?per_page=100&page=1": json.dumps([{
            "tag_name": "v1.1.0", "html_url": "https://github.com/a/b/releases/tag/v1.1.0",
            "body": "## Removed\n- `gone()` was removed. " + "Details. " * 30}]),
        "git/trees": json.dumps({"tree": [
            {"type": "blob", "path": "docs/whatsnew/v2.0.0.rst"},
            {"type": "blob", "path": "src/changes.txt"}]}),
        "whatsnew/v2.0.0.rst": "Changes\n=======\n" + "Something changed here. " * 10,
    }

    def fetch(url, **kwargs):
        return next(body for key, body in responses.items() if key in url).encode()

    monkeypatch.setattr(evidence.net, "fetch", fetch)
    monkeypatch.setattr(evidence, "pypi_json", lambda package, version=None: {
        "info": {"project_urls": {"Source": "https://github.com/a/b"}},
        "releases": {v: [{}] for v in ("1.0", "1.1.0", "1.2.0", "2.0.0", "2.1.0rc1")}})
    result = evidence.collect("x", "1.0", "2.0.0")
    assert {s["version"] for s in result["sections"]} == {"1.1.0", "2.0.0"}
    assert result["uncovered"] == ["1.2.0"]


def test_cache_keys_differ_by_every_part():
    cache.put("ns", {"v": 1}, "pkg", "1.0")
    assert cache.get("ns", "pkg", "1.0") == {"v": 1}
    assert cache.get("ns", "pkg", "1.1") is None and cache.get("other", "pkg", "1.0") is None


def test_inherited_method_called_on_a_local_subclass(repo, apis):
    path = repo({"a.py": "from acme import Table\nclass Mine(Table):\n    pass\nMine.append(1)\n"})
    assert (4, "acme.Table.append") in {(u["line"], u["symbol"]) for u in usages(path, apis)}


def test_partly_unknown_return_type_is_not_inferred(apis):
    from services.migration.type_resolver import return_value
    old, _ = apis
    assert return_value(old, {"ret": ["acme.core.Table", "acme.core.SomeAlias"]}) is None
    assert return_value(old, {"ret": ["acme.core.Table"]}) is not None


def test_a_note_about_constructor_inputs_does_not_flag_a_bare_call(repo, pypi, notes):
    notes["sections"][0]["text"] = "- Removed support for records in the `Table` constructor."
    found = by_line(report(repo({"a.py": "import acme\nacme.Table()\nacme.Table([1])\n"})))
    assert found[2, "acme.Table"][0] == "supported"
    assert found[3, "acme.Table"][0] == "behavior_changed"


def test_a_reexport_we_cannot_follow_is_not_reported_as_removed():
    def api(names):
        return package_diff.Api({"roots": ["p"], "modules": {
            "p": {"names": names, "stars": [], "all": None, "dynamic": False, "compiled": False},
            "p._c": {"names": {}, "stars": [], "all": None, "dynamic": False, "compiled": False}}})

    found = api({"float32": {"k": "alias", "t": "p._c.float32"}}).resolve("p.float32")
    assert found["entry"]["k"] == "external" and found["dynamic"]


def test_unknown_receiver_is_only_reported_when_this_use_could_break(repo, apis):
    path = repo({"a.py": "import acme\ndef f(t):\n    t.add(1)\n    t.append(1)\n    t.copy()\n"})
    assert [u["line"] for u in usages(path, apis) if u["line"] > 1] == [4]
<<<<<<< HEAD


def test_a_note_about_a_special_input_type_ignores_literal_arguments(repo, pypi, notes):
    notes["sections"][0]["text"] = "- Removed `a.MaskedRecords` input in the `Table` constructor."
    found = by_line(report(repo({"a.py": "import acme\nacme.Table({'a': [1]})\nacme.Table(data)\n"})))
    assert found[2, "acme.Table"][0] == "supported"
    assert found[3, "acme.Table"][0] == "behavior_changed"


def test_identical_lines_are_listed_once_in_markdown(repo, pypi, notes):
    result = report(repo({"a.py": "import acme\nacme.gone()\nacme.gone()\n"}))
    assert result["markdown"].count("\nacme.gone()\n") == 1
    assert "a.py:2, a.py:3" in result["markdown"]


def test_a_warning_for_special_input_classes_ignores_literal_arguments():
    import ast
    from services.migration.classifier import deprecations
    tree = ast.parse("def f(data):\n    if isinstance(data, Manager):\n"
                     "        warnings.warn('old input is deprecated', DeprecationWarning)\n")
    entry = {"warn": package_diff._function_warnings(tree.body[0])}
    assert deprecations(entry, {"data"}, literal=True) == ([], [])
    assert deprecations(entry, {"data"}, literal=False)[1]
=======
>>>>>>> origin/migration-upgrade
