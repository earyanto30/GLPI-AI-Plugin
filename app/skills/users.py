from typing import Any

from app import db


def search_users(
    search: str | None = None,
    active_only: bool = True,
    limit: int = 20,
    **_kwargs: Any,
) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    where = ["u.is_deleted = 0"]
    params: list[Any] = []

    if active_only:
        where.append("u.is_active = 1")
    if search:
        like = f"%{search}%"
        where.append("(u.name LIKE %s OR u.realname LIKE %s OR u.firstname LIKE %s OR ue.email LIKE %s)")
        params.extend([like, like, like, like])

    sql = (
        "SELECT u.id, u.name, u.realname, u.firstname, ue.email, u.phone, u.mobile, "
        "u.is_active, u.last_login, u.profiles_id, p.name AS default_profile, u.entities_id "
        "FROM glpi_users u "
        "LEFT JOIN glpi_profiles p ON p.id = u.profiles_id "
        "LEFT JOIN glpi_useremails ue ON ue.users_id = u.id AND ue.is_default = 1 "
        f"WHERE {' AND '.join(where)} "
        "ORDER BY u.id ASC LIMIT %s"
    )
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"count": len(rows), "users": rows}


def get_user(user_id: int | None = None, username: str | None = None, **_kwargs: Any) -> dict[str, Any]:
    if user_id is None and not username:
        return {"error": "Provide user_id or username."}

    if user_id is not None:
        user = db.query_one(
            "SELECT u.id, u.name, u.realname, u.firstname, u.phone, u.mobile, u.is_active, "
            "u.last_login, u.profiles_id, p.name AS default_profile, u.entities_id, u.locations_id, u.comment "
            "FROM glpi_users u LEFT JOIN glpi_profiles p ON p.id = u.profiles_id "
            "WHERE u.id = %s AND u.is_deleted = 0",
            (int(user_id),),
        )
    else:
        user = db.query_one(
            "SELECT u.id, u.name, u.realname, u.firstname, u.phone, u.mobile, u.is_active, "
            "u.last_login, u.profiles_id, p.name AS default_profile, u.entities_id, u.locations_id, u.comment "
            "FROM glpi_users u LEFT JOIN glpi_profiles p ON p.id = u.profiles_id "
            "WHERE u.name = %s AND u.is_deleted = 0",
            (str(username).strip(),),
        )

    if not user:
        return {"error": "User not found."}

    uid = int(user["id"])
    emails = db.query_all("SELECT id, email, is_default FROM glpi_useremails WHERE users_id = %s", (uid,))
    groups = db.query_all(
        "SELECT gu.groups_id, g.name, g.completename, gu.is_manager "
        "FROM glpi_groups_users gu INNER JOIN glpi_groups g ON g.id = gu.groups_id "
        "WHERE gu.users_id = %s",
        (uid,),
    )
    profiles = db.query_all(
        "SELECT pu.profiles_id, p.name AS profile_name, pu.entities_id, e.name AS entity_name, pu.is_recursive "
        "FROM glpi_profiles_users pu "
        "LEFT JOIN glpi_profiles p ON p.id = pu.profiles_id "
        "LEFT JOIN glpi_entities e ON e.id = pu.entities_id "
        "WHERE pu.users_id = %s",
        (uid,),
    )
    assigned_assets = {}
    for key, tbl in [
        ("computers", "glpi_computers"),
        ("monitors", "glpi_monitors"),
        ("peripherals", "glpi_peripherals"),
        ("printers", "glpi_printers"),
    ]:
        assigned_assets[key] = db.query_all(
            f"SELECT id, name, serial FROM {tbl} WHERE users_id = %s AND is_deleted = 0 AND is_template = 0 LIMIT 20",
            (uid,),
        )

    return {
        "user": user,
        "emails": emails,
        "groups": groups,
        "profiles": profiles,
        "assigned_assets": assigned_assets,
    }


def update_user(
    user_id: int,
    is_active: bool | None = None,
    locations_id: int | None = None,
    phone: str | None = None,
    mobile: str | None = None,
    comment: str | None = None,
    profiles_id: int | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    uid = int(user_id)
    sets: list[str] = []
    params: list[Any] = []

    if is_active is not None:
        sets.append("is_active = %s")
        params.append(1 if is_active else 0)
    if locations_id is not None:
        sets.append("locations_id = %s")
        params.append(int(locations_id))
    if phone is not None:
        sets.append("phone = %s")
        params.append(phone.strip())
    if mobile is not None:
        sets.append("mobile = %s")
        params.append(mobile.strip())
    if comment is not None:
        sets.append("comment = %s")
        params.append(comment.strip())
    if profiles_id is not None:
        sets.append("profiles_id = %s")
        params.append(int(profiles_id))

    if not sets:
        return {"error": "No fields provided to update."}

    sets.append("date_mod = NOW()")
    params.append(uid)
    rowcount, _ = db.execute(f"UPDATE glpi_users SET {', '.join(sets)} WHERE id = %s AND is_deleted = 0", params)
    if rowcount == 0:
        return {"error": f"User #{uid} not found."}
    return {"updated": True, "user_id": uid}


def manage_user_group(
    action: str,
    user_id: int,
    group_id: int,
    is_manager: bool = False,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    uid = int(user_id)
    gid = int(group_id)

    if act == "add":
        existing = db.query_one(
            "SELECT id FROM glpi_groups_users WHERE users_id = %s AND groups_id = %s",
            (uid, gid),
        )
        if existing:
            return {"ok": True, "already_member": True, "user_id": uid, "group_id": gid}
        db.execute(
            "INSERT INTO glpi_groups_users (users_id, groups_id, is_manager) VALUES (%s, %s, %s)",
            (uid, gid, 1 if is_manager else 0),
        )
        return {"ok": True, "action": "added", "user_id": uid, "group_id": gid}
    if act == "remove":
        rowcount, _ = db.execute(
            "DELETE FROM glpi_groups_users WHERE users_id = %s AND groups_id = %s",
            (uid, gid),
        )
        return {"ok": True, "action": "removed", "deleted_rows": rowcount, "user_id": uid, "group_id": gid}
    return {"error": "action must be 'add' or 'remove'."}


def list_groups(search: str | None = None, limit: int = 30, **_kwargs: Any) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    where = ["1=1"]
    params: list[Any] = []
    if search:
        like = f"%{search}%"
        where.append("(name LIKE %s OR completename LIKE %s)")
        params.extend([like, like])

    sql = (
        "SELECT id, name, completename, is_requester, is_assign, is_usergroup "
        f"FROM glpi_groups WHERE {' AND '.join(where)} ORDER BY name ASC LIMIT %s"
    )
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"count": len(rows), "groups": rows}


def list_profiles(**_kwargs: Any) -> dict[str, Any]:
    sql = (
        "SELECT p.id, p.name, p.interface, p.is_default, COUNT(pu.id) AS assigned_users "
        "FROM glpi_profiles p "
        "LEFT JOIN glpi_profiles_users pu ON pu.profiles_id = p.id "
        "GROUP BY p.id, p.name, p.interface, p.is_default "
        "ORDER BY p.id ASC"
    )
    rows = db.query_all(sql)
    return {"count": len(rows), "profiles": rows}


def get_user_tickets(
    user_id: int | None = None,
    username: str | None = None,
    role: str = "all",
    status: int | None = None,
    limit: int = 20,
    **_kwargs: Any,
) -> dict[str, Any]:
    uid = user_id
    if uid is None and username:
        user_row = db.query_one("SELECT id FROM glpi_users WHERE name = %s AND is_deleted = 0", (username.strip(),))
        if not user_row:
            return {"error": f"User '{username}' not found."}
        uid = int(user_row["id"])
    if uid is None:
        return {"error": "Provide user_id or username."}

    role_map = {"requester": 1, "assigned": 2, "observer": 3}
    where = ["tu.users_id = %s", "t.is_deleted = 0"]
    params: list[Any] = [int(uid)]

    if role in role_map:
        where.append("tu.type = %s")
        params.append(role_map[role])
    if status is not None:
        where.append("t.status = %s")
        params.append(int(status))

    limit = max(1, min(int(limit), 100))
    sql = (
        "SELECT t.id, t.name, t.status, t.priority, t.type, t.date, t.date_mod, tu.type AS actor_type "
        "FROM glpi_tickets_users tu "
        "INNER JOIN glpi_tickets t ON t.id = tu.tickets_id "
        f"WHERE {' AND '.join(where)} "
        "ORDER BY t.id DESC LIMIT %s"
    )
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"user_id": int(uid), "count": len(rows), "tickets": rows}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_users",
            "description": "Search GLPI users by username, realname, firstname, or email.",
            "parameters": {
                "type": "object",
                "properties": {
                    "search": {"type": "string"},
                    "active_only": {"type": "boolean", "description": "Default true."},
                    "limit": {"type": "integer", "description": "Default 20, max 100."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_user",
            "description": "Get full GLPI user details including emails, groups, profiles/entities, and assigned assets.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id": {"type": "integer"},
                    "username": {"type": "string"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_user",
            "description": "Update a GLPI user's active status, location, phone, mobile, comment, or default profile.",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id": {"type": "integer"},
                    "is_active": {"type": "boolean"},
                    "locations_id": {"type": "integer"},
                    "phone": {"type": "string"},
                    "mobile": {"type": "string"},
                    "comment": {"type": "string"},
                    "profiles_id": {"type": "integer"},
                },
                "required": ["user_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_user_group",
            "description": "Add or remove a GLPI user from a group.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["add", "remove"]},
                    "user_id": {"type": "integer"},
                    "group_id": {"type": "integer"},
                    "is_manager": {"type": "boolean"},
                },
                "required": ["action", "user_id", "group_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_groups",
            "description": "List GLPI groups.",
            "parameters": {
                "type": "object",
                "properties": {
                    "search": {"type": "string"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_profiles",
            "description": "List GLPI permission profiles and their assigned user counts.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_user_tickets",
            "description": "Get tickets associated with a user (as requester, assigned, observer, or all).",
            "parameters": {
                "type": "object",
                "properties": {
                    "user_id": {"type": "integer"},
                    "username": {"type": "string"},
                    "role": {"type": "string", "enum": ["all", "requester", "assigned", "observer"]},
                    "status": {"type": "integer"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
]

HANDLERS = {
    "search_users": search_users,
    "get_user": get_user,
    "update_user": update_user,
    "manage_user_group": manage_user_group,
    "list_groups": list_groups,
    "list_profiles": list_profiles,
    "get_user_tickets": get_user_tickets,
}

WRITE_TOOLS = {"update_user", "manage_user_group"}
