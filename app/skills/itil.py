from typing import Any

from app import db

ITIL_TABLES = {
    "problem": ("glpi_problems", "Problem"),
    "change": ("glpi_changes", "Change"),
    "project": ("glpi_projects", "Project"),
}


def list_itil_items(
    kind: str = "problem",
    status: int | None = None,
    priority: int | None = None,
    search: str | None = None,
    limit: int = 20,
    **_kwargs: Any,
) -> dict[str, Any]:
    key = kind.lower().strip()
    if key not in ITIL_TABLES:
        return {"error": f"Unsupported kind '{kind}'. Choose from: problem, change, project."}
    table, _ = ITIL_TABLES[key]
    limit = max(1, min(int(limit), 100))

    where = ["is_deleted = 0"]
    params: list[Any] = []
    if key == "project":
        where.append("is_template = 0")
    if status is not None and key in ("problem", "change"):
        where.append("status = %s")
        params.append(int(status))
    if priority is not None:
        where.append("priority = %s")
        params.append(int(priority))
    if search:
        like = f"%{search}%"
        where.append("(name LIKE %s OR content LIKE %s)")
        params.extend([like, like])

    cols = (
        "id, entities_id, name, code, priority, percent_done, plan_start_date, plan_end_date, date_mod"
        if key == "project"
        else "id, entities_id, name, status, priority, urgency, impact, date, date_mod, solvedate, closedate"
    )
    sql = f"SELECT {cols} FROM {table} WHERE {' AND '.join(where)} ORDER BY id DESC LIMIT %s"
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"kind": key, "count": len(rows), "items": rows}


def get_itil_item(kind: str, item_id: int, **_kwargs: Any) -> dict[str, Any]:
    key = kind.lower().strip()
    if key not in ITIL_TABLES:
        return {"error": f"Unsupported kind '{kind}'."}
    table, itemtype = ITIL_TABLES[key]
    iid = int(item_id)
    row = db.query_one(f"SELECT * FROM {table} WHERE id = %s AND is_deleted = 0", (iid,))
    if not row:
        return {"error": f"{itemtype} #{iid} not found."}

    docs = db.query_all(
        "SELECT d.id AS document_id, d.name, d.filename, d.mime "
        "FROM glpi_documents_items di INNER JOIN glpi_documents d ON d.id = di.documents_id "
        "WHERE di.itemtype = %s AND di.items_id = %s AND d.is_deleted = 0",
        (itemtype, iid),
    )
    return {"kind": key, "itemtype": itemtype, "item": row, "documents": docs}


def create_itil_item(
    kind: str,
    name: str,
    content: str = "",
    status: int = 1,
    urgency: int = 3,
    impact: int = 3,
    priority: int = 3,
    itilcategories_id: int = 0,
    locations_id: int = 0,
    entities_id: int = 0,
    impactcontent: str | None = None,
    causecontent: str | None = None,
    symptomcontent: str | None = None,
    rolloutplancontent: str | None = None,
    backoutplancontent: str | None = None,
    code: str | None = None,
    plan_start_date: str | None = None,
    plan_end_date: str | None = None,
    percent_done: int = 0,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    key = kind.lower().strip()
    if key not in ITIL_TABLES:
        return {"error": f"Unsupported kind '{kind}'."}
    table, itemtype = ITIL_TABLES[key]
    uid = int((context or {}).get("user_id") or 0)

    if key == "project":
        _, item_id = db.execute(
            f"INSERT INTO {table} "
            "(entities_id, name, code, content, priority, users_id, plan_start_date, plan_end_date, "
            "percent_done, is_deleted, is_template, date, date_creation, date_mod) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 0, 0, NOW(), NOW(), NOW())",
            (int(entities_id), name.strip(), code, content.strip(), int(priority), uid, plan_start_date, plan_end_date, int(percent_done)),
        )
    elif key == "problem":
        _, item_id = db.execute(
            f"INSERT INTO {table} "
            "(entities_id, name, content, status, urgency, impact, priority, itilcategories_id, locations_id, "
            "impactcontent, causecontent, symptomcontent, users_id_recipient, users_id_lastupdater, "
            "is_deleted, date, date_creation, date_mod) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, NOW(), NOW(), NOW())",
            (
                int(entities_id), name.strip(), content.strip(), int(status), int(urgency), int(impact),
                int(priority), int(itilcategories_id), int(locations_id),
                impactcontent, causecontent, symptomcontent, uid, uid,
            ),
        )
    else:
        _, item_id = db.execute(
            f"INSERT INTO {table} "
            "(entities_id, name, content, status, urgency, impact, priority, itilcategories_id, locations_id, "
            "impactcontent, rolloutplancontent, backoutplancontent, users_id_recipient, users_id_lastupdater, "
            "is_deleted, date, date_creation, date_mod) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, NOW(), NOW(), NOW())",
            (
                int(entities_id), name.strip(), content.strip(), int(status), int(urgency), int(impact),
                int(priority), int(itilcategories_id), int(locations_id),
                impactcontent, rolloutplancontent, backoutplancontent, uid, uid,
            ),
        )
    return {"created": True, "kind": key, "itemtype": itemtype, "item_id": item_id, "name": name.strip()}


def update_itil_item(
    kind: str,
    item_id: int,
    name: str | None = None,
    content: str | None = None,
    status: int | None = None,
    priority: int | None = None,
    percent_done: int | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    key = kind.lower().strip()
    if key not in ITIL_TABLES:
        return {"error": f"Unsupported kind '{kind}'."}
    table, itemtype = ITIL_TABLES[key]
    iid = int(item_id)

    sets: list[str] = []
    params: list[Any] = []
    if name is not None:
        sets.append("name = %s")
        params.append(name.strip())
    if content is not None:
        sets.append("content = %s")
        params.append(content.strip())
    if status is not None and key in ("problem", "change"):
        sets.append("status = %s")
        params.append(int(status))
    if priority is not None:
        sets.append("priority = %s")
        params.append(int(priority))
    if percent_done is not None and key == "project":
        sets.append("percent_done = %s")
        params.append(int(percent_done))

    if not sets:
        return {"error": "No fields provided to update."}
    sets.append("date_mod = NOW()")
    params.append(iid)
    rowcount, _ = db.execute(f"UPDATE {table} SET {', '.join(sets)} WHERE id = %s AND is_deleted = 0", params)
    if rowcount == 0:
        return {"error": f"{itemtype} #{iid} not found."}
    return {"updated": True, "kind": key, "item_id": iid}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_itil_items",
            "description": "List GLPI Problems, Changes, or Projects.",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["problem", "change", "project"]},
                    "status": {"type": "integer"},
                    "priority": {"type": "integer"},
                    "search": {"type": "string"},
                    "limit": {"type": "integer"},
                },
                "required": ["kind"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_itil_item",
            "description": "Get full details and attached documents for a GLPI Problem, Change, or Project.",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["problem", "change", "project"]},
                    "item_id": {"type": "integer"},
                },
                "required": ["kind", "item_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_itil_item",
            "description": "Create a GLPI Problem, Change, or Project.",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["problem", "change", "project"]},
                    "name": {"type": "string"},
                    "content": {"type": "string"},
                    "status": {"type": "integer"},
                    "urgency": {"type": "integer"},
                    "impact": {"type": "integer"},
                    "priority": {"type": "integer"},
                    "itilcategories_id": {"type": "integer"},
                    "locations_id": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "impactcontent": {"type": "string"},
                    "causecontent": {"type": "string"},
                    "symptomcontent": {"type": "string"},
                    "rolloutplancontent": {"type": "string"},
                    "backoutplancontent": {"type": "string"},
                    "code": {"type": "string"},
                    "plan_start_date": {"type": "string"},
                    "plan_end_date": {"type": "string"},
                    "percent_done": {"type": "integer"},
                },
                "required": ["kind", "name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_itil_item",
            "description": "Update a GLPI Problem, Change, or Project.",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["problem", "change", "project"]},
                    "item_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "content": {"type": "string"},
                    "status": {"type": "integer"},
                    "priority": {"type": "integer"},
                    "percent_done": {"type": "integer"},
                },
                "required": ["kind", "item_id"],
            },
        },
    },
]

HANDLERS = {
    "list_itil_items": list_itil_items,
    "get_itil_item": get_itil_item,
    "create_itil_item": create_itil_item,
    "update_itil_item": update_itil_item,
}

WRITE_TOOLS = {"create_itil_item", "update_itil_item"}
