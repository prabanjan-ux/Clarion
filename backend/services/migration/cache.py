"""Versioned JSON cache on disk with atomic writes."""
import gzip
import hashlib
import json
import os
import tempfile
import time

from config import STORAGE_BASE_DIR

CACHE_VERSION = 1


def _path(namespace: str, key: tuple) -> str:
    digest = hashlib.sha256(json.dumps([CACHE_VERSION, *key]).encode()).hexdigest()
    return os.path.join(STORAGE_BASE_DIR, "migration_cache", namespace, f"{digest}.json.gz")


def replace_file(source: str, destination: str) -> None:
    """os.replace that waits out Windows, which refuses while the file is open."""
    for attempt in range(20):
        try:
            os.replace(source, destination)
            return
        except PermissionError:
            if attempt == 19:
                raise
            time.sleep(0.05)


def get(namespace: str, *key):
    try:
        with gzip.open(_path(namespace, key), "rt", encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError, EOFError):
        return None


def put(namespace: str, value, *key) -> None:
    path = _path(namespace, key)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    os.close(descriptor)
    try:
        with gzip.open(temporary, "wt", encoding="utf-8", compresslevel=4) as handle:
            json.dump(value, handle)
        replace_file(temporary, path)
    finally:
        if os.path.exists(temporary):
            os.remove(temporary)
