"""Background report jobs: a thread pool and one JSON state file per job."""
import json
import logging
import os
import re
import tempfile
import threading
import uuid
from concurrent.futures import ThreadPoolExecutor

from config import MIGRATION_MAX_JOBS_PER_USER, STORAGE_BASE_DIR
from services.migration.cache import replace_file
from services.migration.errors import MigrationError

log = logging.getLogger(__name__)
_executor = ThreadPoolExecutor(max_workers=2, thread_name_prefix="migration")
_lock = threading.Lock()
_files = threading.Lock()  # a state file is never read while it is being replaced
_active: dict[str, int] = {}  # report_id -> user_id, this process only
REPORT_ID = re.compile(r"[0-9a-f]{32}")


class TooManyJobs(MigrationError):
    status = 429


def _path(report_id: str) -> str:
    return os.path.join(STORAGE_BASE_DIR, "migration_jobs", f"{report_id}.json")


def _write(state: dict) -> None:
    path = _path(state["report_id"])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(dir=os.path.dirname(path), suffix=".tmp")
    with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
        json.dump(state, handle)
    with _files:
        replace_file(temporary, path)


def _read(report_id: str) -> dict:
    with _files, open(_path(report_id), encoding="utf-8") as handle:
        return json.load(handle)


def submit(user_id: int, request: dict, work) -> str:
    """Queue `work(progress)`; it returns the report fields."""
    with _lock:
        if sum(owner == user_id for owner in _active.values()) >= MIGRATION_MAX_JOBS_PER_USER:
            raise TooManyJobs("You already have the maximum number of reports running.")
        report_id = uuid.uuid4().hex
        _active[report_id] = user_id
    state = {"report_id": report_id, "user_id": user_id, "status": "queued", "stage": None,
             "error": None, **request}
    _write(state)

    def run():
        def progress(stage):
            state.update(status="running", stage=stage)
            _write(state)

        try:
            state.update(work(progress), status="completed", error=None)
        except MigrationError as error:
            state.update(status="failed", error=str(error))
        except Exception:
            log.exception("Migration report %s failed", report_id)
            state.update(status="failed", error="The report could not be built.")
        finally:
            try:
                _write(state)
            finally:
                with _lock:
                    _active.pop(report_id, None)

    _executor.submit(run)
    return report_id


def load(report_id: str, user_id: int) -> dict | None:
    if not REPORT_ID.fullmatch(report_id):
        return None
    try:
        state = _read(report_id)
    except (OSError, ValueError):
        return None
    if state.get("user_id") != user_id:
        return None
    if state["status"] in ("queued", "running"):
        with _lock:
            alive = report_id in _active
        if not alive:
            # Either it finished between the read and this check, or the server restarted
            state = _read(report_id)
            if state["status"] in ("queued", "running"):
                state.update(status="failed", error="The server restarted. Run the report again.")
    return state
