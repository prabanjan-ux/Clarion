"""No test may use the network or a real Gemini key."""
import io
import json
import os
import socket
import sys
import tempfile
import textwrap
import zipfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ["GEMINI_API_KEY"] = "test-key"
os.environ["JWT_SECRET_KEY"] = "migration-test-secret-at-least-32-bytes-long"
os.environ["STORAGE_BASE_DIR"] = tempfile.mkdtemp()

from fake_package import NEW, OLD  # noqa: E402
from services.migration import cache, evidence, jobs, net, package_diff  # noqa: E402


@pytest.fixture(autouse=True)
def isolate(tmp_path, monkeypatch, request):
    monkeypatch.setattr(cache, "STORAGE_BASE_DIR", str(tmp_path / "storage"))
    monkeypatch.setattr(jobs, "STORAGE_BASE_DIR", str(tmp_path / "storage"))
    if request.node.get_closest_marker("network"):
        return

    def offline(*args, **kwargs):
        raise AssertionError("A test tried to use the network")

    monkeypatch.setattr(socket, "getaddrinfo", offline)
    monkeypatch.setattr(socket, "create_connection", offline)


def make_wheel(files: dict) -> bytes:
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as wheel:
        for name, source in files.items():
            wheel.writestr(name, textwrap.dedent(source))
    return data.getvalue()


@pytest.fixture
def pypi(monkeypatch):
    """A fake PyPI serving two versions of acme-tools."""
    wheels = {"1.0.0": make_wheel(OLD), "2.0.0": make_wheel(NEW)}

    def fetch(url, extra_hosts=(), limit=net.MAX_BYTES):
        if url.endswith(".whl"):
            return wheels[url.rsplit("/", 1)[-1][:-4]]
        parts = url.removeprefix("https://pypi.org/pypi/").split("/")
        if parts[0] != "acme-tools" or (len(parts) == 3 and parts[1] not in wheels):
            raise net.NotFound("missing")
        version = parts[1] if len(parts) == 3 else "2.0.0"
        return json.dumps({
            "info": {"project_urls": {}},
            "releases": {v: [{"yanked": False}] for v in wheels},
            "urls": [{"filename": "acme-py3-none-any.whl", "size": len(wheels[version]),
                      "url": f"https://files.pythonhosted.org/{version}.whl"}],
        }).encode()

    monkeypatch.setattr(net, "fetch", fetch)
    return wheels


@pytest.fixture
def apis(pypi):
    return (package_diff.Api(package_diff.load_index("acme-tools", "1.0.0")),
            package_diff.Api(package_diff.load_index("acme-tools", "2.0.0")))


NOTES = {"sections": [{
    "type": "release_notes", "url": "https://github.com/acme/tools/releases/tag/2.0.0",
    "version": "2.0.0", "heading": "Behavior changes",
    "text": "- `Table.add` now copies its input instead of changing the table.\n"
            "- Changed how `strict=` is handled by `stable()`.",
}], "uncovered": [], "doc_links": {}, "warnings": []}


@pytest.fixture
def notes(monkeypatch):
    release = json.loads(json.dumps(NOTES))
    monkeypatch.setattr(evidence, "collect", lambda *args: release)
    return release


@pytest.fixture
def repo(tmp_path):
    def build(files: dict) -> str:
        root = tmp_path / "repo"
        for name, source in files.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(textwrap.dedent(source), encoding="utf-8")
        root.mkdir(exist_ok=True)
        return str(root)

    return build
