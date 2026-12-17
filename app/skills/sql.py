import re
from typing import Any

from app import db
from app.config import settings

BLOCKED_TABLES = {"glpi_plugin_glpiai_configs"}
SENSITIVE_COLUMNS = {"password", "api_token", "personal_token", "password_forget_token"}
FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|REPLACE|GRANT|REVOKE|CALL|EXEC|INTO\s+OUTFILE|INTO\s+DUMPFILE|LOAD_FILE|SLEEP|BENCHMARK)\b",
    re.IGNORECASE,
)


def list_tables(pattern: str | None = None, limit: int = 50, **_kwargs: Any) -> dict[str, Any]:
    limit = max(1, min(int(limit), 200))
    where = ["table_schema = %s", "table_name != 'glpi_plugin_glpiai_configs'"]
    params: list[Any] = [settings.db_name]
    if pattern:
        where.append("table_name LIKE %s")
        params.append(f"%{pattern}%")

    sql = (
        "SELECT table_name, table_rows "
        "FROM information_schema.tables "
        f"WHERE {' AND '.join(where)} "
        "ORDER BY table_name ASC LIMIT %s"
    )
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"count": len(rows), "tables": rows}


def describe_table(table_name: str, **_kwargs: Any) -> dict[str, Any]:
    clean = table_name.strip()
    if not re.fullmatch(r"[a-zA-Z0-9_]+", clean):
        return {"error": "Invalid table name."}
    if clean.lower() in BLOCKED_TABLES:
        return {"error": f"Access to table '{clean}' is restricted."}

    rows = db.query_all(
        "SELECT column_name, column_type, is_nullable, column_key "
        "FROM information_schema.columns "
        "WHERE table_schema = %s AND table_name = %s "
        "ORDER BY ordinal_position ASC",
        (settings.db_name, clean),
    )
    if not rows:
        return {"error": f"Table '{clean}' not found."}
    return {"table": clean, "columns": rows}


def run_readonly_sql(query: str, limit: int = 50, **_kwargs: Any) -> dict[str, Any]:
    cleaned = re.sub(r"/\*[\s\S]*?\*/", " ", query).strip()
    cleaned = re.sub(r"--[^\n]*", " ", cleaned).strip()
    cleaned = cleaned.rstrip(";").strip()

    if not cleaned:
        return {"error": "Empty SQL query."}
    if ";" in cleaned:
        return {"error": "Only a single SQL statement is allowed."}
    if not re.match(r"^(SELECT|WITH)\b", cleaned, re.IGNORECASE):
        return {"error": "Only SELECT or WITH queries are permitted."}
    if FORBIDDEN_SQL_PATTERN.search(cleaned):
        return {"error": "Query contains forbidden write or administrative SQL keywords."}

    lowered = cleaned.lower()
    for tbl in BLOCKED_TABLES:
        if tbl in lowered:
            return {"error": f"Access to table '{tbl}' is restricted."}
    for col in SENSITIVE_COLUMNS:
        if re.search(rf"\b{re.escape(col)}\b", lowered):
            return {"error": f"Access to sensitive column '{col}' is restricted."}

    cap = max(1, min(int(limit), 100))
    if not re.search(r"\bLIMIT\s+\d+", cleaned, re.IGNORECASE):
        cleaned = f"{cleaned} LIMIT {cap}"

    rows = db.query_all(cleaned)
    return {"count": len(rows), "rows": rows}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_tables",
            "description": "List GLPI database tables (optionally filtered by name pattern).",
            "parameters": {
                "type": "object",
                "properties": {
                    "pattern": {"type": "string"},
                    "limit": {"type": "integer", "description": "Default 50, max 200."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "describe_table",
            "description": "Inspect columns and types of a GLPI database table.",
            "parameters": {
                "type": "object",
                "properties": {
                    "table_name": {"type": "string"},
                },
                "required": ["table_name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_readonly_sql",
            "description": "Run a read-only SELECT/WITH SQL query against db_glpi for analytics.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "description": "Row cap (default 50, max 100)."},
                },
                "required": ["query"],
            },
        },
    },
]

HANDLERS = {
    "list_tables": list_tables,
    "describe_table": describe_table,
    "run_readonly_sql": run_readonly_sql,
}

WRITE_TOOLS: set[str] = set()
