"""Small SQLite ownership store for bridge-created generations."""
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from contextlib import contextmanager

DEFAULT_DB = Path(__file__).resolve().parents[3] / "data" / "bridge.sqlite3"


class OwnershipStore:
    def __init__(self, path: str | None = None):
        self.path = Path(path or os.getenv("BRIDGE_DB_PATH") or DEFAULT_DB)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS generations (
                    generation_id TEXT PRIMARY KEY,
                    owner_subject TEXT NOT NULL,
                    profile_id TEXT NOT NULL,
                    language TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
            """)
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_generations_owner "
                "ON generations(owner_subject, created_at)"
            )
            db.execute("""
                CREATE TABLE IF NOT EXISTS generation_attempts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_subject TEXT NOT NULL,
                    attempted_at TEXT NOT NULL
                )
            """)
            db.execute(
                "CREATE INDEX IF NOT EXISTS idx_attempts_owner_time "
                "ON generation_attempts(owner_subject, attempted_at)"
            )

    @contextmanager
    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            yield db
            db.commit()
        finally:
            db.close()

    def add_generation(self, generation_id: str, owner: str, profile_id: str, language: str):
        with self._connect() as db:
            db.execute(
                "INSERT INTO generations(generation_id, owner_subject, profile_id, language) "
                "VALUES (?, ?, ?, ?)",
                (generation_id, owner, profile_id, language),
            )


    def allow_generation_attempt(self, owner: str, *, per_minute: int = 5, per_day: int = 50) -> bool:
        now = datetime.now(timezone.utc)
        minute_ago = (now - timedelta(minutes=1)).isoformat()
        day_ago = (now - timedelta(days=1)).isoformat()
        with self._connect() as db:
            # Serialize count-and-insert so concurrent requests cannot bypass limits.
            db.execute("BEGIN IMMEDIATE")
            recent_minute = db.execute(
                "SELECT COUNT(*) FROM generation_attempts WHERE owner_subject=? AND attempted_at>=?",
                (owner, minute_ago),
            ).fetchone()[0]
            recent_day = db.execute(
                "SELECT COUNT(*) FROM generation_attempts WHERE owner_subject=? AND attempted_at>=?",
                (owner, day_ago),
            ).fetchone()[0]
            if recent_minute >= per_minute or recent_day >= per_day:
                return False
            db.execute(
                "INSERT INTO generation_attempts(owner_subject, attempted_at) VALUES (?, ?)",
                (owner, now.isoformat()),
            )
            return True

    def owns_generation(self, generation_id: str, owner: str) -> bool:
        with self._connect() as db:
            row = db.execute(
                "SELECT 1 FROM generations WHERE generation_id=? AND owner_subject=?",
                (generation_id, owner),
            ).fetchone()
            return row is not None
