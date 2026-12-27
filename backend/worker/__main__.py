"""Worker loop: `python -m backend.worker`.

Watches leads/ and computes pending runs one by one.
"""

import subprocess
import sys
import time

from sqlalchemy import select, update

from backend import db, loading
from backend.corpus.access import fingerprint
from backend.models import Run, now
from backend.worker import lock

PAUSE = 0.5  # seconds between two reads of the queue
MAX_DURATION = 3600  # seconds per run


def code_version() -> str | None:
    """Current commit, followed by "+" if the computing code has uncommitted changes."""

    def git(*arguments):
        return subprocess.run(
            ["git", *arguments], cwd=db.ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()

    try:
        return git("rev-parse", "HEAD") + (
            "+" if git("status", "--porcelain", "--", "backend", "leads", "features") else ""
        )
    except (OSError, subprocess.CalledProcessError):
        return None


def fail_running(message: str, *conditions) -> int:
    with db.open_session() as session, session.begin():
        return session.execute(
            update(Run)
            .where(Run.state == "running", *conditions)
            .values(state="error", error=message, finished_at=now())
        ).rowcount


def claim() -> int | None:
    """Moves the oldest request to "running"."""
    with db.open_session() as session, session.begin():
        following = (
            select(Run.id).where(Run.state == "pending").order_by(Run.id).limit(1).scalar_subquery()
        )
        if session.scalar(select(following)) is None:
            return None
        return session.scalar(
            update(Run)
            .where(Run.id == following)
            .values(
                state="running",
                started_at=now(),
                git_commit=code_version(),
                corpus_fingerprint=fingerprint(session),
            )
            .returning(Run.id)
        )


def compute(run_id: int) -> None:
    start = time.monotonic()
    message = "Le calcul s'est arrêté sans donner de résultat"
    try:
        finished = subprocess.run(
            [sys.executable, "-m", "backend.worker.execute", str(run_id)],
            cwd=db.ROOT,
            timeout=MAX_DURATION,
            check=False,
        )
        message += f" (code {finished.returncode})."
    except subprocess.TimeoutExpired:
        message = f"Calcul arrêté : plus de {MAX_DURATION} secondes."
    fail_running(message, Run.id == run_id)
    with db.open_session() as session:
        run = session.get_one(Run, run_id)
        print(
            f"{run.lead.slug} #{run_id}: {run.state} ({time.monotonic() - start:.1f} s)",
            flush=True,
        )


def loop() -> None:
    times: dict[str, float] = {}
    while True:
        current = {f.stem: f.stat().st_mtime for f in loading.lead_files()}
        changed = [slug for slug, mtime in current.items() if times.get(slug) != mtime]
        times = current
        if changed:
            with db.open_session() as session, session.begin():
                errors = loading.sync_all(session, changed)
            for slug in changed:
                print(f"lead {slug}: {errors.get(slug, 'loaded')}", flush=True)
        if (run_id := claim()) is None:
            time.sleep(PAUSE)
        else:
            compute(run_id)


if __name__ == "__main__":
    with lock.hold():
        if n := fail_running("Calcul interrompu : le worker s'est arrêté."):
            print(f"{n} interrupted run(s) marked as failed")
        print("Worker ready", flush=True)
        try:
            loop()
        except KeyboardInterrupt:
            print("Worker stopped")
