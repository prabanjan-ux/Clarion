"""Routes, jobs, ownership and hostile input."""
import os
import threading
import time
from urllib.request import Request

import pytest
from flask import Flask
from flask_jwt_extended import JWTManager, create_access_token

from conftest import make_wheel
from models import repository as repository_model
from routes import migration as route
from services import github_service
from services.migration import jobs, net, package_diff
from services.migration.errors import UnsupportedPackage, UpstreamError


@pytest.fixture
def client(tmp_path, monkeypatch):
    app = Flask(__name__)
    app.config["JWT_SECRET_KEY"] = os.environ["JWT_SECRET_KEY"]
    JWTManager(app)
    app.register_blueprint(route.migration_bp, url_prefix="/routes/migration")
    with app.app_context():
        tokens = {u: {"Authorization": f"Bearer {create_access_token(identity=u)}"}
                  for u in ("7", "8")}
    (tmp_path / "clone").mkdir()
    monkeypatch.setattr(route, "get_repository_by_id",
                        lambda i: {"id": 12, "user_id": 7, "name": "r"} if i == 12 else None)
    monkeypatch.setattr(route, "clone_path", lambda u, r: str(tmp_path / "clone"))
    monkeypatch.setattr(route, "validate_request", lambda p, c, t: (p.lower(), c, t))
    jobs._active.clear()
    http = app.test_client()
    http.tokens = tokens
    return http


BODY = {"repository_id": 12, "package": "Pandas", "current_version": "1.5.3",
        "target_version": "2.2.0"}


def post(client, user="7", **changes):
    return client.post("/routes/migration/reports", json={**BODY, **changes},
                       headers=client.tokens[user])


def wait(client, report_id, user="7"):
    for _ in range(200):
        response = client.get(f"/routes/migration/reports/{report_id}", headers=client.tokens[user])
        if response.status_code != 200 or response.json["status"] in ("completed", "failed"):
            return response
        time.sleep(0.02)
    raise AssertionError("job did not finish")


def test_auth_ownership_and_validation(client):
    assert client.post("/routes/migration/reports", json=BODY).status_code == 401
    assert client.get("/routes/migration/reports/" + "0" * 32).status_code == 401
    assert post(client, "8").status_code == 404
    assert post(client, repository_id=99).status_code == 404
    for bad in ({"repository_id": "12"}, {"package": "../x"}, {"current_version": ""}):
        assert post(client, **bad).status_code == 400


def test_job_lifecycle_and_owner_only(client, monkeypatch):
    release = threading.Event()

    def build(path, package, current, target, progress):
        progress("scan")
        release.wait(5)
        return {"summary": {}, "rules": [], "evidence": [], "skipped_files": [],
                "warnings": [], "markdown": "# ok"}

    monkeypatch.setattr(route, "build_report", build)
    first = post(client)
    assert first.status_code == 202 and first.json["status"] == "queued"
    assert post(client).status_code == 202
    assert post(client).status_code == 429
    release.set()
    done = wait(client, first.json["report_id"]).json
    assert done["status"] == "completed" and done["package"] == "pandas" and "user_id" not in done
    assert wait(client, first.json["report_id"], "8").status_code == 404
    assert client.get("/routes/migration/reports/..%2F..%2Fx",
                      headers=client.tokens["7"]).status_code == 404


def test_job_failure_and_restart(client, monkeypatch):
    def build(*args, **kwargs):
        raise UpstreamError("PyPI is down")

    monkeypatch.setattr(route, "build_report", build)
    failed = wait(client, post(client).json["report_id"]).json
    assert failed["status"] == "failed" and failed["error"] == "PyPI is down"
    jobs._write({"report_id": "a" * 32, "user_id": 7, "status": "running", "package": "p",
                 "current_version": "1", "target_version": "2"})
    assert "restarted" in wait(client, "a" * 32).json["error"]


def test_unsupported_package_and_upstream_status_codes(client, monkeypatch):
    for error, status in ((UnsupportedPackage("no wheel"), 422), (UpstreamError("down"), 502)):
        def validate(*args, error=error):
            raise error
        monkeypatch.setattr(route, "validate_request", validate)
        assert post(client).status_code == status


def test_validate_request(pypi):
    assert package_diff.validate_request("Acme_Tools", "1.0.0", "2.0.0")[0] == "acme-tools"
    for current, target in (("2.0.0", "1.0.0"), ("x", "2.0.0"), ("1.0.0", "9.9")):
        with pytest.raises(ValueError):
            package_diff.validate_request("acme-tools", current, target)
    with pytest.raises(UnsupportedPackage):
        package_diff.choose_wheel({"urls": [{"filename": "p.tar.gz"}]}, "p", "1")


@pytest.mark.parametrize("name", ["../outside.py", "/abs.py", "a\\..\\b.py", "c:/x.py"])
def test_unsafe_wheel_paths(tmp_path, name):
    with pytest.raises(UnsupportedPackage, match="unsafe"):
        package_diff.extract_wheel(make_wheel({name: "x = 1"}), str(tmp_path / "out"))
    assert not (tmp_path / "outside.py").exists()


class _Response:
    def __init__(self, data):
        self.data = data

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size):
        return self.data[:size]


def test_oversized_download(monkeypatch):
    monkeypatch.setattr(net, "public_address", lambda host: "93.184.216.34")
    monkeypatch.setattr(net, "_open", lambda request, hosts: _Response(b"x" * 100))
    with pytest.raises(UpstreamError, match="larger"):
        net.fetch("https://pypi.org/x", limit=10)


def test_refused_urls_and_redirect_to_private_address(monkeypatch):
    for url in ("http://pypi.org/x", "https://evil.example/x", "https://pypi.org:8443/x",
                "https://user@pypi.org/x"):
        with pytest.raises(UpstreamError):
            net.fetch(url)
    monkeypatch.setattr(net.socket, "getaddrinfo",
                        lambda *a, **k: [(0, 0, 0, "", ("127.0.0.1", 443))])
    with pytest.raises(UpstreamError, match="private"):
        net.fetch("https://pypi.org/x")
    handler = net._Redirects({"docs.example.org"})
    with pytest.raises(UpstreamError, match="private"):
        handler.redirect_request(Request("https://pypi.org/x"), None, 302, "", {},
                                 "https://docs.example.org/objects.inv")


def test_same_named_repositories_from_two_users_do_not_collide(tmp_path, monkeypatch):
    monkeypatch.setattr(github_service, "CLONE_BASE_DIR", str(tmp_path / "clones"))
    monkeypatch.setattr(repository_model, "STORAGE_BASE_DIR", str(tmp_path / "registry"))

    def git(command, **kwargs):
        with open(os.path.join(command[-1], "origin.txt"), "w") as handle:
            handle.write(command[-2])

    monkeypatch.setattr(github_service.subprocess, "run", git)
    ok1, name1, id1 = github_service.clone_repository("https://github.com/alice/app", 1)
    ok2, name2, id2 = github_service.clone_repository("https://github.com/bob/app", 2)
    assert ok1 and ok2 and name1 == name2 == "app" and id1 != id2
    for user, repo_id, owner in ((1, id1, "alice"), (2, id2, "bob")):
        with open(os.path.join(github_service.clone_path(user, repo_id), "origin.txt")) as handle:
            assert owner in handle.read()
    # re-cloning a different project of the same name updates the record
    assert github_service.clone_repository("https://github.com/carol/app", 1)[2] == id1
    assert repository_model.get_repository_by_id(id1)["source_url"].endswith("carol/app")


def test_replacing_a_file_retries_while_windows_holds_it_open(tmp_path, monkeypatch):
    from services.migration import cache
    real, attempts = os.replace, []

    def busy(source, destination):
        attempts.append(1)
        if len(attempts) < 3:
            raise PermissionError("in use")
        real(source, destination)

    monkeypatch.setattr(cache.os, "replace", busy)
    (tmp_path / "new").write_text("x")
    cache.replace_file(str(tmp_path / "new"), str(tmp_path / "old"))
    assert (tmp_path / "old").read_text() == "x" and len(attempts) == 3
