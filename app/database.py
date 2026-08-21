from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA = """
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    filename TEXT NOT NULL,
    file_hash TEXT NOT NULL UNIQUE,
    file_type TEXT NOT NULL,
    file_size INTEGER NOT NULL,
    page_count INTEGER NOT NULL DEFAULT 1,
    extraction_method TEXT NOT NULL,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    document_id INTEGER NOT NULL,
    summary_length TEXT NOT NULL CHECK(summary_length IN ('Short','Medium','Long')),
    summary TEXT NOT NULL,
    key_points_json TEXT NOT NULL,
    keywords_json TEXT NOT NULL,
    stats_json TEXT NOT NULL,
    suggestions_json TEXT NOT NULL,
    security_json TEXT NOT NULL,
    extracted_text TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY(document_id) REFERENCES documents(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_documents_created_at
ON documents(created_at DESC);

CREATE INDEX IF NOT EXISTS idx_analyses_document_id
ON analyses(document_id);

CREATE INDEX IF NOT EXISTS idx_analyses_created_at
ON analyses(created_at DESC);
"""


def get_database_path() -> Path:
    """
    Return the appropriate SQLite location.

    Local development:
        data/documind.db

    Vercel:
        /tmp/documind.db

    Vercel's deployed filesystem is not intended for persistent
    application data, while /tmp is writable during a function's
    lifetime.
    """

    # Vercel sets this environment variable automatically.
    if os.getenv("VERCEL"):
        return Path("/tmp/documind.db")

    # Local development.
    base_dir = Path(__file__).resolve().parent.parent
    return base_dir / "data" / "documind.db"


class DocumentDB:
    def __init__(self, path: Path | None = None):
        self.path = Path(path) if path else get_database_path()

        # Make sure the directory exists.
        self.path.parent.mkdir(parents=True, exist_ok=True)

        self.initialize()

    @contextmanager
    def connect(self):
        conn = sqlite3.connect(
            self.path,
            timeout=10,
            check_same_thread=False,
        )

        conn.row_factory = sqlite3.Row

        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def initialize(self):
        with self.connect() as conn:
            # WAL is useful locally, but avoid it on Vercel's
            # temporary serverless filesystem.
            if os.getenv("VERCEL"):
                conn.execute("PRAGMA journal_mode=DELETE;")
            else:
                conn.execute("PRAGMA journal_mode=WAL;")

            conn.execute("PRAGMA foreign_keys=ON;")
            conn.executescript(SCHEMA)

    def upsert_document(
        self,
        *,
        filename: str,
        file_hash: str,
        file_type: str,
        file_size: int,
        page_count: int,
        extraction_method: str,
    ) -> int:

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")

        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO documents
                (
                    filename,
                    file_hash,
                    file_type,
                    file_size,
                    page_count,
                    extraction_method,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)

                ON CONFLICT(file_hash) DO UPDATE SET
                    filename=excluded.filename,
                    file_type=excluded.file_type,
                    file_size=excluded.file_size,
                    page_count=excluded.page_count,
                    extraction_method=excluded.extraction_method
                """,
                (
                    filename,
                    file_hash,
                    file_type,
                    file_size,
                    page_count,
                    extraction_method,
                    now,
                ),
            )

            row = conn.execute(
                """
                SELECT id
                FROM documents
                WHERE file_hash=?
                """,
                (file_hash,),
            ).fetchone()

            return int(row["id"])

    def add_analysis(
        self,
        document_id: int,
        result: dict[str, Any],
        summary_length: str,
    ) -> int:

        now = datetime.now(timezone.utc).isoformat(timespec="seconds")

        with self.connect() as conn:
            cur = conn.execute(
                """
                INSERT INTO analyses
                (
                    document_id,
                    summary_length,
                    summary,
                    key_points_json,
                    keywords_json,
                    stats_json,
                    suggestions_json,
                    security_json,
                    extracted_text,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    document_id,
                    summary_length,
                    result["summary"],
                    json.dumps(result["key_points"]),
                    json.dumps(result["keywords"]),
                    json.dumps(result["stats"]),
                    json.dumps(result["suggestions"]),
                    json.dumps(result["security"]),
                    result["safe_text"],
                    now,
                ),
            )

            return int(cur.lastrowid)

    def recent(self, limit: int = 8):
        with self.connect() as conn:
            rows = conn.execute(
                """
                SELECT
                    a.id,
                    d.filename,
                    d.file_type,
                    d.page_count,
                    a.summary_length,
                    a.summary,
                    a.key_points_json,
                    a.keywords_json,
                    a.stats_json,
                    a.suggestions_json,
                    a.security_json,
                    a.extracted_text,
                    a.created_at

                FROM analyses a

                JOIN documents d
                    ON d.id=a.document_id

                ORDER BY a.id DESC

                LIMIT ?
                """,
                (limit,),
            ).fetchall()

            return [dict(row) for row in rows]

    def get_analysis(self, analysis_id: int):
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT
                    a.id,
                    d.filename,
                    d.file_type,
                    d.page_count,
                    a.summary_length,
                    a.summary,
                    a.key_points_json,
                    a.keywords_json,
                    a.stats_json,
                    a.suggestions_json,
                    a.security_json,
                    a.extracted_text,
                    a.created_at

                FROM analyses a

                JOIN documents d
                    ON d.id=a.document_id

                WHERE a.id=?
                """,
                (analysis_id,),
            ).fetchone()

            return dict(row) if row else None

    def delete_analysis(self, analysis_id: int):
        with self.connect() as conn:
            conn.execute(
                """
                DELETE FROM analyses
                WHERE id=?
                """,
                (analysis_id,),
            )

    def clear_history(self):
        with self.connect() as conn:
            conn.execute(
                """
                DELETE FROM analyses
                """
            )

            conn.execute(
                """
                DELETE FROM documents
                WHERE id NOT IN (
                    SELECT DISTINCT document_id
                    FROM analyses
                )
                """
            )

    def count(self) -> int:
        with self.connect() as conn:
            row = conn.execute(
                """
                SELECT COUNT(*) AS c
                FROM analyses
                """
            ).fetchone()

            return int(row["c"])
