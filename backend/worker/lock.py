"""File lock: only one worker at a time, and the API knows whether it is running."""

import fcntl
from contextlib import contextmanager

from backend import db


def _file():
    db.DB_FILE.parent.mkdir(parents=True, exist_ok=True)
    return open(db.DB_FILE.with_suffix(".lock"), "a")


@contextmanager
def hold():
    with _file() as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("A worker is already running.") from None
        yield


def worker_active() -> bool:
    with _file() as f:
        try:
            fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        return False
