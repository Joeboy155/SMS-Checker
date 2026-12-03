import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path


DB_PATH = Path(__file__).resolve().parent / "data" / "sms_records.sqlite3"


def initialize_database(db_path: str | Path = DB_PATH) -> None:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=10)) as connection:
        with connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS sms_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    message TEXT NOT NULL,
                    label TEXT NOT NULL CHECK (label IN ('scam', 'trust')),
                    confidence REAL NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_sms_records_created_at "
                "ON sms_records (created_at DESC)"
            )
            connection.execute(
                "CREATE INDEX IF NOT EXISTS idx_sms_records_label_created_at "
                "ON sms_records (label, created_at DESC)"
            )


def save_message(
    message: str,
    label: str,
    confidence: float,
    db_path: str | Path = DB_PATH,
) -> int:
    if label not in {"scam", "trust"}:
        raise ValueError("label must be 'scam' or 'trust'")
    if not 0 <= confidence <= 1:
        raise ValueError("confidence must be between 0 and 1")

    with closing(sqlite3.connect(db_path, timeout=10)) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO sms_records (message, label, confidence, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    message,
                    label,
                    confidence,
                    datetime.now(timezone.utc).isoformat(timespec="seconds"),
                ),
            )
            return int(cursor.lastrowid)


def get_counts(db_path: str | Path = DB_PATH) -> dict[str, int]:
    with closing(sqlite3.connect(db_path, timeout=10)) as connection:
        total, scam, trust = connection.execute(
            """
            SELECT COUNT(*),
                   COALESCE(SUM(label = 'scam'), 0),
                   COALESCE(SUM(label = 'trust'), 0)
            FROM sms_records
            """
        ).fetchone()
    return {"total": total, "scam": scam, "trust": trust}


def get_messages(
    label: str | None = None,
    search: str = "",
    limit: int = 100,
    db_path: str | Path = DB_PATH,
) -> list[dict[str, object]]:
    if label not in {None, "scam", "trust"}:
        raise ValueError("label must be None, 'scam', or 'trust'")
    if limit < 1:
        raise ValueError("limit must be positive")

    conditions = []
    parameters: list[object] = []
    if label is not None:
        conditions.append("label = ?")
        parameters.append(label)
    if search:
        conditions.append("message LIKE ?")
        parameters.append(f"%{search}%")
    where_clause = f"WHERE {' AND '.join(conditions)}" if conditions else ""
    parameters.append(limit)

    with closing(sqlite3.connect(db_path, timeout=10)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            f"""
            SELECT id, message, label, confidence, created_at
            FROM sms_records
            {where_clause}
            ORDER BY created_at DESC, id DESC
            LIMIT ?
            """,
            parameters,
        ).fetchall()
    return [dict(row) for row in rows]
