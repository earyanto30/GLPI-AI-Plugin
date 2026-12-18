from typing import Any

from app import db
from app.skills.tickets import _sync_ticket_delay_stats


def update_or_delete_ticket_task(
    action: str,
    task_id: int,
    content: str | None = None,
    state: int | None = None,
    is_private: bool | None = None,
    actiontime: int | None = None,
    users_id_tech: int | None = None,
    groups_id_tech: int | None = None,
    taskcategories_id: int | None = None,
    begin: str | None = None,
    end: str | None = None,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    tid = int(task_id)
    row = db.query_one("SELECT id, tickets_id, actiontime FROM glpi_tickettasks WHERE id = %s", (tid,))
    if not row:
        return {"error": f"TicketTask #{tid} not found."}
    ticket_id = int(row["tickets_id"])
    old_actiontime = int(row.get("actiontime") or 0)

    if act == "delete":
        db.execute("DELETE FROM glpi_tickettasks WHERE id = %s", (tid,))
        if old_actiontime > 0:
            db.execute(
                "UPDATE glpi_tickets SET actiontime = GREATEST(0, actiontime - %s), date_mod = NOW() WHERE id = %s",
                (old_actiontime, ticket_id),
            )
        return {"deleted": True, "task_id": tid, "ticket_id": ticket_id}

    if act != "update":
        return {"error": f"Unsupported action '{action}'. Choose 'update' or 'delete'."}

    uid = int((context or {}).get("user_id") or 0)
    sets: list[str] = []
    params: list[Any] = []
    if content is not None:
        sets.append("content = %s")
        params.append(content.strip())
    if state is not None:
        sets.append("state = %s")
        params.append(int(state))
    if is_private is not None:
        sets.append("is_private = %s")
        params.append(1 if is_private else 0)
    if actiontime is not None:
        sets.append("actiontime = %s")
        params.append(int(actiontime))
    if users_id_tech is not None:
        sets.append("users_id_tech = %s")
        params.append(int(users_id_tech))
    if groups_id_tech is not None:
        sets.append("groups_id_tech = %s")
        params.append(int(groups_id_tech))
    if taskcategories_id is not None:
        sets.append("taskcategories_id = %s")
        params.append(int(taskcategories_id))
    if begin is not None:
        sets.append("begin = %s")
        params.append(begin)
    if end is not None:
        sets.append("end = %s")
        params.append(end)

    if not sets:
        return {"error": "No fields provided to update."}

    sets.extend(["users_id_editor = %s", "date_mod = NOW()"])
    params.extend([uid, tid])
    db.execute(f"UPDATE glpi_tickettasks SET {', '.join(sets)} WHERE id = %s", params)

    if actiontime is not None:
        delta = int(actiontime) - old_actiontime
        if delta != 0:
            db.execute(
                "UPDATE glpi_tickets SET actiontime = GREATEST(0, actiontime + %s), date_mod = NOW() WHERE id = %s",
                (delta, ticket_id),
            )
    return {"updated": True, "task_id": tid, "ticket_id": ticket_id}


def update_or_delete_ticket_followup(
    action: str,
    followup_id: int,
    content: str | None = None,
    is_private: bool | None = None,
    requesttypes_id: int | None = None,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    fid = int(followup_id)
    row = db.query_one(
        "SELECT id, items_id FROM glpi_itilfollowups WHERE id = %s AND itemtype = 'Ticket'",
        (fid,),
    )
    if not row:
        return {"error": f"Followup #{fid} not found."}

    if act == "delete":
        db.execute("DELETE FROM glpi_itilfollowups WHERE id = %s", (fid,))
        return {"deleted": True, "followup_id": fid}

    if act != "update":
        return {"error": f"Unsupported action '{action}'. Choose 'update' or 'delete'."}

    uid = int((context or {}).get("user_id") or 0)
    sets: list[str] = []
    params: list[Any] = []
    if content is not None:
        sets.append("content = %s")
        params.append(content.strip())
    if is_private is not None:
        sets.append("is_private = %s")
        params.append(1 if is_private else 0)
    if requesttypes_id is not None:
        sets.append("requesttypes_id = %s")
        params.append(int(requesttypes_id))
    if not sets:
        return {"error": "No fields provided to update."}

    sets.extend(["users_id_editor = %s", "date_mod = NOW()"])
    params.extend([uid, fid])
    db.execute(f"UPDATE glpi_itilfollowups SET {', '.join(sets)} WHERE id = %s", params)
    return {"updated": True, "followup_id": fid}


def respond_or_update_ticket_solution(
    action: str,
    solution_id: int,
    content: str | None = None,
    solutiontypes_id: int | None = None,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    sid = int(solution_id)
    sol = db.query_one(
        "SELECT id, items_id FROM glpi_itilsolutions WHERE id = %s AND itemtype = 'Ticket'",
        (sid,),
    )
    if not sol:
        return {"error": f"Solution #{sid} not found."}
    ticket_id = int(sol["items_id"])
    uid = int((context or {}).get("user_id") or 0)
    username = str((context or {}).get("username") or "")

    if act == "approve":
        db.execute(
            "UPDATE glpi_itilsolutions SET status = 3, date_approval = NOW(), "
            "users_id_approval = %s, user_name_approval = %s, date_mod = NOW() WHERE id = %s",
            (uid, username, sid),
        )
        db.execute(
            "UPDATE glpi_tickets SET status = 6, closedate = COALESCE(closedate, NOW()), "
            "solvedate = COALESCE(solvedate, NOW()), date_mod = NOW(), users_id_lastupdater = %s WHERE id = %s",
            (uid, ticket_id),
        )
        _sync_ticket_delay_stats(ticket_id, new_status=6, mark_taken=True)
        return {"approved": True, "solution_id": sid, "ticket_id": ticket_id, "ticket_status": 6}

    if act == "refuse":
        db.execute(
            "UPDATE glpi_itilsolutions SET status = 4, date_approval = NOW(), "
            "users_id_approval = %s, user_name_approval = %s, date_mod = NOW() WHERE id = %s",
            (uid, username, sid),
        )
        db.execute(
            "UPDATE glpi_tickets SET status = 2, solvedate = NULL, date_mod = NOW(), users_id_lastupdater = %s WHERE id = %s",
            (uid, ticket_id),
        )
        return {"refused": True, "solution_id": sid, "ticket_id": ticket_id, "ticket_status": 2}

    if act == "update":
        sets: list[str] = []
        params: list[Any] = []
        if content is not None:
            sets.append("content = %s")
            params.append(content.strip())
        if solutiontypes_id is not None:
            sets.append("solutiontypes_id = %s")
            params.append(int(solutiontypes_id))
        if not sets:
            return {"error": "No fields provided to update."}
        sets.extend(["users_id_editor = %s", "date_mod = NOW()"])
        params.extend([uid, sid])
        db.execute(f"UPDATE glpi_itilsolutions SET {', '.join(sets)} WHERE id = %s", params)
        return {"updated": True, "solution_id": sid, "ticket_id": ticket_id}

    return {"error": f"Unsupported action '{action}'. Choose 'approve', 'refuse', or 'update'."}


def unassign_ticket(
    ticket_id: int,
    user_id: int | None = None,
    group_id: int | None = None,
    supplier_id: int | None = None,
    actor_type: int | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    if user_id is None and group_id is None and supplier_id is None:
        return {"error": "Provide at least user_id, group_id, or supplier_id."}

    removed = 0
    if user_id is not None:
        if actor_type is not None:
            rc, _ = db.execute(
                "DELETE FROM glpi_tickets_users WHERE tickets_id = %s AND users_id = %s AND type = %s",
                (tid, int(user_id), int(actor_type)),
            )
        else:
            rc, _ = db.execute(
                "DELETE FROM glpi_tickets_users WHERE tickets_id = %s AND users_id = %s",
                (tid, int(user_id)),
            )
        removed += rc
    if group_id is not None:
        if actor_type is not None:
            rc, _ = db.execute(
                "DELETE FROM glpi_groups_tickets WHERE tickets_id = %s AND groups_id = %s AND type = %s",
                (tid, int(group_id), int(actor_type)),
            )
        else:
            rc, _ = db.execute(
                "DELETE FROM glpi_groups_tickets WHERE tickets_id = %s AND groups_id = %s",
                (tid, int(group_id)),
            )
        removed += rc
    if supplier_id is not None:
        if actor_type is not None:
            rc, _ = db.execute(
                "DELETE FROM glpi_suppliers_tickets WHERE tickets_id = %s AND suppliers_id = %s AND type = %s",
                (tid, int(supplier_id), int(actor_type)),
            )
        else:
            rc, _ = db.execute(
                "DELETE FROM glpi_suppliers_tickets WHERE tickets_id = %s AND suppliers_id = %s",
                (tid, int(supplier_id)),
            )
        removed += rc
    return {"unassigned": removed > 0, "removed_count": removed, "ticket_id": tid}


def unlink_item_from_ticket(
    ticket_id: int,
    itemtype: str,
    items_id: int,
    **_kwargs: Any,
) -> dict[str, Any]:
    rowcount, _ = db.execute(
        "DELETE FROM glpi_items_tickets WHERE tickets_id = %s AND itemtype = %s AND items_id = %s",
        (int(ticket_id), itemtype.strip(), int(items_id)),
    )
    return {"unlinked": rowcount > 0, "ticket_id": int(ticket_id), "itemtype": itemtype.strip(), "items_id": int(items_id)}


def manage_ticket_links(
    link_kind: str,
    action: str,
    ticket_id: int,
    target_id: int,
    link_type: int = 1,
    **_kwargs: Any,
) -> dict[str, Any]:
    kind = link_kind.lower().strip()
    act = action.lower().strip()
    tid = int(ticket_id)
    tgt = int(target_id)
    if act not in ("add", "remove"):
        return {"error": f"Unsupported action '{action}'. Choose 'add' or 'remove'."}

    if kind == "ticket":
        if act == "add":
            existing = db.query_one(
                "SELECT id FROM glpi_tickets_tickets WHERE (tickets_id_1 = %s AND tickets_id_2 = %s) OR (tickets_id_1 = %s AND tickets_id_2 = %s)",
                (tid, tgt, tgt, tid),
            )
            if existing:
                return {"linked": True, "already_exists": True, "id": existing["id"]}
            _, lid = db.execute(
                "INSERT INTO glpi_tickets_tickets (tickets_id_1, tickets_id_2, link) VALUES (%s, %s, %s)",
                (tid, tgt, int(link_type)),
            )
            return {"linked": True, "id": lid}
        rc, _ = db.execute(
            "DELETE FROM glpi_tickets_tickets WHERE (tickets_id_1 = %s AND tickets_id_2 = %s) OR (tickets_id_1 = %s AND tickets_id_2 = %s)",
            (tid, tgt, tgt, tid),
        )
        return {"removed": rc > 0}

    if kind == "problem":
        if act == "add":
            existing = db.query_one("SELECT id FROM glpi_problems_tickets WHERE problems_id = %s AND tickets_id = %s", (tgt, tid))
            if existing:
                return {"linked": True, "already_exists": True, "id": existing["id"]}
            _, lid = db.execute(
                "INSERT INTO glpi_problems_tickets (problems_id, tickets_id, link) VALUES (%s, %s, %s)",
                (tgt, tid, int(link_type)),
            )
            return {"linked": True, "id": lid}
        rc, _ = db.execute("DELETE FROM glpi_problems_tickets WHERE problems_id = %s AND tickets_id = %s", (tgt, tid))
        return {"removed": rc > 0}

    if kind == "change":
        if act == "add":
            existing = db.query_one("SELECT id FROM glpi_changes_tickets WHERE changes_id = %s AND tickets_id = %s", (tgt, tid))
            if existing:
                return {"linked": True, "already_exists": True, "id": existing["id"]}
            _, lid = db.execute(
                "INSERT INTO glpi_changes_tickets (changes_id, tickets_id, link) VALUES (%s, %s, %s)",
                (tgt, tid, int(link_type)),
            )
            return {"linked": True, "id": lid}
        rc, _ = db.execute("DELETE FROM glpi_changes_tickets WHERE changes_id = %s AND tickets_id = %s", (tgt, tid))
        return {"removed": rc > 0}

    if kind == "contract":
        if act == "add":
            existing = db.query_one("SELECT id FROM glpi_tickets_contracts WHERE tickets_id = %s AND contracts_id = %s", (tid, tgt))
            if existing:
                return {"linked": True, "already_exists": True, "id": existing["id"]}
            _, lid = db.execute(
                "INSERT INTO glpi_tickets_contracts (tickets_id, contracts_id) VALUES (%s, %s)",
                (tid, tgt),
            )
            return {"linked": True, "id": lid}
        rc, _ = db.execute("DELETE FROM glpi_tickets_contracts WHERE tickets_id = %s AND contracts_id = %s", (tid, tgt))
        return {"removed": rc > 0}

    return {"error": f"Unsupported link_kind '{link_kind}'. Choose 'ticket', 'problem', 'change', or 'contract'."}


def delete_or_restore_ticket(
    ticket_id: int,
    action: str = "delete",
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    if act not in ("delete", "restore"):
        return {"error": f"Unsupported action '{action}'. Choose 'delete' or 'restore'."}
    tid = int(ticket_id)
    uid = int((context or {}).get("user_id") or 0)
    flag = 1 if act == "delete" else 0
    rc, _ = db.execute(
        "UPDATE glpi_tickets SET is_deleted = %s, date_mod = NOW(), users_id_lastupdater = %s WHERE id = %s",
        (flag, uid, tid),
    )
    if rc == 0:
        return {"error": f"Ticket #{tid} not found."}
    return {"ok": True, "action": act, "ticket_id": tid}


def upsert_ticket_satisfaction(
    ticket_id: int,
    satisfaction: int,
    comment: str | None = None,
    survey_type: int = 1,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    score = max(0, min(int(satisfaction), 5))
    existing = db.query_one("SELECT id FROM glpi_ticketsatisfactions WHERE tickets_id = %s", (tid,))
    if existing:
        db.execute(
            "UPDATE glpi_ticketsatisfactions SET satisfaction = %s, satisfaction_scaled_to_5 = %s, "
            "comment = COALESCE(%s, comment), date_answered = NOW(), type = %s WHERE id = %s",
            (score, float(score), comment, int(survey_type), existing["id"]),
        )
        return {"updated": True, "satisfaction_id": existing["id"], "ticket_id": tid, "satisfaction": score}
    _, sid = db.execute(
        "INSERT INTO glpi_ticketsatisfactions "
        "(tickets_id, type, date_begin, date_answered, satisfaction, satisfaction_scaled_to_5, comment) "
        "VALUES (%s, %s, NOW(), NOW(), %s, %s, %s)",
        (tid, int(survey_type), score, float(score), comment),
    )
    return {"created": True, "satisfaction_id": sid, "ticket_id": tid, "satisfaction": score}


def list_recurrent_tickets(
    is_active: int | None = None,
    search: str | None = None,
    limit: int = 30,
    **_kwargs: Any,
) -> dict[str, Any]:
    cap = max(1, min(int(limit), 100))
    where: list[str] = []
    params: list[Any] = []
    if is_active is not None:
        where.append("is_active = %s")
        params.append(int(is_active))
    if search:
        where.append("(name LIKE %s OR comment LIKE %s)")
        params.extend([f"%{search}%", f"%{search}%"])
    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    rows = db.query_all(
        f"SELECT id, name, entities_id, is_active, tickettemplates_id, begin_date, end_date, "
        f"periodicity, create_before, next_creation_date, calendars_id, ticket_per_item "
        f"FROM glpi_ticketrecurrents {where_sql} ORDER BY id DESC LIMIT %s",
        [*params, cap],
    )
    return {"count": len(rows), "recurrent_tickets": rows}


def manage_recurrent_ticket(
    action: str,
    recurrent_id: int | None = None,
    name: str | None = None,
    comment: str | None = None,
    entities_id: int = 0,
    is_active: int = 1,
    tickettemplates_id: int = 0,
    begin_date: str | None = None,
    end_date: str | None = None,
    periodicity: str | None = None,
    create_before: int = 0,
    calendars_id: int = 0,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    if act == "create":
        if not name:
            return {"error": "name is required for action='create'."}
        _, rid = db.execute(
            "INSERT INTO glpi_ticketrecurrents "
            "(name, comment, entities_id, is_active, tickettemplates_id, begin_date, end_date, "
            "periodicity, create_before, calendars_id, date_creation, date_mod) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())",
            (
                name.strip(),
                comment,
                int(entities_id),
                int(is_active),
                int(tickettemplates_id),
                begin_date,
                end_date,
                periodicity,
                int(create_before),
                int(calendars_id),
            ),
        )
        return {"created": True, "recurrent_id": rid, "name": name.strip()}

    if recurrent_id is None:
        return {"error": "recurrent_id is required."}
    rid = int(recurrent_id)

    if act == "update":
        updates: dict[str, Any] = {
            "name": name.strip() if name is not None else None,
            "comment": comment,
            "is_active": int(is_active) if is_active is not None else None,
            "tickettemplates_id": int(tickettemplates_id) if tickettemplates_id is not None else None,
            "begin_date": begin_date,
            "end_date": end_date,
            "periodicity": periodicity,
            "create_before": int(create_before) if create_before is not None else None,
            "calendars_id": int(calendars_id) if calendars_id is not None else None,
        }
        sets = [f"{col} = %s" for col, val in updates.items() if val is not None]
        params = [val for val in updates.values() if val is not None]
        if not sets:
            return {"error": "No fields provided to update."}
        sets.append("date_mod = NOW()")
        params.append(rid)
        rc, _ = db.execute(f"UPDATE glpi_ticketrecurrents SET {', '.join(sets)} WHERE id = %s", params)
        if rc == 0:
            return {"error": f"Recurrent ticket #{rid} not found."}
        return {"updated": True, "recurrent_id": rid}

    if act == "delete":
        rc, _ = db.execute("DELETE FROM glpi_ticketrecurrents WHERE id = %s", (rid,))
        return {"deleted": rc > 0, "recurrent_id": rid}

    return {"error": f"Unsupported action '{action}'. Choose 'create', 'update', or 'delete'."}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "update_or_delete_ticket_task",
            "description": "Update or delete a GLPI TicketTask and adjust ticket actiontime.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["update", "delete"]},
                    "task_id": {"type": "integer"},
                    "content": {"type": "string"},
                    "state": {"type": "integer"},
                    "is_private": {"type": "boolean"},
                    "actiontime": {"type": "integer"},
                    "users_id_tech": {"type": "integer"},
                    "groups_id_tech": {"type": "integer"},
                    "taskcategories_id": {"type": "integer"},
                    "begin": {"type": "string"},
                    "end": {"type": "string"},
                },
                "required": ["action", "task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_or_delete_ticket_followup",
            "description": "Update or delete a GLPI Ticket followup.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["update", "delete"]},
                    "followup_id": {"type": "integer"},
                    "content": {"type": "string"},
                    "is_private": {"type": "boolean"},
                    "requesttypes_id": {"type": "integer"},
                },
                "required": ["action", "followup_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "respond_or_update_ticket_solution",
            "description": "Approve (closes ticket), refuse (reopens ticket), or update a Ticket solution.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["approve", "refuse", "update"]},
                    "solution_id": {"type": "integer"},
                    "content": {"type": "string"},
                    "solutiontypes_id": {"type": "integer"},
                },
                "required": ["action", "solution_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "unassign_ticket",
            "description": "Remove a user, group, or supplier actor from a GLPI ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "user_id": {"type": "integer"},
                    "group_id": {"type": "integer"},
                    "supplier_id": {"type": "integer"},
                    "actor_type": {"type": "integer", "description": "Optional: 1=Requester, 2=Assigned, 3=Observer."},
                },
                "required": ["ticket_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "unlink_item_from_ticket",
            "description": "Unlink an asset/item from a GLPI ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "itemtype": {"type": "string"},
                    "items_id": {"type": "integer"},
                },
                "required": ["ticket_id", "itemtype", "items_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_ticket_links",
            "description": "Link or unlink a Ticket to another Ticket, Problem, Change, or Contract.",
            "parameters": {
                "type": "object",
                "properties": {
                    "link_kind": {"type": "string", "enum": ["ticket", "problem", "change", "contract"]},
                    "action": {"type": "string", "enum": ["add", "remove"]},
                    "ticket_id": {"type": "integer"},
                    "target_id": {"type": "integer"},
                    "link_type": {"type": "integer"},
                },
                "required": ["link_kind", "action", "ticket_id", "target_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_or_restore_ticket",
            "description": "Soft-delete or restore a GLPI ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "action": {"type": "string", "enum": ["delete", "restore"]},
                },
                "required": ["ticket_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "upsert_ticket_satisfaction",
            "description": "Record or update a customer satisfaction rating (0-5) and comment on a GLPI ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "satisfaction": {"type": "integer"},
                    "comment": {"type": "string"},
                    "survey_type": {"type": "integer"},
                },
                "required": ["ticket_id", "satisfaction"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_recurrent_tickets",
            "description": "List GLPI recurrent ticket schedules.",
            "parameters": {
                "type": "object",
                "properties": {
                    "is_active": {"type": "integer"},
                    "search": {"type": "string"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_recurrent_ticket",
            "description": "Create, update, or delete a GLPI recurrent ticket schedule.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["create", "update", "delete"]},
                    "recurrent_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "comment": {"type": "string"},
                    "entities_id": {"type": "integer"},
                    "is_active": {"type": "integer"},
                    "tickettemplates_id": {"type": "integer"},
                    "begin_date": {"type": "string"},
                    "end_date": {"type": "string"},
                    "periodicity": {"type": "string"},
                    "create_before": {"type": "integer"},
                    "calendars_id": {"type": "integer"},
                },
                "required": ["action"],
            },
        },
    },
]

HANDLERS = {
    "update_or_delete_ticket_task": update_or_delete_ticket_task,
    "update_or_delete_ticket_followup": update_or_delete_ticket_followup,
    "respond_or_update_ticket_solution": respond_or_update_ticket_solution,
    "unassign_ticket": unassign_ticket,
    "unlink_item_from_ticket": unlink_item_from_ticket,
    "manage_ticket_links": manage_ticket_links,
    "delete_or_restore_ticket": delete_or_restore_ticket,
    "upsert_ticket_satisfaction": upsert_ticket_satisfaction,
    "list_recurrent_tickets": list_recurrent_tickets,
    "manage_recurrent_ticket": manage_recurrent_ticket,
}

WRITE_TOOLS = {
    "update_or_delete_ticket_task",
    "update_or_delete_ticket_followup",
    "respond_or_update_ticket_solution",
    "unassign_ticket",
    "unlink_item_from_ticket",
    "manage_ticket_links",
    "delete_or_restore_ticket",
    "upsert_ticket_satisfaction",
    "manage_recurrent_ticket",
}
