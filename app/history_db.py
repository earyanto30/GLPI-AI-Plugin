import json
import os
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from app.config import settings


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def _get_conn() -> Iterator[sqlite3.Connection]:
    os.makedirs(os.path.dirname(settings.sqlite_path), exist_ok=True)
    conn = sqlite3.connect(settings.sqlite_path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    with _get_conn() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_conversations_user_updated
                ON conversations (user_id, updated_at DESC);

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                tool_calls_json TEXT,
                attachments_json TEXT,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_messages_conv_id
                ON messages (conversation_id, id ASC);
            """
        )
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(messages)").fetchall()}
        if "attachments_json" not in cols:
            conn.execute("ALTER TABLE messages ADD COLUMN attachments_json TEXT")


def list_conversations(user_id: int, limit: int = 50, q: str | None = None) -> list[dict[str, Any]]:
    cap = max(1, min(int(limit), 200))
    search = (q or "").strip()
    with _get_conn() as conn:
        if search:
            like = f"%{search}%"
            rows = conn.execute(
                """
                SELECT c.id, c.user_id, c.username, c.title, c.created_at, c.updated_at,
                       COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                WHERE c.user_id = ?
                  AND (c.title LIKE ? OR EXISTS (
                      SELECT 1 FROM messages ms
                      WHERE ms.conversation_id = c.id AND ms.content LIKE ?
                  ))
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                LIMIT ?
                """,
                (int(user_id), like, like, cap),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT c.id, c.user_id, c.username, c.title, c.created_at, c.updated_at,
                       COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                WHERE c.user_id = ?
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                LIMIT ?
                """,
                (int(user_id), cap),
            ).fetchall()
        return [dict(r) for r in rows]


def create_conversation(user_id: int, username: str, title: str = "New Chat") -> dict[str, Any]:
    conv_id = str(uuid.uuid4())
    now = _now_iso()
    clean_title = (title or "New Chat").strip()[:120] or "New Chat"
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT INTO conversations (id, user_id, username, title, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (conv_id, int(user_id), username, clean_title, now, now),
        )
    return {
        "id": conv_id,
        "user_id": int(user_id),
        "username": username,
        "title": clean_title,
        "created_at": now,
        "updated_at": now,
    }


def get_conversation(conversation_id: str, user_id: int) -> dict[str, Any] | None:
    with _get_conn() as conn:
        conv = conn.execute(
            "SELECT id, user_id, username, title, created_at, updated_at FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, int(user_id)),
        ).fetchone()
        if not conv:
            return None

        msgs = conn.execute(
            "SELECT id, role, content, tool_calls_json, attachments_json, created_at FROM messages WHERE conversation_id = ? ORDER BY id ASC",
            (conversation_id,),
        ).fetchall()

        formatted_msgs = []
        for m in msgs:
            item = dict(m)
            raw_tc = item.pop("tool_calls_json", None)
            raw_att = item.pop("attachments_json", None)
            item["tool_calls"] = json.loads(raw_tc) if raw_tc else []
            item["attachments"] = json.loads(raw_att) if raw_att else []
            formatted_msgs.append(item)

        return {
            "conversation": dict(conv),
            "messages": formatted_msgs,
        }


def rename_conversation(conversation_id: str, user_id: int, title: str) -> dict[str, Any] | None:
    clean_title = title.strip()[:120]
    if not clean_title:
        return None
    now = _now_iso()
    with _get_conn() as conn:
        cur = conn.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ? AND user_id = ?",
            (clean_title, now, conversation_id, int(user_id)),
        )
        if cur.rowcount == 0:
            return None
        row = conn.execute(
            "SELECT id, user_id, username, title, created_at, updated_at FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        return dict(row) if row else None


def delete_conversation(conversation_id: str, user_id: int) -> bool:
    with _get_conn() as conn:
        cur = conn.execute(
            "DELETE FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, int(user_id)),
        )
        return cur.rowcount > 0


def append_message(
    conversation_id: str,
    role: str,
    content: str,
    tool_calls: list[dict[str, Any]] | None = None,
    attachments: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    now = _now_iso()
    tc_json = json.dumps(tool_calls, ensure_ascii=False) if tool_calls else None
    att_json = json.dumps(attachments, ensure_ascii=False) if attachments else None
    with _get_conn() as conn:
        cur = conn.execute(
            """
            INSERT INTO messages (conversation_id, role, content, tool_calls_json, attachments_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (conversation_id, role, content, tc_json, att_json, now),
        )
        msg_id = cur.lastrowid

        conv = conn.execute("SELECT title FROM conversations WHERE id = ?", (conversation_id,)).fetchone()
        new_title = conv["title"] if conv else "New Chat"
        if role == "user" and new_title == "New Chat":
            snippet = " ".join(content.strip().split())
            if snippet:
                new_title = snippet[:57] + "..." if len(snippet) > 60 else snippet

        conn.execute(
            "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
            (new_title, now, conversation_id),
        )
        return {
            "id": msg_id,
            "conversation_id": conversation_id,
            "role": role,
            "content": content,
            "title": new_title,
            "created_at": now,
        }


def get_recent_history(conversation_id: str, limit: int = 20) -> list[dict[str, str]]:
    cap = max(1, min(int(limit), 50))
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT role, content FROM (
                SELECT id, role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
            ) sub ORDER BY id ASC
            """,
            (conversation_id, cap),
        ).fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in rows]


def get_recent_history_before(conversation_id: str, before_message_id: int, limit: int = 20) -> list[dict[str, str]]:
    cap = max(1, min(int(limit), 50))
    with _get_conn() as conn:
        rows = conn.execute(
            """
            SELECT role, content FROM (
                SELECT id, role, content
                FROM messages
                WHERE conversation_id = ? AND id < ?
                ORDER BY id DESC
                LIMIT ?
            ) sub ORDER BY id ASC
            """,
            (conversation_id, int(before_message_id), cap),
        ).fetchall()
        return [{"role": r["role"], "content": r["content"]} for r in rows]


def prepare_retry(conversation_id: str, user_id: int) -> dict[str, Any] | None:
    with _get_conn() as conn:
        conv = conn.execute(
            "SELECT id FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, int(user_id)),
        ).fetchone()
        if not conv:
            return None

        last_msg = conn.execute(
            "SELECT id, role FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT 1",
            (conversation_id,),
        ).fetchone()
        if last_msg and last_msg["role"] == "assistant":
            conn.execute("DELETE FROM messages WHERE id = ?", (last_msg["id"],))

        user_msg = conn.execute(
            "SELECT id, role, content, attachments_json FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT 1",
            (conversation_id,),
        ).fetchone()
        if not user_msg or user_msg["role"] != "user":
            return None

        raw_att = user_msg["attachments_json"]
        attachments = json.loads(raw_att) if raw_att else []
        return {
            "id": user_msg["id"],
            "content": user_msg["content"],
            "attachments": attachments,
        }


def prepare_edit(conversation_id: str, user_id: int, message_id: int, new_content: str) -> dict[str, Any] | None:
    now = _now_iso()
    with _get_conn() as conn:
        conv = conn.execute(
            "SELECT id FROM conversations WHERE id = ? AND user_id = ?",
            (conversation_id, int(user_id)),
        ).fetchone()
        if not conv:
            return None

        user_msg = conn.execute(
            "SELECT id, role, attachments_json FROM messages WHERE id = ? AND conversation_id = ?",
            (int(message_id), conversation_id),
        ).fetchone()
        if not user_msg or user_msg["role"] != "user":
            return None

        conn.execute("UPDATE messages SET content = ? WHERE id = ?", (new_content, int(message_id)))
        conn.execute(
            "DELETE FROM messages WHERE conversation_id = ? AND id > ?",
            (conversation_id, int(message_id)),
        )
        conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (now, conversation_id))

        raw_att = user_msg["attachments_json"]
        attachments = json.loads(raw_att) if raw_att else []
        return {
            "id": user_msg["id"],
            "content": new_content,
            "attachments": attachments,
        }
