import uuid
from datetime import datetime, timedelta
from typing import Any

from app import db

STATUS_MAP = {
    1: "New",
    2: "Assigned",
    3: "Planned",
    4: "Pending",
    5: "Solved",
    6: "Closed",
}

TYPE_MAP = {
    1: "Incident",
    2: "Request",
}

ACTOR_TYPE_MAP = {
    1: "Requester",
    2: "Assigned",
    3: "Observer",
}

VALIDATION_MAP = {
    1: "None",
    2: "Waiting",
    3: "Accepted",
    4: "Refused",
}

TASK_STATE_MAP = {
    0: "Information",
    1: "To do",
    2: "Done",
}

# GLPI default 5x5 priority matrix (urgency x impact -> priority 1..5)
_PRIORITY_MATRIX = {
    (5, 5): 5, (5, 4): 5, (5, 3): 4, (5, 2): 4, (5, 1): 3,
    (4, 5): 5, (4, 4): 4, (4, 3): 4, (4, 2): 3, (4, 1): 3,
    (3, 5): 4, (3, 4): 4, (3, 3): 3, (3, 2): 2, (3, 1): 2,
    (2, 5): 4, (2, 4): 3, (2, 3): 2, (2, 2): 2, (2, 1): 1,
    (1, 5): 3, (1, 4): 3, (1, 3): 2, (1, 2): 1, (1, 1): 1,
}

METADATA_TABLES = {
    "categories": ("glpi_itilcategories", "id, name, completename, is_incident, is_request"),
    "locations": ("glpi_locations", "id, name, completename, building, room"),
    "requesttypes": ("glpi_requesttypes", "id, name, is_helpdesk_default, is_active"),
    "suppliers": ("glpi_suppliers", "id, name, email, phonenumber"),
    "solutiontypes": ("glpi_solutiontypes", "id, name"),
    "taskcategories": ("glpi_taskcategories", "id, name, completename"),
    "entities": ("glpi_entities", "id, name, completename"),
    "budgets": ("glpi_budgets", "id, name, value, begin_date, end_date"),
    "slas": ("glpi_slas", "id, name, type, number_time, definition_time"),
}


def _compute_priority(urgency: int, impact: int) -> int:
    u = max(1, min(5, int(urgency)))
    i = max(1, min(5, int(impact)))
    return _PRIORITY_MATRIX.get((u, i), 3)


def _enrich_ticket(row: dict[str, Any]) -> dict[str, Any]:
    row["status_label"] = STATUS_MAP.get(row.get("status"), str(row.get("status")))
    row["type_label"] = TYPE_MAP.get(row.get("type"), str(row.get("type")))
    if "global_validation" in row:
        row["validation_label"] = VALIDATION_MAP.get(row.get("global_validation"), str(row.get("global_validation")))
    return row


def list_tickets(
    status: int | None = None,
    priority: int | None = None,
    urgency: int | None = None,
    impact: int | None = None,
    ticket_type: int | None = None,
    itilcategories_id: int | None = None,
    locations_id: int | None = None,
    requesttypes_id: int | None = None,
    entities_id: int | None = None,
    search: str | None = None,
    limit: int = 20,
    **_kwargs: Any,
) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    where = ["t.is_deleted = 0"]
    params: list[Any] = []

    if status is not None:
        where.append("t.status = %s")
        params.append(int(status))
    if priority is not None:
        where.append("t.priority = %s")
        params.append(int(priority))
    if urgency is not None:
        where.append("t.urgency = %s")
        params.append(int(urgency))
    if impact is not None:
        where.append("t.impact = %s")
        params.append(int(impact))
    if ticket_type is not None:
        where.append("t.type = %s")
        params.append(int(ticket_type))
    if itilcategories_id is not None:
        where.append("t.itilcategories_id = %s")
        params.append(int(itilcategories_id))
    if locations_id is not None:
        where.append("t.locations_id = %s")
        params.append(int(locations_id))
    if requesttypes_id is not None:
        where.append("t.requesttypes_id = %s")
        params.append(int(requesttypes_id))
    if entities_id is not None:
        where.append("t.entities_id = %s")
        params.append(int(entities_id))
    if search:
        where.append("(t.name LIKE %s OR t.content LIKE %s)")
        like = f"%{search}%"
        params.extend([like, like])

    sql = (
        "SELECT t.id, t.entities_id, e.name AS entity_name, t.name, t.status, t.priority, t.urgency, t.impact, "
        "t.type, t.itilcategories_id, c.completename AS category_name, t.locations_id, l.completename AS location_name, "
        "t.requesttypes_id, r.name AS requesttype_name, t.date, t.date_mod, t.solvedate, t.closedate "
        "FROM glpi_tickets t "
        "LEFT JOIN glpi_entities e ON e.id = t.entities_id "
        "LEFT JOIN glpi_itilcategories c ON c.id = t.itilcategories_id "
        "LEFT JOIN glpi_locations l ON l.id = t.locations_id "
        "LEFT JOIN glpi_requesttypes r ON r.id = t.requesttypes_id "
        f"WHERE {' AND '.join(where)} ORDER BY t.id DESC LIMIT %s"
    )
    params.append(limit)
    rows = [_enrich_ticket(r) for r in db.query_all(sql, params)]
    return {"count": len(rows), "tickets": rows}


def get_ticket(ticket_id: int, **_kwargs: Any) -> dict[str, Any]:
    tid = int(ticket_id)
    ticket = db.query_one(
        "SELECT t.id, t.entities_id, e.name AS entity_name, t.name, t.content, t.status, t.priority, "
        "t.urgency, t.impact, t.type, t.itilcategories_id, c.completename AS category_name, "
        "t.locations_id, l.completename AS location_name, t.requesttypes_id, r.name AS requesttype_name, "
        "t.global_validation, t.slas_id_ttr, t.slas_id_tto, t.time_to_resolve, t.time_to_own, t.actiontime, t.externalid, "
        "t.takeintoaccount_delay_stat, t.solve_delay_stat, t.close_delay_stat, "
        "t.date, t.date_mod, t.takeintoaccountdate, t.solvedate, t.closedate, t.users_id_recipient, t.users_id_lastupdater "
        "FROM glpi_tickets t "
        "LEFT JOIN glpi_entities e ON e.id = t.entities_id "
        "LEFT JOIN glpi_itilcategories c ON c.id = t.itilcategories_id "
        "LEFT JOIN glpi_locations l ON l.id = t.locations_id "
        "LEFT JOIN glpi_requesttypes r ON r.id = t.requesttypes_id "
        "WHERE t.id = %s AND t.is_deleted = 0",
        (tid,),
    )
    if not ticket:
        return {"error": f"Ticket #{tid} not found."}

    actors = db.query_all(
        "SELECT tu.type AS actor_type, u.id AS user_id, u.name AS username, u.realname, u.firstname "
        "FROM glpi_tickets_users tu "
        "LEFT JOIN glpi_users u ON u.id = tu.users_id "
        "WHERE tu.tickets_id = %s",
        (tid,),
    )
    for a in actors:
        a["actor_role"] = ACTOR_TYPE_MAP.get(a.get("actor_type"), str(a.get("actor_type")))

    groups = db.query_all(
        "SELECT gt.type AS actor_type, g.id AS group_id, g.name AS group_name "
        "FROM glpi_groups_tickets gt "
        "LEFT JOIN glpi_groups g ON g.id = gt.groups_id "
        "WHERE gt.tickets_id = %s",
        (tid,),
    )
    for g in groups:
        g["actor_role"] = ACTOR_TYPE_MAP.get(g.get("actor_type"), str(g.get("actor_type")))

    suppliers = db.query_all(
        "SELECT st.type AS actor_type, s.id AS supplier_id, s.name AS supplier_name "
        "FROM glpi_suppliers_tickets st "
        "LEFT JOIN glpi_suppliers s ON s.id = st.suppliers_id "
        "WHERE st.tickets_id = %s",
        (tid,),
    )
    linked_items = db.query_all(
        "SELECT id, itemtype, items_id FROM glpi_items_tickets WHERE tickets_id = %s",
        (tid,),
    )
    documents = db.query_all(
        "SELECT d.id AS document_id, d.name, d.filename, d.mime, d.filesize "
        "FROM glpi_documents_items di "
        "INNER JOIN glpi_documents d ON d.id = di.documents_id "
        "WHERE di.itemtype = 'Ticket' AND di.items_id = %s AND d.is_deleted = 0",
        (tid,),
    )
    followups = db.query_all(
        "SELECT f.id, f.date, f.users_id, u.name AS username, f.is_private, f.content "
        "FROM glpi_itilfollowups f "
        "LEFT JOIN glpi_users u ON u.id = f.users_id "
        "WHERE f.itemtype = 'Ticket' AND f.items_id = %s "
        "ORDER BY f.id ASC",
        (tid,),
    )
    tasks = db.query_all(
        "SELECT tk.id, tk.date, tk.users_id, u.name AS author, tk.users_id_tech, tk.groups_id_tech, "
        "tk.state, tk.actiontime, tk.begin, tk.end, tk.is_private, tk.content "
        "FROM glpi_tickettasks tk "
        "LEFT JOIN glpi_users u ON u.id = tk.users_id "
        "WHERE tk.tickets_id = %s ORDER BY tk.id ASC",
        (tid,),
    )
    for tk in tasks:
        tk["state_label"] = TASK_STATE_MAP.get(tk.get("state"), str(tk.get("state")))

    solutions = db.query_all(
        "SELECT s.id, s.solutiontypes_id, s.solutiontype_name, s.content, s.status, "
        "s.date_creation, s.users_id, s.user_name "
        "FROM glpi_itilsolutions s "
        "WHERE s.itemtype = 'Ticket' AND s.items_id = %s ORDER BY s.id ASC",
        (tid,),
    )

    costs = db.query_all(
        "SELECT tc.id, tc.name, tc.comment, tc.begin_date, tc.end_date, tc.actiontime, "
        "tc.cost_time, tc.cost_fixed, tc.cost_material, tc.budgets_id, b.name AS budget_name "
        "FROM glpi_ticketcosts tc "
        "LEFT JOIN glpi_budgets b ON b.id = tc.budgets_id "
        "WHERE tc.tickets_id = %s ORDER BY tc.id ASC",
        (tid,),
    )
    total_cost = 0.0
    for c in costs:
        line_total = round(
            float(c.get("cost_fixed") or 0)
            + float(c.get("cost_material") or 0)
            + (float(c.get("actiontime") or 0) / 3600.0) * float(c.get("cost_time") or 0),
            2,
        )
        c["line_total"] = line_total
        total_cost += line_total

    validations = db.query_all(
        "SELECT tv.id, tv.users_id, u_req.name AS requester_username, "
        "tv.users_id_validate, u_val.name AS validator_username, "
        "tv.status, tv.comment_submission, tv.comment_validation, tv.submission_date, tv.validation_date "
        "FROM glpi_ticketvalidations tv "
        "LEFT JOIN glpi_users u_req ON u_req.id = tv.users_id "
        "LEFT JOIN glpi_users u_val ON u_val.id = tv.users_id_validate "
        "WHERE tv.tickets_id = %s ORDER BY tv.id ASC",
        (tid,),
    )
    for v in validations:
        v["status_label"] = VALIDATION_MAP.get(v.get("status"), str(v.get("status")))

    related_tickets = db.query_all(
        "SELECT id, tickets_id_1, tickets_id_2, link FROM glpi_tickets_tickets "
        "WHERE tickets_id_1 = %s OR tickets_id_2 = %s",
        (tid, tid),
    )
    related_problems = db.query_all(
        "SELECT pt.id, pt.problems_id, p.name AS problem_name, p.status, pt.link "
        "FROM glpi_problems_tickets pt "
        "LEFT JOIN glpi_problems p ON p.id = pt.problems_id "
        "WHERE pt.tickets_id = %s",
        (tid,),
    )
    related_changes = db.query_all(
        "SELECT ct.id, ct.changes_id, ch.name AS change_name, ch.status, ct.link "
        "FROM glpi_changes_tickets ct "
        "LEFT JOIN glpi_changes ch ON ch.id = ct.changes_id "
        "WHERE ct.tickets_id = %s",
        (tid,),
    )
    satisfaction = db.query_one(
        "SELECT id, type, date_begin, date_answered, satisfaction, satisfaction_scaled_to_5, comment "
        "FROM glpi_ticketsatisfactions WHERE tickets_id = %s",
        (tid,),
    )
    linked_contracts = db.query_all(
        "SELECT tc.id, tc.contracts_id, c.name, c.num, c.begin_date, c.duration "
        "FROM glpi_tickets_contracts tc "
        "INNER JOIN glpi_contracts c ON c.id = tc.contracts_id "
        "WHERE tc.tickets_id = %s AND c.is_deleted = 0",
        (tid,),
    )

    return {
        "ticket": _enrich_ticket(ticket),
        "actors": actors,
        "groups": groups,
        "suppliers": suppliers,
        "linked_items": linked_items,
        "linked_contracts": linked_contracts,
        "documents": documents,
        "followups": followups,
        "tasks": tasks,
        "solutions": solutions,
        "costs": costs,
        "total_cost": round(total_cost, 2),
        "validations": validations,
        "related_tickets": related_tickets,
        "related_problems": related_problems,
        "related_changes": related_changes,
        "satisfaction": satisfaction,
    }


def list_ticket_metadata(
    kind: str,
    search: str | None = None,
    limit: int = 50,
    **_kwargs: Any,
) -> dict[str, Any]:
    key = kind.lower().strip()
    if key not in METADATA_TABLES:
        return {"error": f"Unsupported metadata kind '{kind}'. Choose from: {', '.join(METADATA_TABLES)}."}

    table, cols = METADATA_TABLES[key]
    limit = max(1, min(int(limit), 100))
    where = ["1=1"]
    params: list[Any] = []
    if key == "suppliers":
        where.append("is_deleted = 0")
    elif key == "budgets":
        where.append("is_deleted = 0 AND is_template = 0")
    if search:
        where.append("name LIKE %s")
        params.append(f"%{search}%")

    sql = f"SELECT {cols} FROM {table} WHERE {' AND '.join(where)} ORDER BY id ASC LIMIT %s"
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"kind": key, "count": len(rows), "items": rows}


def _sync_ticket_delay_stats(ticket_id: int, new_status: int | None = None, mark_taken: bool = False) -> None:
    """Compute GLPI takeintoaccount_delay_stat, solve_delay_stat, close_delay_stat, and waiting_duration in seconds."""
    if new_status == 4:
        db.execute(
            "UPDATE glpi_tickets SET begin_waiting_date = COALESCE(begin_waiting_date, NOW()) WHERE id = %s",
            (ticket_id,),
        )
    elif new_status is not None and new_status != 4:
        db.execute(
            "UPDATE glpi_tickets SET "
            "waiting_duration = waiting_duration + CASE WHEN begin_waiting_date IS NOT NULL "
            "THEN GREATEST(0, TIMESTAMPDIFF(SECOND, begin_waiting_date, NOW())) ELSE 0 END, "
            "sla_waiting_duration = sla_waiting_duration + CASE WHEN begin_waiting_date IS NOT NULL "
            "THEN GREATEST(0, TIMESTAMPDIFF(SECOND, begin_waiting_date, NOW())) ELSE 0 END, "
            "begin_waiting_date = NULL "
            "WHERE id = %s",
            (ticket_id,),
        )
    if mark_taken or (new_status is not None and new_status in (2, 3, 4, 5, 6)):
        db.execute(
            "UPDATE glpi_tickets SET "
            "takeintoaccountdate = COALESCE(takeintoaccountdate, NOW()), "
            "takeintoaccount_delay_stat = CASE WHEN takeintoaccount_delay_stat = 0 "
            "THEN GREATEST(0, TIMESTAMPDIFF(SECOND, date, COALESCE(takeintoaccountdate, NOW()))) "
            "ELSE takeintoaccount_delay_stat END "
            "WHERE id = %s",
            (ticket_id,),
        )
    if new_status in (5, 6):
        db.execute(
            "UPDATE glpi_tickets SET "
            "solvedate = COALESCE(solvedate, NOW()), "
            "solve_delay_stat = GREATEST(0, TIMESTAMPDIFF(SECOND, date, COALESCE(solvedate, NOW()))) "
            "WHERE id = %s",
            (ticket_id,),
        )
    if new_status == 6:
        db.execute(
            "UPDATE glpi_tickets SET "
            "closedate = COALESCE(closedate, NOW()), "
            "close_delay_stat = GREATEST(0, TIMESTAMPDIFF(SECOND, date, COALESCE(closedate, NOW()))) "
            "WHERE id = %s",
            (ticket_id,),
        )


def _link_actor_user(ticket_id: int, user_id: int, actor_type: int) -> None:
    existing = db.query_one(
        "SELECT id FROM glpi_tickets_users WHERE tickets_id = %s AND users_id = %s AND type = %s",
        (ticket_id, user_id, actor_type),
    )
    if not existing:
        db.execute(
            "INSERT INTO glpi_tickets_users (tickets_id, users_id, type, use_notification) VALUES (%s, %s, %s, 1)",
            (ticket_id, user_id, actor_type),
        )


def _link_actor_group(ticket_id: int, group_id: int, actor_type: int) -> None:
    existing = db.query_one(
        "SELECT id FROM glpi_groups_tickets WHERE tickets_id = %s AND groups_id = %s AND type = %s",
        (ticket_id, group_id, actor_type),
    )
    if not existing:
        db.execute(
            "INSERT INTO glpi_groups_tickets (tickets_id, groups_id, type) VALUES (%s, %s, %s)",
            (ticket_id, group_id, actor_type),
        )


def _link_actor_supplier(ticket_id: int, supplier_id: int, actor_type: int) -> None:
    existing = db.query_one(
        "SELECT id FROM glpi_suppliers_tickets WHERE tickets_id = %s AND suppliers_id = %s AND type = %s",
        (ticket_id, supplier_id, actor_type),
    )
    if not existing:
        db.execute(
            "INSERT INTO glpi_suppliers_tickets (tickets_id, suppliers_id, type, use_notification) VALUES (%s, %s, %s, 1)",
            (ticket_id, supplier_id, actor_type),
        )


def _compute_sla_deadline(base_dt: datetime, number_time: int, definition_time: str | None) -> str:
    unit = (definition_time or "hour").lower().strip()
    n = int(number_time or 0)
    if unit == "minute":
        delta = timedelta(minutes=n)
    elif unit == "day":
        delta = timedelta(days=n)
    else:
        delta = timedelta(hours=n)
    return (base_dt + delta).strftime("%Y-%m-%d %H:%M:%S")


def _resolve_sla_defaults(
    priority: int,
    slas_id_tto: int,
    slas_id_ttr: int,
    time_to_own: str | None,
    time_to_resolve: str | None,
    open_date: str | None,
) -> tuple[int, int, str | None, str | None]:
    prio_label = {5: "Critical", 4: "High", 3: "Medium", 2: "Low", 1: "Very Low"}.get(int(priority), "Medium")
    base_dt = datetime.now()
    if open_date:
        try:
            base_dt = datetime.strptime(open_date[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            pass

    tto_id = int(slas_id_tto or 0)
    ttr_id = int(slas_id_ttr or 0)
    tto_row = (
        db.query_one("SELECT id, number_time, definition_time FROM glpi_slas WHERE id = %s", (tto_id,))
        if tto_id > 0
        else db.query_one("SELECT id, number_time, definition_time FROM glpi_slas WHERE type = 1 AND name LIKE %s LIMIT 1", (f"%{prio_label}%",))
    )
    if tto_row:
        tto_id = int(tto_row["id"])
        if time_to_own is None:
            time_to_own = _compute_sla_deadline(base_dt, int(tto_row["number_time"]), tto_row.get("definition_time"))

    ttr_row = (
        db.query_one("SELECT id, number_time, definition_time FROM glpi_slas WHERE id = %s", (ttr_id,))
        if ttr_id > 0
        else db.query_one("SELECT id, number_time, definition_time FROM glpi_slas WHERE type = 0 AND name LIKE %s LIMIT 1", (f"%{prio_label}%",))
    )
    if ttr_row:
        ttr_id = int(ttr_row["id"])
        if time_to_resolve is None:
            time_to_resolve = _compute_sla_deadline(base_dt, int(ttr_row["number_time"]), ttr_row.get("definition_time"))

    return tto_id, ttr_id, time_to_own, time_to_resolve


def create_ticket(
    name: str,
    content: str,
    ticket_type: int = 1,
    status: int | None = None,
    urgency: int = 3,
    impact: int = 3,
    priority: int | None = None,
    itilcategories_id: int = 0,
    requesttypes_id: int = 1,
    locations_id: int = 0,
    entities_id: int = 0,
    global_validation: int = 1,
    slas_id_ttr: int = 0,
    slas_id_tto: int = 0,
    time_to_resolve: str | None = None,
    time_to_own: str | None = None,
    externalid: str | None = None,
    date: str | None = None,
    tickettemplates_id: int = 0,
    requester_user_ids: list[int] | None = None,
    assigned_user_ids: list[int] | None = None,
    observer_user_ids: list[int] | None = None,
    requester_group_ids: list[int] | None = None,
    assigned_group_ids: list[int] | None = None,
    observer_group_ids: list[int] | None = None,
    assigned_supplier_ids: list[int] | None = None,
    linked_items: list[dict[str, Any]] | None = None,
    document_ids: list[int] | None = None,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    uid = int((context or {}).get("user_id") or 0)
    computed_priority = int(priority) if priority is not None else _compute_priority(urgency, impact)
    has_assignees = bool(assigned_user_ids or assigned_group_ids or assigned_supplier_ids)
    initial_status = int(status) if status is not None else (2 if has_assignees else 1)
    slas_id_tto, slas_id_ttr, time_to_own, time_to_resolve = _resolve_sla_defaults(
        computed_priority, slas_id_tto, slas_id_ttr, time_to_own, time_to_resolve, date
    )

    _, ticket_id = db.execute(
        "INSERT INTO glpi_tickets "
        "(entities_id, name, content, status, urgency, impact, priority, type, "
        "itilcategories_id, requesttypes_id, locations_id, global_validation, "
        "slas_id_ttr, slas_id_tto, time_to_resolve, time_to_own, externalid, tickettemplates_id, "
        "users_id_recipient, users_id_lastupdater, date, date_creation, date_mod, is_deleted) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, COALESCE(%s, NOW()), NOW(), NOW(), 0)",
        (
            int(entities_id),
            name.strip(),
            content.strip(),
            initial_status,
            int(urgency),
            int(impact),
            computed_priority,
            int(ticket_type),
            int(itilcategories_id),
            int(requesttypes_id),
            int(locations_id),
            int(global_validation),
            int(slas_id_ttr),
            int(slas_id_tto),
            time_to_resolve,
            time_to_own,
            externalid,
            int(tickettemplates_id),
            uid,
            uid,
            date,
        ),
    )

    req_users = list(requester_user_ids or [])
    if not req_users and uid > 0:
        req_users = [uid]
    for r_uid in req_users:
        _link_actor_user(ticket_id, int(r_uid), 1)
    for a_uid in (assigned_user_ids or []):
        _link_actor_user(ticket_id, int(a_uid), 2)
    for o_uid in (observer_user_ids or []):
        _link_actor_user(ticket_id, int(o_uid), 3)

    for r_gid in (requester_group_ids or []):
        _link_actor_group(ticket_id, int(r_gid), 1)
    for a_gid in (assigned_group_ids or []):
        _link_actor_group(ticket_id, int(a_gid), 2)
    for o_gid in (observer_group_ids or []):
        _link_actor_group(ticket_id, int(o_gid), 3)

    for s_id in (assigned_supplier_ids or []):
        _link_actor_supplier(ticket_id, int(s_id), 2)

    for item in (linked_items or []):
        if isinstance(item, dict) and item.get("itemtype") and item.get("items_id"):
            link_item_to_ticket(ticket_id, str(item["itemtype"]), int(item["items_id"]))

    attached_docs: list[int] = []
    if document_ids:
        from app.skills.documents import attach_document

        for raw_doc_id in document_ids:
            res = attach_document(int(raw_doc_id), "Ticket", ticket_id, context=context)
            if res.get("attached"):
                attached_docs.append(int(raw_doc_id))

    return {
        "created": True,
        "ticket_id": ticket_id,
        "name": name.strip(),
        "status": initial_status,
        "status_label": STATUS_MAP.get(initial_status, str(initial_status)),
        "priority": computed_priority,
        "slas_id_tto": slas_id_tto,
        "slas_id_ttr": slas_id_ttr,
        "time_to_own": time_to_own,
        "time_to_resolve": time_to_resolve,
        "attached_document_ids": attached_docs,
    }


def update_ticket(
    ticket_id: int,
    name: str | None = None,
    content: str | None = None,
    status: int | None = None,
    ticket_type: int | None = None,
    priority: int | None = None,
    urgency: int | None = None,
    impact: int | None = None,
    itilcategories_id: int | None = None,
    requesttypes_id: int | None = None,
    locations_id: int | None = None,
    entities_id: int | None = None,
    global_validation: int | None = None,
    slas_id_ttr: int | None = None,
    slas_id_tto: int | None = None,
    time_to_resolve: str | None = None,
    time_to_own: str | None = None,
    externalid: str | None = None,
    date: str | None = None,
    tickettemplates_id: int | None = None,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    uid = int((context or {}).get("user_id") or 0)
    current = db.query_one(
        "SELECT urgency, impact FROM glpi_tickets WHERE id = %s AND is_deleted = 0",
        (tid,),
    )
    if not current:
        return {"error": f"Ticket #{tid} not found."}

    sets: list[str] = []
    params: list[Any] = []

    if name is not None:
        sets.append("name = %s")
        params.append(name.strip())
    if content is not None:
        sets.append("content = %s")
        params.append(content.strip())
    if status is not None:
        sets.append("status = %s")
        params.append(int(status))
    if ticket_type is not None:
        sets.append("type = %s")
        params.append(int(ticket_type))
    if urgency is not None:
        sets.append("urgency = %s")
        params.append(int(urgency))
    if impact is not None:
        sets.append("impact = %s")
        params.append(int(impact))
    if priority is not None:
        sets.append("priority = %s")
        params.append(int(priority))
    elif urgency is not None or impact is not None:
        new_u = int(urgency) if urgency is not None else int(current["urgency"])
        new_i = int(impact) if impact is not None else int(current["impact"])
        sets.append("priority = %s")
        params.append(_compute_priority(new_u, new_i))
    if itilcategories_id is not None:
        sets.append("itilcategories_id = %s")
        params.append(int(itilcategories_id))
    if requesttypes_id is not None:
        sets.append("requesttypes_id = %s")
        params.append(int(requesttypes_id))
    if locations_id is not None:
        sets.append("locations_id = %s")
        params.append(int(locations_id))
    if entities_id is not None:
        sets.append("entities_id = %s")
        params.append(int(entities_id))
    if global_validation is not None:
        sets.append("global_validation = %s")
        params.append(int(global_validation))
    if slas_id_ttr is not None:
        sets.append("slas_id_ttr = %s")
        params.append(int(slas_id_ttr))
    if slas_id_tto is not None:
        sets.append("slas_id_tto = %s")
        params.append(int(slas_id_tto))
    if time_to_resolve is not None:
        sets.append("time_to_resolve = %s")
        params.append(time_to_resolve)
    if time_to_own is not None:
        sets.append("time_to_own = %s")
        params.append(time_to_own)
    if externalid is not None:
        sets.append("externalid = %s")
        params.append(externalid)
    if date is not None:
        sets.append("date = %s")
        params.append(date)
    if tickettemplates_id is not None:
        sets.append("tickettemplates_id = %s")
        params.append(int(tickettemplates_id))

    if not sets:
        return {"error": "No fields provided to update."}

    sets.append("date_mod = NOW()")
    sets.append("users_id_lastupdater = %s")
    params.append(uid)
    params.append(tid)

    db.execute(
        f"UPDATE glpi_tickets SET {', '.join(sets)} WHERE id = %s AND is_deleted = 0",
        params,
    )
    if status is not None:
        _sync_ticket_delay_stats(tid, new_status=int(status))
    return {"updated": True, "ticket_id": tid}


def add_ticket_followup(
    ticket_id: int,
    content: str,
    is_private: bool = False,
    requesttypes_id: int = 1,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    uid = int((context or {}).get("user_id") or 0)
    exists = db.query_one("SELECT id FROM glpi_tickets WHERE id = %s AND is_deleted = 0", (tid,))
    if not exists:
        return {"error": f"Ticket #{tid} not found."}

    _, followup_id = db.execute(
        "INSERT INTO glpi_itilfollowups "
        "(itemtype, items_id, date, users_id, users_id_editor, content, is_private, requesttypes_id, date_creation, date_mod) "
        "VALUES ('Ticket', %s, NOW(), %s, %s, %s, %s, %s, NOW(), NOW())",
        (tid, uid, uid, content.strip(), 1 if is_private else 0, int(requesttypes_id)),
    )
    _sync_ticket_delay_stats(tid, mark_taken=True)
    return {"added": True, "ticket_id": tid, "followup_id": followup_id}


def add_ticket_task(
    ticket_id: int,
    content: str,
    state: int = 1,
    is_private: bool = False,
    actiontime: int = 0,
    users_id_tech: int = 0,
    groups_id_tech: int = 0,
    taskcategories_id: int = 0,
    begin: str | None = None,
    end: str | None = None,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    uid = int((context or {}).get("user_id") or 0)
    exists = db.query_one("SELECT id FROM glpi_tickets WHERE id = %s AND is_deleted = 0", (tid,))
    if not exists:
        return {"error": f"Ticket #{tid} not found."}

    _, task_id = db.execute(
        "INSERT INTO glpi_tickettasks "
        "(uuid, tickets_id, taskcategories_id, date, users_id, users_id_editor, content, is_private, "
        "actiontime, begin, end, state, users_id_tech, groups_id_tech, date_mod, date_creation) "
        "VALUES (%s, %s, %s, NOW(), %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())",
        (
            str(uuid.uuid4()),
            tid,
            int(taskcategories_id),
            uid,
            uid,
            content.strip(),
            1 if is_private else 0,
            int(actiontime),
            begin,
            end,
            int(state),
            int(users_id_tech),
            int(groups_id_tech),
        ),
    )
    if int(actiontime) > 0:
        db.execute(
            "UPDATE glpi_tickets SET actiontime = actiontime + %s, date_mod = NOW() WHERE id = %s",
            (int(actiontime), tid),
        )
    _sync_ticket_delay_stats(tid, mark_taken=True)
    return {"added": True, "ticket_id": tid, "task_id": task_id, "state": int(state)}


def add_ticket_solution(
    ticket_id: int,
    content: str,
    solutiontypes_id: int = 0,
    status: int = 2,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    uid = int((context or {}).get("user_id") or 0)
    username = str((context or {}).get("username") or "")
    exists = db.query_one("SELECT id FROM glpi_tickets WHERE id = %s AND is_deleted = 0", (tid,))
    if not exists:
        return {"error": f"Ticket #{tid} not found."}

    _, solution_id = db.execute(
        "INSERT INTO glpi_itilsolutions "
        "(itemtype, items_id, solutiontypes_id, content, date_creation, date_mod, users_id, user_name, users_id_editor, status) "
        "VALUES ('Ticket', %s, %s, %s, NOW(), NOW(), %s, %s, %s, %s)",
        (tid, int(solutiontypes_id), content.strip(), uid, username, uid, int(status)),
    )
    db.execute(
        "UPDATE glpi_tickets SET status = 5, solvedate = COALESCE(solvedate, NOW()), date_mod = NOW(), users_id_lastupdater = %s "
        "WHERE id = %s",
        (uid, tid),
    )
    _sync_ticket_delay_stats(tid, new_status=5, mark_taken=True)
    return {"added": True, "ticket_id": tid, "solution_id": solution_id, "ticket_status": 5}


def assign_ticket(
    ticket_id: int,
    user_id: int | None = None,
    group_id: int | None = None,
    supplier_id: int | None = None,
    actor_type: int = 2,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    atype = int(actor_type) if int(actor_type) in (1, 2, 3) else 2
    if user_id is None and group_id is None and supplier_id is None:
        return {"error": "Provide at least user_id, group_id, or supplier_id."}

    ticket = db.query_one("SELECT id, status FROM glpi_tickets WHERE id = %s AND is_deleted = 0", (tid,))
    if not ticket:
        return {"error": f"Ticket #{tid} not found."}

    if user_id is not None:
        _link_actor_user(tid, int(user_id), atype)
    if group_id is not None:
        _link_actor_group(tid, int(group_id), atype)
    if supplier_id is not None:
        _link_actor_supplier(tid, int(supplier_id), atype)

    if atype == 2 and ticket["status"] == 1:
        actor_uid = int((context or {}).get("user_id") or 0)
        db.execute(
            "UPDATE glpi_tickets SET status = 2, date_mod = NOW(), users_id_lastupdater = %s WHERE id = %s",
            (actor_uid, tid),
        )
    if atype == 2:
        _sync_ticket_delay_stats(tid, mark_taken=True)

    return {
        "assigned": True,
        "ticket_id": tid,
        "actor_type": atype,
        "actor_role": ACTOR_TYPE_MAP[atype],
        "user_id": user_id,
        "group_id": group_id,
        "supplier_id": supplier_id,
    }


def link_item_to_ticket(
    ticket_id: int,
    itemtype: str,
    items_id: int,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    iid = int(items_id)
    clean_type = itemtype.strip()
    existing = db.query_one(
        "SELECT id FROM glpi_items_tickets WHERE tickets_id = %s AND itemtype = %s AND items_id = %s",
        (tid, clean_type, iid),
    )
    if existing:
        return {"linked": True, "already_linked": True, "ticket_id": tid, "itemtype": clean_type, "items_id": iid}

    _, link_id = db.execute(
        "INSERT INTO glpi_items_tickets (itemtype, items_id, tickets_id) VALUES (%s, %s, %s)",
        (clean_type, iid, tid),
    )
    return {"linked": True, "link_id": link_id, "ticket_id": tid, "itemtype": clean_type, "items_id": iid}


def close_ticket(
    ticket_id: int,
    status: int = 6,
    solution_note: str | None = None,
    solutiontypes_id: int = 0,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    target_status = 5 if int(status) == 5 else 6
    uid = int((context or {}).get("user_id") or 0)

    if target_status == 5:
        rowcount, _ = db.execute(
            "UPDATE glpi_tickets SET status = 5, solvedate = COALESCE(solvedate, NOW()), date_mod = NOW(), users_id_lastupdater = %s "
            "WHERE id = %s AND is_deleted = 0",
            (uid, tid),
        )
    else:
        rowcount, _ = db.execute(
            "UPDATE glpi_tickets SET status = 6, closedate = NOW(), solvedate = COALESCE(solvedate, NOW()), "
            "date_mod = NOW(), users_id_lastupdater = %s WHERE id = %s AND is_deleted = 0",
            (uid, tid),
        )

    if rowcount == 0:
        return {"error": f"Ticket #{tid} not found."}

    _sync_ticket_delay_stats(tid, new_status=target_status, mark_taken=True)

    if solution_note and solution_note.strip():
        username = str((context or {}).get("username") or "")
        db.execute(
            "INSERT INTO glpi_itilsolutions "
            "(itemtype, items_id, solutiontypes_id, content, date_creation, date_mod, users_id, user_name, users_id_editor, status) "
            "VALUES ('Ticket', %s, %s, %s, NOW(), NOW(), %s, %s, %s, 3)",
            (tid, int(solutiontypes_id), solution_note.strip(), uid, username, uid),
        )

    return {"closed": True, "ticket_id": tid, "status": target_status, "status_label": STATUS_MAP[target_status]}


def add_ticket_cost(
    ticket_id: int,
    name: str,
    actiontime: int = 0,
    cost_time: float = 0.0,
    cost_fixed: float = 0.0,
    cost_material: float = 0.0,
    budgets_id: int = 0,
    begin_date: str | None = None,
    end_date: str | None = None,
    comment: str | None = None,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    uid = int((context or {}).get("user_id") or 0)
    ticket = db.query_one("SELECT id, entities_id FROM glpi_tickets WHERE id = %s AND is_deleted = 0", (tid,))
    if not ticket:
        return {"error": f"Ticket #{tid} not found."}

    _, cost_id = db.execute(
        "INSERT INTO glpi_ticketcosts "
        "(tickets_id, name, comment, begin_date, end_date, actiontime, cost_time, cost_fixed, cost_material, "
        "budgets_id, entities_id, users_id, users_id_lastupdater, date_creation, date_mod) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())",
        (
            tid,
            name.strip(),
            comment,
            begin_date,
            end_date,
            int(actiontime),
            float(cost_time),
            float(cost_fixed),
            float(cost_material),
            int(budgets_id),
            int(ticket.get("entities_id") or 0),
            uid,
            uid,
        ),
    )
    line_total = round(float(cost_fixed) + float(cost_material) + (int(actiontime) / 3600.0) * float(cost_time), 2)
    return {"added": True, "ticket_id": tid, "cost_id": cost_id, "line_total": line_total}


def update_ticket_cost(
    cost_id: int,
    name: str | None = None,
    actiontime: int | None = None,
    cost_time: float | None = None,
    cost_fixed: float | None = None,
    cost_material: float | None = None,
    budgets_id: int | None = None,
    begin_date: str | None = None,
    end_date: str | None = None,
    comment: str | None = None,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    cid = int(cost_id)
    uid = int((context or {}).get("user_id") or 0)
    sets: list[str] = []
    params: list[Any] = []

    if name is not None:
        sets.append("name = %s")
        params.append(name.strip())
    if actiontime is not None:
        sets.append("actiontime = %s")
        params.append(int(actiontime))
    if cost_time is not None:
        sets.append("cost_time = %s")
        params.append(float(cost_time))
    if cost_fixed is not None:
        sets.append("cost_fixed = %s")
        params.append(float(cost_fixed))
    if cost_material is not None:
        sets.append("cost_material = %s")
        params.append(float(cost_material))
    if budgets_id is not None:
        sets.append("budgets_id = %s")
        params.append(int(budgets_id))
    if begin_date is not None:
        sets.append("begin_date = %s")
        params.append(begin_date)
    if end_date is not None:
        sets.append("end_date = %s")
        params.append(end_date)
    if comment is not None:
        sets.append("comment = %s")
        params.append(comment)

    if not sets:
        return {"error": "No fields provided to update."}
    sets.append("users_id_lastupdater = %s")
    sets.append("date_mod = NOW()")
    params.extend([uid, cid])

    rowcount, _ = db.execute(f"UPDATE glpi_ticketcosts SET {', '.join(sets)} WHERE id = %s", params)
    if rowcount == 0:
        return {"error": f"TicketCost #{cid} not found."}
    return {"updated": True, "cost_id": cid}


def delete_ticket_cost(cost_id: int, **_kwargs: Any) -> dict[str, Any]:
    cid = int(cost_id)
    rowcount, _ = db.execute("DELETE FROM glpi_ticketcosts WHERE id = %s", (cid,))
    if rowcount == 0:
        return {"error": f"TicketCost #{cid} not found."}
    return {"deleted": True, "cost_id": cid}


def add_ticket_validation(
    ticket_id: int,
    users_id_validate: int,
    comment_submission: str = "",
    status: int = 2,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    uid = int((context or {}).get("user_id") or 0)
    val_uid = int(users_id_validate)
    ticket = db.query_one("SELECT id, entities_id FROM glpi_tickets WHERE id = %s AND is_deleted = 0", (tid,))
    if not ticket:
        return {"error": f"Ticket #{tid} not found."}

    _, val_id = db.execute(
        "INSERT INTO glpi_ticketvalidations "
        "(entities_id, users_id, tickets_id, users_id_validate, itemtype_target, items_id_target, "
        "comment_submission, status, submission_date) "
        "VALUES (%s, %s, %s, %s, 'User', %s, %s, %s, NOW())",
        (int(ticket.get("entities_id") or 0), uid, tid, val_uid, val_uid, comment_submission.strip(), int(status)),
    )
    db.execute("UPDATE glpi_tickets SET global_validation = %s, date_mod = NOW() WHERE id = %s", (int(status), tid))
    return {"added": True, "ticket_id": tid, "validation_id": val_id, "status": int(status)}


def respond_ticket_validation(
    validation_id: int,
    status: int,
    comment_validation: str = "",
    **_kwargs: Any,
) -> dict[str, Any]:
    vid = int(validation_id)
    st = 3 if int(status) == 3 else 4
    val_row = db.query_one("SELECT id, tickets_id FROM glpi_ticketvalidations WHERE id = %s", (vid,))
    if not val_row:
        return {"error": f"TicketValidation #{vid} not found."}

    db.execute(
        "UPDATE glpi_ticketvalidations SET status = %s, comment_validation = %s, validation_date = NOW() WHERE id = %s",
        (st, comment_validation.strip(), vid),
    )
    db.execute(
        "UPDATE glpi_tickets SET global_validation = %s, date_mod = NOW() WHERE id = %s",
        (st, int(val_row["tickets_id"])),
    )
    return {"updated": True, "validation_id": vid, "status": st, "status_label": VALIDATION_MAP[st]}


def link_ticket_relation(
    ticket_id: int,
    target_kind: str,
    target_id: int,
    link_type: int = 1,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(ticket_id)
    targ_id = int(target_id)
    kind = target_kind.lower().strip()
    ltype = int(link_type)

    if kind == "ticket":
        existing = db.query_one(
            "SELECT id FROM glpi_tickets_tickets WHERE tickets_id_1 = %s AND tickets_id_2 = %s AND link = %s",
            (tid, targ_id, ltype),
        )
        if not existing:
            db.execute(
                "INSERT INTO glpi_tickets_tickets (tickets_id_1, tickets_id_2, link) VALUES (%s, %s, %s)",
                (tid, targ_id, ltype),
            )
    elif kind == "problem":
        existing = db.query_one(
            "SELECT id FROM glpi_problems_tickets WHERE problems_id = %s AND tickets_id = %s",
            (targ_id, tid),
        )
        if not existing:
            db.execute(
                "INSERT INTO glpi_problems_tickets (problems_id, tickets_id, link) VALUES (%s, %s, %s)",
                (targ_id, tid, ltype),
            )
    elif kind == "change":
        existing = db.query_one(
            "SELECT id FROM glpi_changes_tickets WHERE changes_id = %s AND tickets_id = %s",
            (targ_id, tid),
        )
        if not existing:
            db.execute(
                "INSERT INTO glpi_changes_tickets (changes_id, tickets_id, link) VALUES (%s, %s, %s)",
                (targ_id, tid, ltype),
            )
    else:
        return {"error": "target_kind must be 'ticket', 'problem', or 'change'."}

    return {"linked": True, "ticket_id": tid, "target_kind": kind, "target_id": targ_id, "link_type": ltype}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_tickets",
            "description": "List or search GLPI tickets with optional filters (status, priority, urgency, impact, type, category, location, requesttype, entity, search).",
            "parameters": {
                "type": "object",
                "properties": {
                    "status": {"type": "integer", "description": "1=New, 2=Assigned, 3=Planned, 4=Pending, 5=Solved, 6=Closed."},
                    "priority": {"type": "integer", "description": "1-5."},
                    "urgency": {"type": "integer", "description": "1-5."},
                    "impact": {"type": "integer", "description": "1-5."},
                    "ticket_type": {"type": "integer", "description": "1=Incident, 2=Request."},
                    "itilcategories_id": {"type": "integer"},
                    "locations_id": {"type": "integer"},
                    "requesttypes_id": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "search": {"type": "string", "description": "Keyword in title or content."},
                    "limit": {"type": "integer", "description": "Max rows (default 20, max 100)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_ticket",
            "description": "Get full GLPI ticket details including actors, groups, suppliers, linked items, documents, followups, tasks, and solutions.",
            "parameters": {
                "type": "object",
                "properties": {"ticket_id": {"type": "integer"}},
                "required": ["ticket_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_ticket_metadata",
            "description": "List GLPI ticket lookup values (categories, locations, requesttypes, suppliers, solutiontypes, taskcategories, entities).",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {
                        "type": "string",
                        "enum": sorted(METADATA_TABLES.keys()),
                    },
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
            "name": "create_ticket",
            "description": "Create a new GLPI ticket with full GLPI parameters (category, location, requesttype, urgency/impact/priority, actors, linked items, documents). Format title as '[<INC|REQ>] [<CATEGORY>] <Short Actionable Summary>' (optionally ' — <Asset / Location>').",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {
                        "type": "string",
                        "description": "Ticket title formatted as '[<INC|REQ>] [<CATEGORY>] <Short Actionable Summary>' (optionally ' — <Asset / Location>'), under 80 chars, no trailing period.",
                    },
                    "content": {"type": "string", "description": "Ticket description."},
                    "ticket_type": {"type": "integer", "description": "1=Incident, 2=Request (default 1)."},
                    "status": {"type": "integer", "description": "1=New, 2=Assigned, 3=Planned, 4=Pending."},
                    "urgency": {"type": "integer", "description": "1-5 (default 3)."},
                    "impact": {"type": "integer", "description": "1-5 (default 3)."},
                    "priority": {"type": "integer", "description": "1-5 (auto-computed from urgency & impact if omitted)."},
                    "itilcategories_id": {"type": "integer"},
                    "requesttypes_id": {"type": "integer", "description": "Default 1 (Helpdesk)."},
                    "locations_id": {"type": "integer"},
                    "entities_id": {"type": "integer", "description": "Default 0."},
                    "global_validation": {"type": "integer", "description": "1=None, 2=Waiting, 3=Accepted, 4=Refused."},
                    "slas_id_ttr": {"type": "integer"},
                    "slas_id_tto": {"type": "integer"},
                    "time_to_resolve": {"type": "string", "description": "ISO datetime YYYY-MM-DD HH:MM:SS."},
                    "time_to_own": {"type": "string", "description": "ISO datetime YYYY-MM-DD HH:MM:SS."},
                    "externalid": {"type": "string"},
                    "requester_user_ids": {"type": "array", "items": {"type": "integer"}},
                    "assigned_user_ids": {"type": "array", "items": {"type": "integer"}},
                    "observer_user_ids": {"type": "array", "items": {"type": "integer"}},
                    "requester_group_ids": {"type": "array", "items": {"type": "integer"}},
                    "assigned_group_ids": {"type": "array", "items": {"type": "integer"}},
                    "observer_group_ids": {"type": "array", "items": {"type": "integer"}},
                    "assigned_supplier_ids": {"type": "array", "items": {"type": "integer"}},
                    "linked_items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "itemtype": {"type": "string"},
                                "items_id": {"type": "integer"},
                            },
                        },
                    },
                    "document_ids": {"type": "array", "items": {"type": "integer"}},
                    "date": {"type": "string"},
                    "tickettemplates_id": {"type": "integer"},
                },
                "required": ["name", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_ticket",
            "description": "Update an existing GLPI ticket's fields (title, content, status, type, urgency, impact, priority, category, location, requesttype, entity, SLA dates).",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "content": {"type": "string"},
                    "status": {"type": "integer"},
                    "ticket_type": {"type": "integer"},
                    "priority": {"type": "integer"},
                    "urgency": {"type": "integer"},
                    "impact": {"type": "integer"},
                    "itilcategories_id": {"type": "integer"},
                    "requesttypes_id": {"type": "integer"},
                    "locations_id": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "global_validation": {"type": "integer"},
                    "slas_id_ttr": {"type": "integer"},
                    "slas_id_tto": {"type": "integer"},
                    "time_to_resolve": {"type": "string"},
                    "time_to_own": {"type": "string"},
                    "externalid": {"type": "string"},
                    "date": {"type": "string"},
                    "tickettemplates_id": {"type": "integer"},
                },
                "required": ["ticket_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_ticket_followup",
            "description": "Add a followup comment to a GLPI ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "content": {"type": "string"},
                    "is_private": {"type": "boolean"},
                    "requesttypes_id": {"type": "integer"},
                },
                "required": ["ticket_id", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_ticket_task",
            "description": "Add a task to a GLPI ticket (optionally with duration actiontime in seconds, technician, group, state 0=Info/1=Todo/2=Done).",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "content": {"type": "string"},
                    "state": {"type": "integer", "description": "0=Information, 1=To do, 2=Done."},
                    "is_private": {"type": "boolean"},
                    "actiontime": {"type": "integer", "description": "Duration in seconds."},
                    "users_id_tech": {"type": "integer"},
                    "groups_id_tech": {"type": "integer"},
                    "taskcategories_id": {"type": "integer"},
                    "begin": {"type": "string"},
                    "end": {"type": "string"},
                },
                "required": ["ticket_id", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_ticket_solution",
            "description": "Add an ITIL solution to a GLPI ticket and mark it Solved (status=5).",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "content": {"type": "string"},
                    "solutiontypes_id": {"type": "integer"},
                    "status": {"type": "integer", "description": "2=Waiting for approval, 3=Accepted."},
                },
                "required": ["ticket_id", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "assign_ticket",
            "description": "Add a user, group, or supplier actor to a GLPI ticket (actor_type: 1=Requester, 2=Assigned, 3=Observer).",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "user_id": {"type": "integer"},
                    "group_id": {"type": "integer"},
                    "supplier_id": {"type": "integer"},
                    "actor_type": {"type": "integer", "description": "1=Requester, 2=Assigned (default), 3=Observer."},
                },
                "required": ["ticket_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "link_item_to_ticket",
            "description": "Link a GLPI asset/item (Computer, Monitor, NetworkEquipment, Printer, Software) to a ticket.",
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
            "name": "close_ticket",
            "description": "Mark a GLPI ticket as Solved (5) or Closed (6), optionally recording an ITIL solution.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "status": {"type": "integer", "description": "5=Solved, 6=Closed (default 6)."},
                    "solution_note": {"type": "string"},
                    "solutiontypes_id": {"type": "integer"},
                },
                "required": ["ticket_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_ticket_cost",
            "description": "Add a cost entry (time, fixed, material, budget) to a GLPI ticket.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "actiontime": {"type": "integer", "description": "Duration in seconds."},
                    "cost_time": {"type": "number", "description": "Hourly rate."},
                    "cost_fixed": {"type": "number"},
                    "cost_material": {"type": "number"},
                    "budgets_id": {"type": "integer"},
                    "begin_date": {"type": "string", "description": "YYYY-MM-DD"},
                    "end_date": {"type": "string", "description": "YYYY-MM-DD"},
                    "comment": {"type": "string"},
                },
                "required": ["ticket_id", "name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_ticket_cost",
            "description": "Update an existing GLPI ticket cost entry.",
            "parameters": {
                "type": "object",
                "properties": {
                    "cost_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "actiontime": {"type": "integer"},
                    "cost_time": {"type": "number"},
                    "cost_fixed": {"type": "number"},
                    "cost_material": {"type": "number"},
                    "budgets_id": {"type": "integer"},
                    "begin_date": {"type": "string"},
                    "end_date": {"type": "string"},
                    "comment": {"type": "string"},
                },
                "required": ["cost_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_ticket_cost",
            "description": "Delete a GLPI ticket cost entry.",
            "parameters": {
                "type": "object",
                "properties": {"cost_id": {"type": "integer"}},
                "required": ["cost_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "add_ticket_validation",
            "description": "Request approval/validation for a GLPI ticket from a validator user.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "users_id_validate": {"type": "integer"},
                    "comment_submission": {"type": "string"},
                    "status": {"type": "integer", "description": "Default 2 (Waiting)."},
                },
                "required": ["ticket_id", "users_id_validate"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "respond_ticket_validation",
            "description": "Approve (3=Accepted) or refuse (4=Refused) a GLPI ticket validation request.",
            "parameters": {
                "type": "object",
                "properties": {
                    "validation_id": {"type": "integer"},
                    "status": {"type": "integer", "enum": [3, 4]},
                    "comment_validation": {"type": "string"},
                },
                "required": ["validation_id", "status"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "link_ticket_relation",
            "description": "Link a GLPI ticket to another Ticket, Problem, or Change.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ticket_id": {"type": "integer"},
                    "target_kind": {"type": "string", "enum": ["ticket", "problem", "change"]},
                    "target_id": {"type": "integer"},
                    "link_type": {"type": "integer", "description": "1=Linked to, 2=Duplicates, 3=Son of, 4=Parent of."},
                },
                "required": ["ticket_id", "target_kind", "target_id"],
            },
        },
    },
]

HANDLERS = {
    "list_tickets": list_tickets,
    "get_ticket": get_ticket,
    "list_ticket_metadata": list_ticket_metadata,
    "create_ticket": create_ticket,
    "update_ticket": update_ticket,
    "add_ticket_followup": add_ticket_followup,
    "add_ticket_task": add_ticket_task,
    "add_ticket_solution": add_ticket_solution,
    "assign_ticket": assign_ticket,
    "link_item_to_ticket": link_item_to_ticket,
    "close_ticket": close_ticket,
    "add_ticket_cost": add_ticket_cost,
    "update_ticket_cost": update_ticket_cost,
    "delete_ticket_cost": delete_ticket_cost,
    "add_ticket_validation": add_ticket_validation,
    "respond_ticket_validation": respond_ticket_validation,
    "link_ticket_relation": link_ticket_relation,
}

WRITE_TOOLS = {
    "create_ticket",
    "update_ticket",
    "add_ticket_followup",
    "add_ticket_task",
    "add_ticket_solution",
    "assign_ticket",
    "link_item_to_ticket",
    "close_ticket",
    "add_ticket_cost",
    "update_ticket_cost",
    "delete_ticket_cost",
    "add_ticket_validation",
    "respond_ticket_validation",
    "link_ticket_relation",
}
