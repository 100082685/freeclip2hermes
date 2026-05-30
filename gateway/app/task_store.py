"""SQLite 任务持久化 —— 轻量封装，不引入 ORM。"""

import sqlite3
import os
from datetime import datetime, timezone
from typing import Optional

from app.models import RiskLevel

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "tasks.db")


def _ensure_dir() -> None:
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)


def _get_conn() -> sqlite3.Connection:
    _ensure_dir()
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """创建表（幂等）。"""
    conn = _get_conn()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            task_id      TEXT PRIMARY KEY,
            request_id   TEXT NOT NULL,
            tool         TEXT NOT NULL,
            action       TEXT NOT NULL,
            status       TEXT NOT NULL DEFAULT 'pending',
            risk         TEXT NOT NULL,
            reply        TEXT,
            created_at   TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def create_task(
    task_id: str,
    request_id: str,
    tool: str,
    action: str,
    risk: RiskLevel,
    status: str = "pending",
    reply: Optional[str] = None,
) -> None:
    conn = _get_conn()
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO tasks (task_id, request_id, tool, action, status, risk, reply, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (task_id, request_id, tool, action, status, risk.value, reply, now),
    )
    conn.commit()
    conn.close()


def update_task(task_id: str, status: str, reply: Optional[str] = None) -> None:
    conn = _get_conn()
    if reply is not None:
        conn.execute(
            "UPDATE tasks SET status = ?, reply = ? WHERE task_id = ?",
            (status, reply, task_id),
        )
    else:
        conn.execute(
            "UPDATE tasks SET status = ? WHERE task_id = ?",
            (status, task_id),
        )
    conn.commit()
    conn.close()


def get_task(task_id: str) -> Optional[dict]:
    conn = _get_conn()
    row = conn.execute("SELECT * FROM tasks WHERE task_id = ?", (task_id,)).fetchone()
    conn.close()
    return dict(row) if row else None
