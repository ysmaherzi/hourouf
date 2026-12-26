"""Verrou de fichier : un seul worker à la fois, et l'API sait s'il tourne."""

import fcntl
from contextlib import contextmanager

from backend import base


def _fichier():
    base.FICHIER_BASE.parent.mkdir(parents=True, exist_ok=True)
    return open(base.FICHIER_BASE.with_suffix(".verrou"), "a")


@contextmanager
def tenir():
    with _fichier() as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise SystemExit("Un worker tourne déjà.") from None
        yield


def worker_actif() -> bool:
    with _fichier() as f:
        try:
            fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
        return False
