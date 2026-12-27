# backend/services/github_service.py
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from typing import Tuple

from config import CLONE_BASE_DIR
from models.repository import get_or_create_repository


def _extract_repo_name(github_url: str) -> str:
    """
    Turns https://github.com/user/repo(.git) into 'repo'.
    """
    cleaned = github_url.rstrip("/")
    if cleaned.endswith(".git"):
        cleaned = cleaned[:-4]

    name = cleaned.split("/")[-1]

    # Keep it filesystem-safe.
    name = re.sub(r"[^a-zA-Z0-9_-]", "_", name)

    if not name:
        raise ValueError("Could not determine a repository name from the URL.")

    return name


def _handle_remove_readonly(func, path, exc_info):
    """
    Git marks pack/index files inside .git/objects/pack/ as read-only,
    which causes shutil.rmtree() to raise WinError 5 on Windows.
    """
    os.chmod(path, stat.S_IWRITE)
    func(path)


def _rmtree(path: str) -> None:
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_handle_remove_readonly)
    else:
        shutil.rmtree(path, onerror=_handle_remove_readonly)


def clone_path(user_id: int, repository_id: int) -> str:
    """Where one user's copy of one repository lives."""
    return os.path.join(CLONE_BASE_DIR, str(int(user_id)), str(int(repository_id)))


def clone_repository(github_url: str, user_id: int) -> Tuple[bool, str, int | None]:
    """
    Clones a public GitHub repository into the user's own folder for it.

    Returns
    -------
    (True, repository_name, repository_id) on success
    (False, error_message, None) on failure
    """
    try:
        repository_name = _extract_repo_name(github_url)
    except ValueError as e:
        return False, str(e), None

    # Clone into a private staging folder first, so a failed clone changes nothing.
    staging_root = os.path.join(CLONE_BASE_DIR, ".staging")
    os.makedirs(staging_root, exist_ok=True)
    staging = tempfile.mkdtemp(dir=staging_root)

    try:
        try:
            subprocess.run(
                [
                    "git",
                    "clone",
                    "--depth", "1",   # shallow clone — we only need the latest snapshot
                    github_url,
                    staging,
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
        except subprocess.CalledProcessError as e:
            return False, f"Git clone failed: {e.stderr.strip() or e.stdout.strip()}", None
        except subprocess.TimeoutExpired:
            return False, "Git clone timed out after 120 seconds.", None
        except FileNotFoundError:
            return False, "git is not installed or not available on PATH.", None

        repository_id = get_or_create_repository(user_id, repository_name, github_url)
        destination = clone_path(user_id, repository_id)
        os.makedirs(os.path.dirname(destination), exist_ok=True)
        try:
            if os.path.exists(destination):
                _rmtree(destination)
            os.replace(staging, destination)
        except OSError as e:
            return False, f"Failed to replace the existing clone: {e}", None
        return True, repository_name, repository_id
    finally:
        if os.path.exists(staging):
            _rmtree(staging)
