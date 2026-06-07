import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from backend.app.config import Settings
from backend.app.schemas import DraftResult, JobRecord, JobStatus, LanguageMode


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


class JobStore:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.db_path = settings.data_dir / "jobs.sqlite"
        self.settings.data_dir.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS jobs (
                    id TEXT PRIMARY KEY,
                    filename TEXT NOT NULL,
                    status TEXT NOT NULL,
                    progress INTEGER NOT NULL,
                    step TEXT NOT NULL,
                    language_mode TEXT NOT NULL,
                    asr_provider TEXT NOT NULL,
                    llm_provider TEXT NOT NULL,
                    error TEXT,
                    result_json TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )

    def create(
        self,
        job_id: str,
        filename: str,
        language_mode: LanguageMode,
        asr_provider: str,
        llm_provider: str,
    ) -> JobRecord:
        now = utc_now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO jobs (
                    id, filename, status, progress, step, language_mode,
                    asr_provider, llm_provider, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    filename,
                    JobStatus.pending,
                    0,
                    "Queued",
                    language_mode,
                    asr_provider,
                    llm_provider,
                    now,
                    now,
                ),
            )
        return self.get(job_id)

    def update(self, job_id: str, **fields: Any) -> JobRecord:
        fields["updated_at"] = utc_now()
        if "result" in fields and isinstance(fields["result"], DraftResult):
            fields["result_json"] = fields.pop("result").model_dump_json()
        assignments = ", ".join(f"{key}=?" for key in fields)
        values = list(fields.values())
        values.append(job_id)
        with self._connect() as conn:
            conn.execute(f"UPDATE jobs SET {assignments} WHERE id=?", values)
        return self.get(job_id)

    def get(self, job_id: str) -> JobRecord:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
        if row is None:
            raise KeyError(job_id)
        return self._row_to_record(row)

    def list(self) -> list[JobRecord]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM jobs ORDER BY created_at DESC").fetchall()
        return [self._row_to_record(row) for row in rows]

    def job_dir(self, job_id: str) -> Path:
        path = self.settings.data_dir / job_id
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _row_to_record(self, row: sqlite3.Row) -> JobRecord:
        result = None
        if row["result_json"]:
            result = DraftResult(**json.loads(row["result_json"]))
        return JobRecord(
            id=row["id"],
            filename=row["filename"],
            status=row["status"],
            progress=row["progress"],
            step=row["step"],
            language_mode=row["language_mode"],
            asr_provider=row["asr_provider"],
            llm_provider=row["llm_provider"],
            error=row["error"],
            result=result,
            created_at=row["created_at"],
            updated_at=row["updated_at"],
        )
