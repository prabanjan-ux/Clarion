# backend/services/github_service.py
import os
import re
import shutil
import subprocess
from typing import Tuple

from config import CLONE_BASE_DIR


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


def clone_repository(github_url: str) -> Tuple[bool, str]:
    """
    Clones a public GitHub repository into CLONE_BASE_DIR.

    Returns
    -------
    (True, repository_name) on success
    (False, error_message) on failure
    """
    try:
        repository_name = _extract_repo_name(github_url)
    except ValueError as e:
        return False, str(e)

    destination_path = os.path.join(CLONE_BASE_DIR, repository_name)

    os.makedirs(CLONE_BASE_DIR, exist_ok=True)

    # If it's already been cloned, remove the stale copy and re-clone fresh.
    if os.path.exists(destination_path):
        try:
            shutil.rmtree(destination_path)
        except OSError as e:
            return False, f"Failed to remove existing clone: {e}"

    try:
        subprocess.run(
            [
                "git",
                "clone",
                "--depth", "1",   # shallow clone — we only need the latest snapshot
                github_url,
                destination_path,
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=120,
        )
    except subprocess.CalledProcessError as e:
        return False, f"Git clone failed: {e.stderr.strip() or e.stdout.strip()}"
    except subprocess.TimeoutExpired:
        return False, "Git clone timed out after 120 seconds."
    except FileNotFoundError:
        return False, "git is not installed or not available on PATH."

    return True, repository_name