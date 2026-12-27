# backend/models/repository.py
"""
repository.py

Local JSON-backed repository metadata store under STORAGE_BASE_DIR.
"""
import json
import os
import threading
from datetime import datetime, timezone

from config import STORAGE_BASE_DIR

_LOCK = threading.Lock()


def _registry_path() -> str:
    return os.path.join(STORAGE_BASE_DIR, "repositories.json")


def _load_unlocked() -> dict:
    path = _registry_path()
    if not os.path.exists(path):
        return {"next_id": 1, "repositories": []}
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _save_unlocked(data: dict) -> None:
    os.makedirs(STORAGE_BASE_DIR, exist_ok=True)
    path = _registry_path()
    tmp_path = f"{path}.tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp_path, path)


def get_or_create_repository(user_id: int, name: str, source_url: str | None) -> int:
    """
    Upserts a repository record scoped to this user, returns its id.
    """
    with _LOCK:
        data = _load_unlocked()
        for repo in data["repositories"]:
            if repo["user_id"] == user_id and repo["name"] == name:
                if source_url and repo.get("source_url") != source_url:
                    repo["source_url"] = source_url
                    _save_unlocked(data)
                return repo["id"]

        repo_id = data["next_id"]
        data["next_id"] = repo_id + 1
        data["repositories"].append({
            "id": repo_id,
            "user_id": user_id,
            "name": name,
            "source_url": source_url,
            "is_public": False,
            "indexed_at": None,
        })
        _save_unlocked(data)
        return repo_id


def get_repository_by_user_and_name(user_id: int, name: str) -> dict | None:
    with _LOCK:
        data = _load_unlocked()
        for repo in data["repositories"]:
            if repo["user_id"] == user_id and repo["name"] == name:
                return dict(repo)
        return None


def get_repository_by_id(repository_id: int) -> dict | None:
    with _LOCK:
        data = _load_unlocked()
        for repo in data["repositories"]:
            if repo["id"] == repository_id:
                return dict(repo)
        return None


def mark_repository_indexed(repository_id: int) -> None:
    with _LOCK:
        data = _load_unlocked()
        for repo in data["repositories"]:
            if repo["id"] == repository_id:
                repo["indexed_at"] = datetime.now(timezone.utc).isoformat()
                _save_unlocked(data)
                return


def list_repositories_for_user(user_id: int) -> list[dict]:
    with _LOCK:
        data = _load_unlocked()
        repos = [dict(r) for r in data["repositories"] if r["user_id"] == user_id]
        repos.sort(key=lambda r: r["id"], reverse=True)
        return repos


def get_public_repository() -> dict | None:
    with _LOCK:
        data = _load_unlocked()
        for repo in data["repositories"]:
            if repo.get("is_public"):
                return dict(repo)
        return None


def delete_repository_record(repository_id: int) -> None:
    with _LOCK:
        data = _load_unlocked()
        repositories = [
            repo for repo in data["repositories"] if repo["id"] != repository_id
        ]
        if len(repositories) != len(data["repositories"]):
            data["repositories"] = repositories
            _save_unlocked(data)
