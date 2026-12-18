import uuid
from typing import Any

from app import db

PROJECT_META_TABLES = {
    "states": "glpi_projectstates",
    "types": "glpi_projecttypes",
    "task_types": "glpi_projecttasktypes",
    "budgets": "glpi_budgets",
}

TEAM_ITEMTYPES = {"User", "Group", "Supplier", "Contact"}
ITIL_LINK_ITEMTYPES = {"Ticket", "Problem", "Change"}


def list_project_metadata(
    kind: str,
    search: str | None = None,
    limit: int = 50,
    **_kwargs: Any,
) -> dict[str, Any]:
    key = kind.lower().strip()
    table = PROJECT_META_TABLES.get(key)
    if not table:
        return {"error": f"Unsupported kind '{kind}'. Choose from: states, types, task_types, budgets."}

    limit = max(1, min(int(limit), 200))
    where: list[str] = []
    params: list[Any] = []
    if key == "budgets":
        where.append("is_deleted = 0")
    if search:
        where.append("name LIKE %s")
        params.append(f"%{search}%")

    where_sql = f"WHERE {' AND '.join(where)}" if where else ""
    cols = "id, name, color, is_finished" if key == "states" else "id, name"
    rows = db.query_all(f"SELECT {cols} FROM {table} {where_sql} ORDER BY id ASC LIMIT %s", [*params, limit])
    return {"kind": key, "count": len(rows), "items": rows}


def list_projects(
    projectstates_id: int | None = None,
    projecttypes_id: int | None = None,
    priority: int | None = None,
    projects_id: int | None = None,
    users_id: int | None = None,
    groups_id: int | None = None,
    search: str | None = None,
    limit: int = 20,
    **_kwargs: Any,
) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    where = ["p.is_deleted = 0", "p.is_template = 0"]
    params: list[Any] = []

    if projectstates_id is not None:
        where.append("p.projectstates_id = %s")
        params.append(int(projectstates_id))
    if projecttypes_id is not None:
        where.append("p.projecttypes_id = %s")
        params.append(int(projecttypes_id))
    if priority is not None:
        where.append("p.priority = %s")
        params.append(int(priority))
    if projects_id is not None:
        where.append("p.projects_id = %s")
        params.append(int(projects_id))
    if users_id is not None:
        where.append("p.users_id = %s")
        params.append(int(users_id))
    if groups_id is not None:
        where.append("p.groups_id = %s")
        params.append(int(groups_id))
    if search:
        like = f"%{search}%"
        where.append("(p.name LIKE %s OR p.code LIKE %s OR p.content LIKE %s)")
        params.extend([like, like, like])

    sql = (
        "SELECT p.id, p.entities_id, p.projects_id, p.name, p.code, p.priority, p.percent_done, "
        "p.projectstates_id, ps.name AS state_name, p.projecttypes_id, pt.name AS type_name, "
        "p.users_id, u.name AS manager_username, p.groups_id, g.name AS group_name, "
        "p.plan_start_date, p.plan_end_date, p.real_start_date, p.real_end_date, p.date_mod, "
        "(SELECT COUNT(*) FROM glpi_projecttasks t WHERE t.projects_id = p.id AND t.is_deleted = 0 AND t.is_template = 0) AS task_count, "
        "(SELECT COALESCE(SUM(c.cost), 0) FROM glpi_projectcosts c WHERE c.projects_id = p.id) AS total_cost "
        "FROM glpi_projects p "
        "LEFT JOIN glpi_projectstates ps ON ps.id = p.projectstates_id "
        "LEFT JOIN glpi_projecttypes pt ON pt.id = p.projecttypes_id "
        "LEFT JOIN glpi_users u ON u.id = p.users_id "
        "LEFT JOIN glpi_groups g ON g.id = p.groups_id "
        f"WHERE {' AND '.join(where)} "
        "ORDER BY p.id DESC LIMIT %s"
    )
    rows = db.query_all(sql, [*params, limit])
    return {"count": len(rows), "projects": rows}


def get_project(project_id: int, **_kwargs: Any) -> dict[str, Any]:
    pid = int(project_id)
    project = db.query_one(
        "SELECT p.*, ps.name AS state_name, pt.name AS type_name, "
        "u.name AS manager_username, g.name AS group_name "
        "FROM glpi_projects p "
        "LEFT JOIN glpi_projectstates ps ON ps.id = p.projectstates_id "
        "LEFT JOIN glpi_projecttypes pt ON pt.id = p.projecttypes_id "
        "LEFT JOIN glpi_users u ON u.id = p.users_id "
        "LEFT JOIN glpi_groups g ON g.id = p.groups_id "
        "WHERE p.id = %s AND p.is_deleted = 0",
        (pid,),
    )
    if not project:
        return {"error": f"Project #{pid} not found."}

    sub_projects = db.query_all(
        "SELECT id, name, code, priority, percent_done, projectstates_id, plan_start_date, plan_end_date "
        "FROM glpi_projects WHERE projects_id = %s AND is_deleted = 0 AND is_template = 0 ORDER BY id ASC",
        (pid,),
    )
    tasks = db.query_all(
        "SELECT t.id, t.projecttasks_id, t.name, t.percent_done, t.is_milestone, "
        "t.projectstates_id, ps.name AS state_name, t.projecttasktypes_id, tt.name AS task_type_name, "
        "t.users_id, t.plan_start_date, t.plan_end_date, t.planned_duration, t.effective_duration "
        "FROM glpi_projecttasks t "
        "LEFT JOIN glpi_projectstates ps ON ps.id = t.projectstates_id "
        "LEFT JOIN glpi_projecttasktypes tt ON tt.id = t.projecttasktypes_id "
        "WHERE t.projects_id = %s AND t.is_deleted = 0 AND t.is_template = 0 ORDER BY t.id ASC",
        (pid,),
    )
    team = db.query_all("SELECT id, itemtype, items_id FROM glpi_projectteams WHERE projects_id = %s ORDER BY id ASC", (pid,))
    costs = db.query_all("SELECT * FROM glpi_projectcosts WHERE projects_id = %s ORDER BY id ASC", (pid,))
    linked_items = db.query_all("SELECT id, itemtype, items_id FROM glpi_items_projects WHERE projects_id = %s ORDER BY id ASC", (pid,))
    linked_itil = db.query_all("SELECT id, itemtype, items_id FROM glpi_itils_projects WHERE projects_id = %s ORDER BY id ASC", (pid,))
    documents = db.query_all(
        "SELECT d.id AS document_id, d.name, d.filename, d.mime "
        "FROM glpi_documents_items di INNER JOIN glpi_documents d ON d.id = di.documents_id "
        "WHERE di.itemtype = 'Project' AND di.items_id = %s AND d.is_deleted = 0",
        (pid,),
    )
    return {
        "project": project,
        "sub_projects": sub_projects,
        "tasks": tasks,
        "team": team,
        "costs": costs,
        "linked_items": linked_items,
        "linked_itil": linked_itil,
        "documents": documents,
    }


def list_project_tasks(
    project_id: int | None = None,
    projecttasks_id: int | None = None,
    projectstates_id: int | None = None,
    projecttasktypes_id: int | None = None,
    is_milestone: int | None = None,
    search: str | None = None,
    limit: int = 50,
    **_kwargs: Any,
) -> dict[str, Any]:
    limit = max(1, min(int(limit), 200))
    where = ["t.is_deleted = 0", "t.is_template = 0"]
    params: list[Any] = []

    if project_id is not None:
        where.append("t.projects_id = %s")
        params.append(int(project_id))
    if projecttasks_id is not None:
        where.append("t.projecttasks_id = %s")
        params.append(int(projecttasks_id))
    if projectstates_id is not None:
        where.append("t.projectstates_id = %s")
        params.append(int(projectstates_id))
    if projecttasktypes_id is not None:
        where.append("t.projecttasktypes_id = %s")
        params.append(int(projecttasktypes_id))
    if is_milestone is not None:
        where.append("t.is_milestone = %s")
        params.append(int(is_milestone))
    if search:
        like = f"%{search}%"
        where.append("(t.name LIKE %s OR t.content LIKE %s)")
        params.extend([like, like])

    sql = (
        "SELECT t.id, t.projects_id, p.name AS project_name, t.projecttasks_id, t.name, "
        "t.percent_done, t.is_milestone, t.projectstates_id, ps.name AS state_name, "
        "t.projecttasktypes_id, tt.name AS task_type_name, t.users_id, "
        "t.plan_start_date, t.plan_end_date, t.planned_duration, t.effective_duration, t.date_mod "
        "FROM glpi_projecttasks t "
        "LEFT JOIN glpi_projects p ON p.id = t.projects_id "
        "LEFT JOIN glpi_projectstates ps ON ps.id = t.projectstates_id "
        "LEFT JOIN glpi_projecttasktypes tt ON tt.id = t.projecttasktypes_id "
        f"WHERE {' AND '.join(where)} "
        "ORDER BY t.id DESC LIMIT %s"
    )
    rows = db.query_all(sql, [*params, limit])
    return {"count": len(rows), "tasks": rows}


def get_project_task(task_id: int, **_kwargs: Any) -> dict[str, Any]:
    tid = int(task_id)
    task = db.query_one(
        "SELECT t.*, p.name AS project_name, ps.name AS state_name, tt.name AS task_type_name "
        "FROM glpi_projecttasks t "
        "LEFT JOIN glpi_projects p ON p.id = t.projects_id "
        "LEFT JOIN glpi_projectstates ps ON ps.id = t.projectstates_id "
        "LEFT JOIN glpi_projecttasktypes tt ON tt.id = t.projecttasktypes_id "
        "WHERE t.id = %s AND t.is_deleted = 0",
        (tid,),
    )
    if not task:
        return {"error": f"ProjectTask #{tid} not found."}

    sub_tasks = db.query_all(
        "SELECT id, name, percent_done, is_milestone, projectstates_id, plan_start_date, plan_end_date "
        "FROM glpi_projecttasks WHERE projecttasks_id = %s AND is_deleted = 0 AND is_template = 0 ORDER BY id ASC",
        (tid,),
    )
    team = db.query_all("SELECT id, itemtype, items_id FROM glpi_projecttaskteams WHERE projecttasks_id = %s ORDER BY id ASC", (tid,))
    dependencies = db.query_all(
        "SELECT id, projecttasks_id_source, projecttasks_id_target, type, lag, lead "
        "FROM glpi_projecttasklinks WHERE projecttasks_id_source = %s OR projecttasks_id_target = %s ORDER BY id ASC",
        (tid, tid),
    )
    linked_tickets = db.query_all(
        "SELECT pt.id AS link_id, tk.id AS ticket_id, tk.name, tk.status, tk.priority "
        "FROM glpi_projecttasks_tickets pt INNER JOIN glpi_tickets tk ON tk.id = pt.tickets_id "
        "WHERE pt.projecttasks_id = %s AND tk.is_deleted = 0 ORDER BY tk.id ASC",
        (tid,),
    )
    documents = db.query_all(
        "SELECT d.id AS document_id, d.name, d.filename, d.mime "
        "FROM glpi_documents_items di INNER JOIN glpi_documents d ON d.id = di.documents_id "
        "WHERE di.itemtype = 'ProjectTask' AND di.items_id = %s AND d.is_deleted = 0",
        (tid,),
    )
    return {
        "task": task,
        "sub_tasks": sub_tasks,
        "team": team,
        "dependencies": dependencies,
        "linked_tickets": linked_tickets,
        "documents": documents,
    }


def create_project(
    name: str,
    code: str | None = None,
    content: str = "",
    comment: str | None = None,
    priority: int = 3,
    entities_id: int = 0,
    is_recursive: int = 0,
    projects_id: int = 0,
    projectstates_id: int = 0,
    projecttypes_id: int = 0,
    users_id: int | None = None,
    groups_id: int = 0,
    plan_start_date: str | None = None,
    plan_end_date: str | None = None,
    real_start_date: str | None = None,
    real_end_date: str | None = None,
    percent_done: int = 0,
    auto_percent_done: int = 0,
    show_on_global_gantt: int = 0,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    uid = int(users_id) if users_id is not None else int((context or {}).get("user_id") or 0)
    _, project_id = db.execute(
        "INSERT INTO glpi_projects "
        "(entities_id, is_recursive, projects_id, projectstates_id, projecttypes_id, "
        "name, code, content, comment, priority, users_id, groups_id, "
        "plan_start_date, plan_end_date, real_start_date, real_end_date, "
        "percent_done, auto_percent_done, show_on_global_gantt, is_deleted, is_template, date, date_creation, date_mod) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, 0, NOW(), NOW(), NOW())",
        (
            int(entities_id),
            int(is_recursive),
            int(projects_id),
            int(projectstates_id),
            int(projecttypes_id),
            name.strip(),
            code,
            content.strip(),
            comment,
            int(priority),
            uid,
            int(groups_id),
            plan_start_date,
            plan_end_date,
            real_start_date,
            real_end_date,
            int(percent_done),
            int(auto_percent_done),
            int(show_on_global_gantt),
        ),
    )
    return {"created": True, "project_id": project_id, "name": name.strip()}


def update_project(
    project_id: int,
    name: str | None = None,
    code: str | None = None,
    content: str | None = None,
    comment: str | None = None,
    priority: int | None = None,
    entities_id: int | None = None,
    is_recursive: int | None = None,
    projects_id: int | None = None,
    projectstates_id: int | None = None,
    projecttypes_id: int | None = None,
    users_id: int | None = None,
    groups_id: int | None = None,
    plan_start_date: str | None = None,
    plan_end_date: str | None = None,
    real_start_date: str | None = None,
    real_end_date: str | None = None,
    percent_done: int | None = None,
    auto_percent_done: int | None = None,
    show_on_global_gantt: int | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    pid = int(project_id)
    updates: dict[str, Any] = {
        "name": name.strip() if name is not None else None,
        "code": code,
        "content": content.strip() if content is not None else None,
        "comment": comment,
        "priority": int(priority) if priority is not None else None,
        "entities_id": int(entities_id) if entities_id is not None else None,
        "is_recursive": int(is_recursive) if is_recursive is not None else None,
        "projects_id": int(projects_id) if projects_id is not None else None,
        "projectstates_id": int(projectstates_id) if projectstates_id is not None else None,
        "projecttypes_id": int(projecttypes_id) if projecttypes_id is not None else None,
        "users_id": int(users_id) if users_id is not None else None,
        "groups_id": int(groups_id) if groups_id is not None else None,
        "plan_start_date": plan_start_date,
        "plan_end_date": plan_end_date,
        "real_start_date": real_start_date,
        "real_end_date": real_end_date,
        "percent_done": int(percent_done) if percent_done is not None else None,
        "auto_percent_done": int(auto_percent_done) if auto_percent_done is not None else None,
        "show_on_global_gantt": int(show_on_global_gantt) if show_on_global_gantt is not None else None,
    }
    sets = [f"{col} = %s" for col, val in updates.items() if val is not None]
    params = [val for val in updates.values() if val is not None]
    if not sets:
        return {"error": "No fields provided to update."}

    sets.append("date_mod = NOW()")
    params.append(pid)
    rowcount, _ = db.execute(f"UPDATE glpi_projects SET {', '.join(sets)} WHERE id = %s AND is_deleted = 0", params)
    if rowcount == 0:
        return {"error": f"Project #{pid} not found."}
    return {"updated": True, "project_id": pid}


def create_project_task(
    project_id: int,
    name: str,
    content: str = "",
    comment: str | None = None,
    projecttasks_id: int = 0,
    entities_id: int | None = None,
    is_recursive: int = 0,
    plan_start_date: str | None = None,
    plan_end_date: str | None = None,
    real_start_date: str | None = None,
    real_end_date: str | None = None,
    planned_duration: int = 0,
    effective_duration: int = 0,
    projectstates_id: int = 0,
    auto_projectstates: int = 0,
    projecttasktypes_id: int = 0,
    users_id: int | None = None,
    percent_done: int = 0,
    auto_percent_done: int = 0,
    is_milestone: int = 0,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    pid = int(project_id)
    proj = db.query_one("SELECT id, entities_id FROM glpi_projects WHERE id = %s AND is_deleted = 0", (pid,))
    if not proj:
        return {"error": f"Project #{pid} not found."}

    ent_id = int(entities_id) if entities_id is not None else int(proj["entities_id"])
    uid = int(users_id) if users_id is not None else int((context or {}).get("user_id") or 0)
    task_uuid = str(uuid.uuid4())

    _, task_id = db.execute(
        "INSERT INTO glpi_projecttasks "
        "(uuid, projects_id, projecttasks_id, entities_id, is_recursive, name, content, comment, "
        "plan_start_date, plan_end_date, real_start_date, real_end_date, "
        "planned_duration, effective_duration, projectstates_id, auto_projectstates, projecttasktypes_id, "
        "users_id, percent_done, auto_percent_done, is_milestone, is_deleted, is_template, date_creation, date_mod) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, 0, NOW(), NOW())",
        (
            task_uuid,
            pid,
            int(projecttasks_id),
            ent_id,
            int(is_recursive),
            name.strip(),
            content.strip(),
            comment,
            plan_start_date,
            plan_end_date,
            real_start_date,
            real_end_date,
            int(planned_duration),
            int(effective_duration),
            int(projectstates_id),
            int(auto_projectstates),
            int(projecttasktypes_id),
            uid,
            int(percent_done),
            int(auto_percent_done),
            int(is_milestone),
        ),
    )
    return {"created": True, "task_id": task_id, "project_id": pid, "name": name.strip()}


def update_project_task(
    task_id: int,
    name: str | None = None,
    content: str | None = None,
    comment: str | None = None,
    projecttasks_id: int | None = None,
    plan_start_date: str | None = None,
    plan_end_date: str | None = None,
    real_start_date: str | None = None,
    real_end_date: str | None = None,
    planned_duration: int | None = None,
    effective_duration: int | None = None,
    projectstates_id: int | None = None,
    auto_projectstates: int | None = None,
    projecttasktypes_id: int | None = None,
    users_id: int | None = None,
    percent_done: int | None = None,
    auto_percent_done: int | None = None,
    is_milestone: int | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    tid = int(task_id)
    updates: dict[str, Any] = {
        "name": name.strip() if name is not None else None,
        "content": content.strip() if content is not None else None,
        "comment": comment,
        "projecttasks_id": int(projecttasks_id) if projecttasks_id is not None else None,
        "plan_start_date": plan_start_date,
        "plan_end_date": plan_end_date,
        "real_start_date": real_start_date,
        "real_end_date": real_end_date,
        "planned_duration": int(planned_duration) if planned_duration is not None else None,
        "effective_duration": int(effective_duration) if effective_duration is not None else None,
        "projectstates_id": int(projectstates_id) if projectstates_id is not None else None,
        "auto_projectstates": int(auto_projectstates) if auto_projectstates is not None else None,
        "projecttasktypes_id": int(projecttasktypes_id) if projecttasktypes_id is not None else None,
        "users_id": int(users_id) if users_id is not None else None,
        "percent_done": int(percent_done) if percent_done is not None else None,
        "auto_percent_done": int(auto_percent_done) if auto_percent_done is not None else None,
        "is_milestone": int(is_milestone) if is_milestone is not None else None,
    }
    sets = [f"{col} = %s" for col, val in updates.items() if val is not None]
    params = [val for val in updates.values() if val is not None]
    if not sets:
        return {"error": "No fields provided to update."}

    sets.append("date_mod = NOW()")
    params.append(tid)
    rowcount, _ = db.execute(f"UPDATE glpi_projecttasks SET {', '.join(sets)} WHERE id = %s AND is_deleted = 0", params)
    if rowcount == 0:
        return {"error": f"ProjectTask #{tid} not found."}
    return {"updated": True, "task_id": tid}


def manage_project_team(
    target: str,
    target_id: int,
    action: str,
    itemtype: str,
    items_id: int,
    **_kwargs: Any,
) -> dict[str, Any]:
    tgt = target.lower().strip()
    act = action.lower().strip()
    if tgt == "project":
        table, fk = "glpi_projectteams", "projects_id"
    elif tgt == "task":
        table, fk = "glpi_projecttaskteams", "projecttasks_id"
    else:
        return {"error": f"Unsupported target '{target}'. Choose 'project' or 'task'."}

    if itemtype not in TEAM_ITEMTYPES:
        return {"error": f"Unsupported team itemtype '{itemtype}'. Choose from: {sorted(TEAM_ITEMTYPES)}"}

    tid = int(target_id)
    iid = int(items_id)
    if act == "add":
        existing = db.query_one(
            f"SELECT id FROM {table} WHERE {fk} = %s AND itemtype = %s AND items_id = %s",
            (tid, itemtype, iid),
        )
        if existing:
            return {"added": True, "already_exists": True, "id": existing["id"]}
        _, row_id = db.execute(
            f"INSERT INTO {table} ({fk}, itemtype, items_id) VALUES (%s, %s, %s)",
            (tid, itemtype, iid),
        )
        return {"added": True, "id": row_id, "target": tgt, "target_id": tid, "itemtype": itemtype, "items_id": iid}
    if act == "remove":
        rowcount, _ = db.execute(
            f"DELETE FROM {table} WHERE {fk} = %s AND itemtype = %s AND items_id = %s",
            (tid, itemtype, iid),
        )
        return {"removed": rowcount > 0, "target": tgt, "target_id": tid, "itemtype": itemtype, "items_id": iid}
    return {"error": f"Unsupported action '{action}'. Choose 'add' or 'remove'."}


def manage_project_cost(
    action: str,
    project_id: int | None = None,
    cost_id: int | None = None,
    name: str | None = None,
    cost: float | None = None,
    begin_date: str | None = None,
    end_date: str | None = None,
    budgets_id: int | None = None,
    comment: str | None = None,
    entities_id: int | None = None,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    uid = int((context or {}).get("user_id") or 0)

    if act == "add":
        if project_id is None:
            return {"error": "project_id is required when action='add'."}
        pid = int(project_id)
        proj = db.query_one("SELECT id, entities_id FROM glpi_projects WHERE id = %s AND is_deleted = 0", (pid,))
        if not proj:
            return {"error": f"Project #{pid} not found."}
        ent_id = int(entities_id) if entities_id is not None else int(proj["entities_id"])
        _, new_id = db.execute(
            "INSERT INTO glpi_projectcosts "
            "(projects_id, name, comment, begin_date, end_date, cost, budgets_id, entities_id, "
            "users_id, users_id_lastupdater, date_creation, date_mod) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())",
            (
                pid,
                name or "Project Cost",
                comment,
                begin_date,
                end_date,
                float(cost or 0),
                int(budgets_id or 0),
                ent_id,
                uid,
                uid,
            ),
        )
        return {"created": True, "cost_id": new_id, "project_id": pid}

    if act == "update":
        if cost_id is None:
            return {"error": "cost_id is required when action='update'."}
        cid = int(cost_id)
        updates: dict[str, Any] = {
            "name": name,
            "comment": comment,
            "begin_date": begin_date,
            "end_date": end_date,
            "cost": float(cost) if cost is not None else None,
            "budgets_id": int(budgets_id) if budgets_id is not None else None,
        }
        sets = [f"{col} = %s" for col, val in updates.items() if val is not None]
        params = [val for val in updates.values() if val is not None]
        if not sets:
            return {"error": "No fields provided to update."}
        sets.extend(["users_id_lastupdater = %s", "date_mod = NOW()"])
        params.extend([uid, cid])
        rowcount, _ = db.execute(f"UPDATE glpi_projectcosts SET {', '.join(sets)} WHERE id = %s", params)
        if rowcount == 0:
            return {"error": f"ProjectCost #{cid} not found."}
        return {"updated": True, "cost_id": cid}

    if act == "delete":
        if cost_id is None:
            return {"error": "cost_id is required when action='delete'."}
        cid = int(cost_id)
        rowcount, _ = db.execute("DELETE FROM glpi_projectcosts WHERE id = %s", (cid,))
        return {"deleted": rowcount > 0, "cost_id": cid}

    return {"error": f"Unsupported action '{action}'. Choose 'add', 'update', or 'delete'."}


def link_project_task_dependency(
    action: str,
    source_task_id: int,
    target_task_id: int,
    link_type: int = 0,
    lag: int = 0,
    lead: int = 0,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    src_id = int(source_task_id)
    tgt_id = int(target_task_id)

    if act == "add":
        src = db.query_one("SELECT id, uuid FROM glpi_projecttasks WHERE id = %s AND is_deleted = 0", (src_id,))
        tgt = db.query_one("SELECT id, uuid FROM glpi_projecttasks WHERE id = %s AND is_deleted = 0", (tgt_id,))
        if not src or not tgt:
            return {"error": "Both source_task_id and target_task_id must exist."}

        src_uuid = src["uuid"] or str(uuid.uuid4())
        if not src["uuid"]:
            db.execute("UPDATE glpi_projecttasks SET uuid = %s WHERE id = %s", (src_uuid, src_id))
        tgt_uuid = tgt["uuid"] or str(uuid.uuid4())
        if not tgt["uuid"]:
            db.execute("UPDATE glpi_projecttasks SET uuid = %s WHERE id = %s", (tgt_uuid, tgt_id))

        existing = db.query_one(
            "SELECT id FROM glpi_projecttasklinks WHERE projecttasks_id_source = %s AND projecttasks_id_target = %s",
            (src_id, tgt_id),
        )
        if existing:
            return {"linked": True, "already_exists": True, "id": existing["id"]}

        _, link_id = db.execute(
            "INSERT INTO glpi_projecttasklinks "
            "(projecttasks_id_source, source_uuid, projecttasks_id_target, target_uuid, type, lag, lead) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s)",
            (src_id, src_uuid, tgt_id, tgt_uuid, int(link_type), int(lag), int(lead)),
        )
        return {"linked": True, "id": link_id, "source_task_id": src_id, "target_task_id": tgt_id}

    if act == "remove":
        rowcount, _ = db.execute(
            "DELETE FROM glpi_projecttasklinks WHERE projecttasks_id_source = %s AND projecttasks_id_target = %s",
            (src_id, tgt_id),
        )
        return {"removed": rowcount > 0, "source_task_id": src_id, "target_task_id": tgt_id}

    return {"error": f"Unsupported action '{action}'. Choose 'add' or 'remove'."}


def manage_project_links(
    link_kind: str,
    action: str,
    project_id: int | None = None,
    task_id: int | None = None,
    itemtype: str | None = None,
    items_id: int | None = None,
    ticket_id: int | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    kind = link_kind.lower().strip()
    act = action.lower().strip()
    if act not in ("add", "remove"):
        return {"error": f"Unsupported action '{action}'. Choose 'add' or 'remove'."}

    if kind == "item":
        if project_id is None or not itemtype or items_id is None:
            return {"error": "project_id, itemtype, and items_id are required for link_kind='item'."}
        pid, iid = int(project_id), int(items_id)
        if act == "add":
            existing = db.query_one(
                "SELECT id FROM glpi_items_projects WHERE projects_id = %s AND itemtype = %s AND items_id = %s",
                (pid, itemtype, iid),
            )
            if existing:
                return {"linked": True, "already_exists": True, "id": existing["id"]}
            _, link_id = db.execute(
                "INSERT INTO glpi_items_projects (projects_id, itemtype, items_id) VALUES (%s, %s, %s)",
                (pid, itemtype, iid),
            )
            return {"linked": True, "id": link_id}
        rowcount, _ = db.execute(
            "DELETE FROM glpi_items_projects WHERE projects_id = %s AND itemtype = %s AND items_id = %s",
            (pid, itemtype, iid),
        )
        return {"removed": rowcount > 0}

    if kind == "itil":
        if project_id is None or itemtype not in ITIL_LINK_ITEMTYPES or items_id is None:
            return {"error": f"project_id, items_id, and itemtype in {sorted(ITIL_LINK_ITEMTYPES)} are required for link_kind='itil'."}
        pid, iid = int(project_id), int(items_id)
        if act == "add":
            existing = db.query_one(
                "SELECT id FROM glpi_itils_projects WHERE itemtype = %s AND items_id = %s AND projects_id = %s",
                (itemtype, iid, pid),
            )
            if existing:
                return {"linked": True, "already_exists": True, "id": existing["id"]}
            _, link_id = db.execute(
                "INSERT INTO glpi_itils_projects (itemtype, items_id, projects_id) VALUES (%s, %s, %s)",
                (itemtype, iid, pid),
            )
            return {"linked": True, "id": link_id}
        rowcount, _ = db.execute(
            "DELETE FROM glpi_itils_projects WHERE itemtype = %s AND items_id = %s AND projects_id = %s",
            (itemtype, iid, pid),
        )
        return {"removed": rowcount > 0}

    if kind == "task_ticket":
        if task_id is None or ticket_id is None:
            return {"error": "task_id and ticket_id are required for link_kind='task_ticket'."}
        tid, tk_id = int(task_id), int(ticket_id)
        if act == "add":
            existing = db.query_one(
                "SELECT id FROM glpi_projecttasks_tickets WHERE tickets_id = %s AND projecttasks_id = %s",
                (tk_id, tid),
            )
            if existing:
                return {"linked": True, "already_exists": True, "id": existing["id"]}
            _, link_id = db.execute(
                "INSERT INTO glpi_projecttasks_tickets (tickets_id, projecttasks_id) VALUES (%s, %s)",
                (tk_id, tid),
            )
            return {"linked": True, "id": link_id}
        rowcount, _ = db.execute(
            "DELETE FROM glpi_projecttasks_tickets WHERE tickets_id = %s AND projecttasks_id = %s",
            (tk_id, tid),
        )
        return {"removed": rowcount > 0}

    return {"error": f"Unsupported link_kind '{link_kind}'. Choose 'item', 'itil', or 'task_ticket'."}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_project_metadata",
            "description": "List GLPI Project lookup metadata: states, types, task_types, or budgets.",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["states", "types", "task_types", "budgets"]},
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
            "name": "list_projects",
            "description": "List GLPI Projects with state, type, manager, task count, and total cost.",
            "parameters": {
                "type": "object",
                "properties": {
                    "projectstates_id": {"type": "integer"},
                    "projecttypes_id": {"type": "integer"},
                    "priority": {"type": "integer"},
                    "projects_id": {"type": "integer"},
                    "users_id": {"type": "integer"},
                    "groups_id": {"type": "integer"},
                    "search": {"type": "string"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_project",
            "description": "Get full GLPI Project details including sub-projects, tasks, team, costs, linked items/ITIL, and documents.",
            "parameters": {
                "type": "object",
                "properties": {"project_id": {"type": "integer"}},
                "required": ["project_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_project_tasks",
            "description": "List GLPI Project Tasks with state, task type, milestone, and schedule.",
            "parameters": {
                "type": "object",
                "properties": {
                    "project_id": {"type": "integer"},
                    "projecttasks_id": {"type": "integer"},
                    "projectstates_id": {"type": "integer"},
                    "projecttasktypes_id": {"type": "integer"},
                    "is_milestone": {"type": "integer"},
                    "search": {"type": "string"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_project_task",
            "description": "Get full GLPI ProjectTask details including sub-tasks, team, dependencies, linked tickets, and documents.",
            "parameters": {
                "type": "object",
                "properties": {"task_id": {"type": "integer"}},
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_project",
            "description": "Create a GLPI Project.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "code": {"type": "string"},
                    "content": {"type": "string"},
                    "comment": {"type": "string"},
                    "priority": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "is_recursive": {"type": "integer"},
                    "projects_id": {"type": "integer"},
                    "projectstates_id": {"type": "integer"},
                    "projecttypes_id": {"type": "integer"},
                    "users_id": {"type": "integer"},
                    "groups_id": {"type": "integer"},
                    "plan_start_date": {"type": "string"},
                    "plan_end_date": {"type": "string"},
                    "real_start_date": {"type": "string"},
                    "real_end_date": {"type": "string"},
                    "percent_done": {"type": "integer"},
                    "auto_percent_done": {"type": "integer"},
                    "show_on_global_gantt": {"type": "integer"},
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_project",
            "description": "Update a GLPI Project.",
            "parameters": {
                "type": "object",
                "properties": {
                    "project_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "code": {"type": "string"},
                    "content": {"type": "string"},
                    "comment": {"type": "string"},
                    "priority": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "is_recursive": {"type": "integer"},
                    "projects_id": {"type": "integer"},
                    "projectstates_id": {"type": "integer"},
                    "projecttypes_id": {"type": "integer"},
                    "users_id": {"type": "integer"},
                    "groups_id": {"type": "integer"},
                    "plan_start_date": {"type": "string"},
                    "plan_end_date": {"type": "string"},
                    "real_start_date": {"type": "string"},
                    "real_end_date": {"type": "string"},
                    "percent_done": {"type": "integer"},
                    "auto_percent_done": {"type": "integer"},
                    "show_on_global_gantt": {"type": "integer"},
                },
                "required": ["project_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_project_task",
            "description": "Create a task under a GLPI Project.",
            "parameters": {
                "type": "object",
                "properties": {
                    "project_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "content": {"type": "string"},
                    "comment": {"type": "string"},
                    "projecttasks_id": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "is_recursive": {"type": "integer"},
                    "plan_start_date": {"type": "string"},
                    "plan_end_date": {"type": "string"},
                    "real_start_date": {"type": "string"},
                    "real_end_date": {"type": "string"},
                    "planned_duration": {"type": "integer"},
                    "effective_duration": {"type": "integer"},
                    "projectstates_id": {"type": "integer"},
                    "auto_projectstates": {"type": "integer"},
                    "projecttasktypes_id": {"type": "integer"},
                    "users_id": {"type": "integer"},
                    "percent_done": {"type": "integer"},
                    "auto_percent_done": {"type": "integer"},
                    "is_milestone": {"type": "integer"},
                },
                "required": ["project_id", "name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_project_task",
            "description": "Update a GLPI Project Task.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "content": {"type": "string"},
                    "comment": {"type": "string"},
                    "projecttasks_id": {"type": "integer"},
                    "plan_start_date": {"type": "string"},
                    "plan_end_date": {"type": "string"},
                    "real_start_date": {"type": "string"},
                    "real_end_date": {"type": "string"},
                    "planned_duration": {"type": "integer"},
                    "effective_duration": {"type": "integer"},
                    "projectstates_id": {"type": "integer"},
                    "auto_projectstates": {"type": "integer"},
                    "projecttasktypes_id": {"type": "integer"},
                    "users_id": {"type": "integer"},
                    "percent_done": {"type": "integer"},
                    "auto_percent_done": {"type": "integer"},
                    "is_milestone": {"type": "integer"},
                },
                "required": ["task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_project_team",
            "description": "Add or remove a User, Group, Supplier, or Contact on a Project or ProjectTask team.",
            "parameters": {
                "type": "object",
                "properties": {
                    "target": {"type": "string", "enum": ["project", "task"]},
                    "target_id": {"type": "integer"},
                    "action": {"type": "string", "enum": ["add", "remove"]},
                    "itemtype": {"type": "string", "enum": ["User", "Group", "Supplier", "Contact"]},
                    "items_id": {"type": "integer"},
                },
                "required": ["target", "target_id", "action", "itemtype", "items_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_project_cost",
            "description": "Add, update, or delete a cost entry on a GLPI Project.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["add", "update", "delete"]},
                    "project_id": {"type": "integer"},
                    "cost_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "cost": {"type": "number"},
                    "begin_date": {"type": "string"},
                    "end_date": {"type": "string"},
                    "budgets_id": {"type": "integer"},
                    "comment": {"type": "string"},
                    "entities_id": {"type": "integer"},
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "link_project_task_dependency",
            "description": "Add or remove a dependency link between two GLPI Project Tasks.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["add", "remove"]},
                    "source_task_id": {"type": "integer"},
                    "target_task_id": {"type": "integer"},
                    "link_type": {"type": "integer"},
                    "lag": {"type": "integer"},
                    "lead": {"type": "integer"},
                },
                "required": ["action", "source_task_id", "target_task_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_project_links",
            "description": "Link or unlink assets (item), ITIL items (Ticket/Problem/Change), or Tickets to a ProjectTask (task_ticket).",
            "parameters": {
                "type": "object",
                "properties": {
                    "link_kind": {"type": "string", "enum": ["item", "itil", "task_ticket"]},
                    "action": {"type": "string", "enum": ["add", "remove"]},
                    "project_id": {"type": "integer"},
                    "task_id": {"type": "integer"},
                    "itemtype": {"type": "string"},
                    "items_id": {"type": "integer"},
                    "ticket_id": {"type": "integer"},
                },
                "required": ["link_kind", "action"],
            },
        },
    },
]

HANDLERS = {
    "list_project_metadata": list_project_metadata,
    "list_projects": list_projects,
    "get_project": get_project,
    "list_project_tasks": list_project_tasks,
    "get_project_task": get_project_task,
    "create_project": create_project,
    "update_project": update_project,
    "create_project_task": create_project_task,
    "update_project_task": update_project_task,
    "manage_project_team": manage_project_team,
    "manage_project_cost": manage_project_cost,
    "link_project_task_dependency": link_project_task_dependency,
    "manage_project_links": manage_project_links,
}

WRITE_TOOLS = {
    "create_project",
    "update_project",
    "create_project_task",
    "update_project_task",
    "manage_project_team",
    "manage_project_cost",
    "link_project_task_dependency",
    "manage_project_links",
}
