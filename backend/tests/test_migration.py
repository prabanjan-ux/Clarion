import io
import json
import os
import tempfile
import unittest
import zipfile
from urllib.error import HTTPError
from unittest.mock import patch

from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from routes import migration as migration_route
from services.migration import package_diff, report_builder
from services.migration.usage_finder import find_usages


class UsageFinderTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.source = os.path.join(self.temp_dir.name, "example.py")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_finds_aliases_and_typed_methods_without_generic_false_positives(self):
        source = (
            "import pandas as pd\n"
            "df = pd.DataFrame()\n"
            "left = df.append(first); right = df.append(second)\n"
            "table = pd.read_csv(\n"
            "    'input.csv'\n"
            ")\n"
            "other.append(value)\n"
        )
        with open(self.source, "w", encoding="utf-8") as handle:
            handle.write(source)
        diff = {
            "import_names": ["pandas"],
            "changes": [{
                "path": "pandas.DataFrame.append",
                "kind": "Public object was removed",
                "param": None,
                "position": None,
                "names": ["pandas.DataFrame.append"],
            }],
            "old_api_names": [
                "pandas", "pandas.DataFrame", "pandas.DataFrame.append",
                "pandas.read_csv",
            ],
            "new_api_names": ["pandas", "pandas.DataFrame", "pandas.read_csv"],
        }

        result = find_usages(self.temp_dir.name, diff)

        removed = [
            item for item in result["findings"]
            if item["symbol"] == "pandas.DataFrame.append"
        ]
        self.assertEqual(len(removed), 2)
        self.assertTrue(all(item["status"] == "removed" for item in removed))
        self.assertTrue(all(item["confidence"] == "possible" for item in removed))
        self.assertEqual(
            sum(item["symbol"] == "pandas.read_csv" for item in result["findings"]),
            1,
        )
        read_csv = next(
            item for item in result["findings"]
            if item["symbol"] == "pandas.read_csv"
        )
        self.assertEqual(read_csv["end_line"], 6)
        self.assertIn("'input.csv'", read_csv["code"])
        self.assertFalse(any(item["symbol"] == "other.append" for item in result["findings"]))
        self.assertEqual(result["total_usages"], len(result["findings"]))

    def test_unknown_old_api_missing_from_target_is_unverified(self):
        with open(self.source, "w", encoding="utf-8") as handle:
            handle.write("from sample_package import missing_api\n")
        result = find_usages(self.temp_dir.name, {
            "import_names": ["sample_package"],
            "changes": [],
            "old_api_names": ["sample_package", "sample_package.missing_api"],
            "new_api_names": ["sample_package"],
        })
        finding = next(item for item in result["findings"] if item["symbol"] == "sample_package.missing_api")
        self.assertEqual(finding["status"], "unverified")
        self.assertEqual(finding["confidence"], "unverified")

    def test_parameter_change_only_flags_calls_that_use_the_parameter(self):
        from services.migration.usage_finder import _relevant
        import ast

        unused = ast.parse("client.get()").body[0].value
        used = ast.parse("client.get(timeout=2)").body[0].value
        change = {
            "param": "timeout",
            "kind": "Parameter was removed",
            "position": 0,
        }

        self.assertIsNone(_relevant(change, unused))
        self.assertEqual(_relevant(change, used), "high")


class PackageDiffSafetyTests(unittest.TestCase):
    def test_unknown_package_version_has_a_specific_error(self):
        package_diff.package_info.cache_clear()
        error = HTTPError("https://pypi.org", 404, "Not found", {}, None)
        with patch.object(package_diff, "fetch", side_effect=error):
            with self.assertRaisesRegex(ValueError, "not found on PyPI"):
                package_diff.package_info("unknown-package", "0.0.1")

    def test_wheel_extraction_rejects_traversal_entries(self):
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as wheel:
            wheel.writestr("../outside.py", "should_not_be_written = True")
        with tempfile.TemporaryDirectory() as temp_dir:
            package_dir = os.path.join(temp_dir, "package")
            os.makedirs(package_dir)
            with patch.object(package_diff, "package_info", return_value={
                "urls": [{"filename": "test.whl", "url": "https://example.invalid/test.whl"}],
            }), patch.object(package_diff, "fetch", return_value=data.getvalue()):
                with self.assertRaisesRegex(ValueError, "unsafe file path"):
                    package_diff._download("test-package", "1.0.0", package_dir)
            self.assertFalse(os.path.exists(os.path.join(temp_dir, "outside.py")))


class ReportBuilderTests(unittest.TestCase):
    def setUp(self):
        report_builder._cached_report.cache_clear()

    def test_groups_identical_api_changes_and_preserves_occurrence_locations(self):
        findings = [
            {
                "file": "a.py", "line": 4, "code": "from sample import old",
                "context": "from sample import old", "symbol": "sample.old",
                "change": "Public object was removed", "parameter": None,
                "status": "removed", "confidence": "high",
            },
            {
                "file": "b.py", "line": 9, "code": "from sample import old",
                "context": "from sample import old", "symbol": "sample.old",
                "change": "Public object was removed", "parameter": None,
                "status": "removed", "confidence": "high",
            },
        ]
        response = json.dumps({
            "fixes": {"0": "Use the new import.", "1": "Use the new import."},
            "replacements": {"0": "from sample import new", "1": "from sample import new"},
            "replacement_evidence": {
                "0": "The old import was removed.",
                "1": "The old import was removed.",
            },
            "behaviour_notes": [],
        })
        prompt = {}

        def generate(value):
            prompt["text"] = value
            return response

        with patch.object(report_builder, "_generate_explanation", side_effect=generate):
            result = report_builder._explain("sample", "1.0", "2.0", findings, "release notes")

        start = prompt["text"].index("FINDINGS:\n") + len("FINDINGS:\n")
        end = prompt["text"].index("\nCHANGELOG:")
        groups = json.loads(prompt["text"][start:end])
        self.assertEqual(len(groups), 1)
        self.assertEqual(
            [(item["id"], item["file"], item["line"]) for item in groups[0]["occurrences"]],
            [("0", "a.py", 4), ("1", "b.py", 9)],
        )
        self.assertEqual(result["replacements"]["0"], "from sample import new")
        self.assertEqual(result["replacements"]["1"], "from sample import new")
        self.assertEqual(
            result["replacement_evidence"]["1"],
            "The old import was removed.",
        )

    def test_invalid_model_json_is_retried_once(self):
        valid = json.dumps({"fixes": {}, "replacements": {}, "behaviour_notes": []})
        with patch.object(
            report_builder, "_generate_explanation",
            side_effect=["not JSON", valid],
        ) as generate:
            result = report_builder._explain("sample", "1.0", "2.0", [], "")
        self.assertEqual(result["fixes"], {})
        self.assertEqual(generate.call_count, 2)

    def test_report_counts_usages_and_only_keeps_high_confidence_replacements(self):
        findings = [
            {
                "file": "a.py", "line": 1, "column": 0, "code": "from sample import old",
                "context": "from sample import old", "symbol": "sample.old",
                "change": "Public object was removed", "parameter": None,
                "status": "removed", "confidence": "high",
            },
            {
                "file": "b.py", "line": 2, "column": 3, "code": "from sample import old",
                "context": "from sample import old", "symbol": "sample.old",
                "change": "Public object was removed", "parameter": None,
                "status": "removed", "confidence": "high",
            },
            {
                "file": "c.py", "line": 3, "column": 4, "code": "client.old()",
                "context": "client.old()", "symbol": "sample.Client.old",
                "change": "Public object was removed", "parameter": None,
                "status": "removed", "confidence": "possible",
            },
            {
                "file": "d.py", "line": 4, "column": 0, "code": "sample.read()",
                "context": "sample.read()", "symbol": "sample.read",
                "change": "No incompatible change detected.", "parameter": None,
                "status": "supported", "confidence": "high",
            },
        ]
        scan = {
            "findings": findings, "files_scanned": 4,
            "files_skipped": [], "total_usages": 4,
        }
        with patch.object(report_builder, "compare", return_value={}), \
                patch.object(report_builder, "find_usages", return_value=scan), \
                patch.object(report_builder, "fetch_changelog", return_value={
                    "url": "https://example.com/changes", "text": "release notes",
                    "truncated": False, "incomplete": False,
                }), \
                patch.object(report_builder, "_explain", return_value={
                    "fixes": {"0": "Import the replacement."},
                    "replacements": {
                        "0": "from sample import new",
                        "1": "unsafe",
                        "2": "also unsafe",
                    },
                    "replacement_evidence": {
                        "0": "release notes",
                        "1": "not in the release notes",
                        "2": "release notes",
                    },
                    "behaviour_notes": [],
                }):
            report = report_builder.build_report(".", "sample", "1.0", "2.0")

        self.assertEqual(report["summary"], {
            "total_usages": 4, "supported": 1, "deprecated": 0,
            "incompatible": 3, "unverified": 0,
        })
        self.assertEqual(report["findings"][0]["replacement_code"], "from sample import new")
        self.assertEqual(report["findings"][1]["replacement_code"], "")
        self.assertEqual(report["findings"][2]["replacement_code"], "")
        self.assertEqual(report["findings"][3]["replacement_code"], "")
        self.assertIn("PyPI wheel API comparison", report["findings"][0]["evidence"][0]["source"])
        self.assertEqual(
            report["findings"][0]["evidence"][1]["excerpt"],
            "release notes",
        )

    def test_final_report_cache_invalidates_when_source_changes(self):
        finding = {
            "file": "app.py", "line": 1, "column": 0,
            "code": "sample.read()", "context": "sample.read()",
            "symbol": "sample.read", "change": "No incompatible change detected.",
            "parameter": None, "status": "supported", "confidence": "high",
        }
        with tempfile.TemporaryDirectory() as repo:
            source = os.path.join(repo, "app.py")
            with open(source, "w", encoding="utf-8") as handle:
                handle.write("sample.read()\n")
            with patch.object(report_builder, "compare", return_value={}) as compare, \
                    patch.object(report_builder, "find_usages", return_value={
                        "findings": [finding], "files_scanned": 1,
                        "files_skipped": [], "total_usages": 1,
                    }), \
                    patch.object(report_builder, "fetch_changelog", return_value={
                        "url": None, "text": "", "truncated": False,
                        "incomplete": False,
                    }):
                report_builder.build_report(repo, "sample", "1.0", "2.0", use_llm=False)
                report_builder.build_report(repo, "sample", "1.0", "2.0", use_llm=False)
                self.assertEqual(compare.call_count, 1)
                with open(source, "w", encoding="utf-8") as handle:
                    handle.write("sample.read('changed')\n")
                report_builder.build_report(repo, "sample", "1.0", "2.0", use_llm=False)
                self.assertEqual(compare.call_count, 2)


class MigrationRouteTests(unittest.TestCase):
    def setUp(self):
        self.app = Flask(__name__)
        self.app.config.update(
            JWT_SECRET_KEY="migration-test-secret-at-least-32-bytes-long",
            JWT_ACCESS_TOKEN_EXPIRES=False,
        )
        JWTManager(self.app)
        self.app.register_blueprint(migration_route.migration_bp, url_prefix="/routes/migration")
        with self.app.app_context():
            self.token = create_access_token(identity="7")
        self.client = self.app.test_client()
        self.repository = {"id": 42, "user_id": 7, "name": "repo"}
        self.temp_dir = tempfile.TemporaryDirectory()
        os.mkdir(os.path.join(self.temp_dir.name, "repo"))

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_accepts_owned_repository_id_and_returns_report(self):
        with patch.object(migration_route, "get_repository_by_id", return_value=self.repository), \
                patch.object(migration_route, "CLONE_BASE_DIR", self.temp_dir.name), \
                patch.object(migration_route, "build_report", return_value={"findings": []}) as build:
            response = self.client.post(
                "/routes/migration/report",
                headers={"Authorization": f"Bearer {self.token}"},
                json={
                    "repository": 42, "package": "Pandas",
                    "current_version": "1.5.3", "target_version": "2.2.0",
                },
            )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["repository_id"], 42)
        self.assertEqual(response.json["repository"], "repo")
        build.assert_called_once_with(
            os.path.realpath(os.path.join(self.temp_dir.name, "repo")),
            "pandas", "1.5.3", "2.2.0",
        )

    def test_rejects_invalid_version_ranges(self):
        with patch.object(migration_route, "get_repository_by_id", return_value=self.repository):
            response = self.client.post(
                "/routes/migration/report",
                headers={"Authorization": f"Bearer {self.token}"},
                json={
                    "repository": 42, "package": "pandas",
                    "current_version": "2.2.0", "target_version": "1.5.3",
                },
            )
        self.assertEqual(response.status_code, 400)
        self.assertIn("newer", response.json["error"])

    def test_rejects_repository_id_owned_by_another_user(self):
        with patch.object(migration_route, "get_repository_by_id", return_value={
            "id": 42, "user_id": 8, "name": "repo",
        }), patch.object(migration_route, "build_report") as build:
            response = self.client.post(
                "/routes/migration/report",
                headers={"Authorization": f"Bearer {self.token}"},
                json={
                    "repository": 42, "package": "pandas",
                    "current_version": "1.5.3", "target_version": "2.2.0",
                },
            )
        self.assertEqual(response.status_code, 404)
        build.assert_not_called()

    def test_requires_authentication(self):
        response = self.client.post("/routes/migration/report", json={})
        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main()
