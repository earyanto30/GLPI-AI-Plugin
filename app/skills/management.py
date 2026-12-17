from typing import Any

from app import db


def list_contracts(
    search: str | None = None,
    expiring_within_days: int | None = None,
    limit: int = 20,
    **_kwargs: Any,
) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    where = ["is_deleted = 0", "is_template = 0"]
    params: list[Any] = []

    if search:
        like = f"%{search}%"
        where.append("(name LIKE %s OR num LIKE %s)")
        params.extend([like, like])
    if expiring_within_days is not None:
        days = max(1, int(expiring_within_days))
        where.append("begin_date IS NOT NULL AND duration > 0 AND DATE_ADD(begin_date, INTERVAL duration MONTH) <= DATE_ADD(NOW(), INTERVAL %s DAY)")
        params.append(days)

    sql = (
        "SELECT id, entities_id, name, num, begin_date, duration, notice, billing, states_id, comment "
        f"FROM glpi_contracts WHERE {' AND '.join(where)} ORDER BY id DESC LIMIT %s"
    )
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"count": len(rows), "contracts": rows}


def create_contract(
    name: str,
    num: str = "",
    begin_date: str | None = None,
    duration: int = 12,
    notice: int = 0,
    entities_id: int = 0,
    comment: str | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    _, contract_id = db.execute(
        "INSERT INTO glpi_contracts (entities_id, name, num, begin_date, duration, notice, comment, is_deleted, is_template, date_creation, date_mod) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, 0, 0, NOW(), NOW())",
        (int(entities_id), name.strip(), num.strip(), begin_date, int(duration), int(notice), comment),
    )
    return {"created": True, "contract_id": contract_id, "name": name.strip()}


def get_infocom(itemtype: str, items_id: int, **_kwargs: Any) -> dict[str, Any]:
    row = db.query_one(
        "SELECT * FROM glpi_infocoms WHERE itemtype = %s AND items_id = %s",
        (itemtype.strip(), int(items_id)),
    )
    if not row:
        return {"found": False, "itemtype": itemtype.strip(), "items_id": int(items_id)}
    return {"found": True, "infocom": row}


def upsert_infocom(
    itemtype: str,
    items_id: int,
    buy_date: str | None = None,
    use_date: str | None = None,
    warranty_duration: int = 0,
    value: float | None = None,
    order_number: str | None = None,
    bill: str | None = None,
    suppliers_id: int = 0,
    entities_id: int = 0,
    comment: str | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    clean_type = itemtype.strip()
    iid = int(items_id)
    existing = db.query_one(
        "SELECT id FROM glpi_infocoms WHERE itemtype = %s AND items_id = %s",
        (clean_type, iid),
    )
    if existing:
        sets = ["date_mod = NOW()"]
        params: list[Any] = []
        if buy_date is not None:
            sets.append("buy_date = %s")
            params.append(buy_date)
        if use_date is not None:
            sets.append("use_date = %s")
            params.append(use_date)
        if warranty_duration:
            sets.append("warranty_duration = %s")
            params.append(int(warranty_duration))
        if value is not None:
            sets.append("value = %s")
            params.append(float(value))
        if order_number is not None:
            sets.append("order_number = %s")
            params.append(order_number)
        if bill is not None:
            sets.append("bill = %s")
            params.append(bill)
        if suppliers_id:
            sets.append("suppliers_id = %s")
            params.append(int(suppliers_id))
        if comment is not None:
            sets.append("comment = %s")
            params.append(comment)
        params.append(existing["id"])
        db.execute(f"UPDATE glpi_infocoms SET {', '.join(sets)} WHERE id = %s", params)
        return {"updated": True, "infocom_id": existing["id"], "itemtype": clean_type, "items_id": iid}

    _, infocom_id = db.execute(
        "INSERT INTO glpi_infocoms "
        "(items_id, itemtype, entities_id, buy_date, use_date, warranty_duration, value, order_number, bill, suppliers_id, comment, date_creation, date_mod) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())",
        (iid, clean_type, int(entities_id), buy_date, use_date, int(warranty_duration), value or 0, order_number, bill, int(suppliers_id), comment),
    )
    return {"created": True, "infocom_id": infocom_id, "itemtype": clean_type, "items_id": iid}


def list_reservations(user_id: int | None = None, upcoming_only: bool = True, limit: int = 20, **_kwargs: Any) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    where = ["1=1"]
    params: list[Any] = []
    if user_id is not None:
        where.append("r.users_id = %s")
        params.append(int(user_id))
    if upcoming_only:
        where.append("r.end >= NOW()")

    sql = (
        "SELECT r.id, r.reservationitems_id, ri.itemtype, ri.items_id, r.begin, r.end, r.users_id, u.name AS username, r.comment "
        "FROM glpi_reservations r "
        "LEFT JOIN glpi_reservationitems ri ON ri.id = r.reservationitems_id "
        "LEFT JOIN glpi_users u ON u.id = r.users_id "
        f"WHERE {' AND '.join(where)} ORDER BY r.begin ASC LIMIT %s"
    )
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"count": len(rows), "reservations": rows}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_contracts",
            "description": "List GLPI contracts, optionally filtered by search or expiring within N days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "search": {"type": "string"},
                    "expiring_within_days": {"type": "integer"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_contract",
            "description": "Create a new GLPI contract.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "num": {"type": "string"},
                    "begin_date": {"type": "string", "description": "YYYY-MM-DD"},
                    "duration": {"type": "integer", "description": "Months (default 12)."},
                    "notice": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "comment": {"type": "string"},
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_infocom",
            "description": "Get financial & warranty (infocom) details for a GLPI item.",
            "parameters": {
                "type": "object",
                "properties": {
                    "itemtype": {"type": "string"},
                    "items_id": {"type": "integer"},
                },
                "required": ["itemtype", "items_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "upsert_infocom",
            "description": "Create or update financial & warranty (infocom) details for a GLPI item.",
            "parameters": {
                "type": "object",
                "properties": {
                    "itemtype": {"type": "string"},
                    "items_id": {"type": "integer"},
                    "buy_date": {"type": "string"},
                    "use_date": {"type": "string"},
                    "warranty_duration": {"type": "integer"},
                    "value": {"type": "number"},
                    "order_number": {"type": "string"},
                    "bill": {"type": "string"},
                    "suppliers_id": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "comment": {"type": "string"},
                },
                "required": ["itemtype", "items_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_reservations",
            "description": "List GLPI asset reservations.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id": {"type": "integer"},
                    "upcoming_only": {"type": "boolean"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
]

HANDLERS = {
    "list_contracts": list_contracts,
    "create_contract": create_contract,
    "get_infocom": get_infocom,
    "upsert_infocom": upsert_infocom,
    "list_reservations": list_reservations,
}

WRITE_TOOLS = {"create_contract", "upsert_infocom"}
