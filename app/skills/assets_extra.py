from typing import Any

from app import db


def manage_asset_connection(
    action: str,
    asset_itemtype: str,
    asset_id: int,
    peripheral_itemtype: str,
    peripheral_id: int,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    aid = int(asset_id)
    pid = int(peripheral_id)
    if act == "connect":
        existing = db.query_one(
            "SELECT id FROM glpi_assets_assets_peripheralassets "
            "WHERE itemtype_asset = %s AND items_id_asset = %s "
            "AND itemtype_peripheral = %s AND items_id_peripheral = %s AND is_deleted = 0",
            (asset_itemtype, aid, peripheral_itemtype, pid),
        )
        if existing:
            return {"connected": True, "already_exists": True, "id": existing["id"]}
        _, row_id = db.execute(
            "INSERT INTO glpi_assets_assets_peripheralassets "
            "(itemtype_asset, items_id_asset, itemtype_peripheral, items_id_peripheral, is_deleted, is_dynamic) "
            "VALUES (%s, %s, %s, %s, 0, 0)",
            (asset_itemtype, aid, peripheral_itemtype, pid),
        )
        return {"connected": True, "id": row_id}
    if act == "disconnect":
        rowcount, _ = db.execute(
            "UPDATE glpi_assets_assets_peripheralassets SET is_deleted = 1 "
            "WHERE itemtype_asset = %s AND items_id_asset = %s "
            "AND itemtype_peripheral = %s AND items_id_peripheral = %s AND is_deleted = 0",
            (asset_itemtype, aid, peripheral_itemtype, pid),
        )
        return {"disconnected": rowcount > 0}
    return {"error": f"Unsupported action '{action}'. Choose 'connect' or 'disconnect'."}


def manage_rack_item(
    action: str,
    rack_id: int,
    itemtype: str,
    items_id: int,
    position: int = 1,
    orientation: int = 0,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    rid, iid = int(rack_id), int(items_id)
    if act == "mount":
        existing = db.query_one(
            "SELECT id FROM glpi_items_racks WHERE racks_id = %s AND itemtype = %s AND items_id = %s",
            (rid, itemtype, iid),
        )
        if existing:
            db.execute(
                "UPDATE glpi_items_racks SET position = %s, orientation = %s WHERE id = %s",
                (int(position), int(orientation), existing["id"]),
            )
            return {"mounted": True, "updated": True, "id": existing["id"]}
        _, row_id = db.execute(
            "INSERT INTO glpi_items_racks (racks_id, itemtype, items_id, position, orientation, hpos, is_reserved) "
            "VALUES (%s, %s, %s, %s, %s, 0, 0)",
            (rid, itemtype, iid, int(position), int(orientation)),
        )
        return {"mounted": True, "id": row_id}
    if act == "unmount":
        rowcount, _ = db.execute(
            "DELETE FROM glpi_items_racks WHERE racks_id = %s AND itemtype = %s AND items_id = %s",
            (rid, itemtype, iid),
        )
        return {"unmounted": rowcount > 0}
    return {"error": f"Unsupported action '{action}'. Choose 'mount' or 'unmount'."}


def manage_asset_contract(
    action: str,
    contract_id: int,
    itemtype: str,
    items_id: int,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    cid, iid = int(contract_id), int(items_id)
    if act == "link":
        existing = db.query_one(
            "SELECT id FROM glpi_contracts_items WHERE contracts_id = %s AND itemtype = %s AND items_id = %s",
            (cid, itemtype, iid),
        )
        if existing:
            return {"linked": True, "already_exists": True, "id": existing["id"]}
        _, row_id = db.execute(
            "INSERT INTO glpi_contracts_items (contracts_id, itemtype, items_id) VALUES (%s, %s, %s)",
            (cid, itemtype, iid),
        )
        return {"linked": True, "id": row_id}
    if act == "unlink":
        rowcount, _ = db.execute(
            "DELETE FROM glpi_contracts_items WHERE contracts_id = %s AND itemtype = %s AND items_id = %s",
            (cid, itemtype, iid),
        )
        return {"unlinked": rowcount > 0}
    return {"error": f"Unsupported action '{action}'. Choose 'link' or 'unlink'."}


def manage_software_installation(
    action: str,
    software_id: int | None = None,
    version_name: str | None = None,
    softwareversions_id: int | None = None,
    itemtype: str = "Computer",
    items_id: int | None = None,
    entities_id: int = 0,
    date_install: str | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    if act == "create_version":
        if software_id is None or not version_name:
            return {"error": "software_id and version_name are required for action='create_version'."}
        _, ver_id = db.execute(
            "INSERT INTO glpi_softwareversions (entities_id, softwares_id, name, date_creation, date_mod) "
            "VALUES (%s, %s, %s, NOW(), NOW())",
            (int(entities_id), int(software_id), version_name.strip()),
        )
        return {"created": True, "softwareversions_id": ver_id, "name": version_name.strip()}

    if act == "install":
        if softwareversions_id is None or items_id is None:
            return {"error": "softwareversions_id and items_id are required for action='install'."}
        svid, iid = int(softwareversions_id), int(items_id)
        existing = db.query_one(
            "SELECT id FROM glpi_items_softwareversions "
            "WHERE softwareversions_id = %s AND itemtype = %s AND items_id = %s AND is_deleted = 0",
            (svid, itemtype, iid),
        )
        if existing:
            return {"installed": True, "already_exists": True, "id": existing["id"]}
        _, row_id = db.execute(
            "INSERT INTO glpi_items_softwareversions "
            "(items_id, itemtype, softwareversions_id, entities_id, is_deleted, is_dynamic, date_install) "
            "VALUES (%s, %s, %s, %s, 0, 0, COALESCE(%s, CURDATE()))",
            (iid, itemtype, svid, int(entities_id), date_install),
        )
        return {"installed": True, "id": row_id}

    if act == "uninstall":
        if softwareversions_id is None or items_id is None:
            return {"error": "softwareversions_id and items_id are required for action='uninstall'."}
        rowcount, _ = db.execute(
            "UPDATE glpi_items_softwareversions SET is_deleted = 1 "
            "WHERE softwareversions_id = %s AND itemtype = %s AND items_id = %s AND is_deleted = 0",
            (int(softwareversions_id), itemtype, int(items_id)),
        )
        return {"uninstalled": rowcount > 0}

    return {"error": f"Unsupported action '{action}'. Choose 'create_version', 'install', or 'uninstall'."}


def manage_stock_unit(
    kind: str,
    action: str,
    item_id: int,
    unit_id: int | None = None,
    count: int = 1,
    printers_id: int | None = None,
    itemtype: str | None = None,
    items_id: int | None = None,
    pages: int | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    k = kind.lower().strip()
    act = action.lower().strip()
    iid = int(item_id)

    if k == "cartridge":
        parent = db.query_one("SELECT id, entities_id FROM glpi_cartridgeitems WHERE id = %s AND is_deleted = 0", (iid,))
        if not parent:
            return {"error": f"CartridgeItem #{iid} not found."}
        if act == "add":
            n = max(1, min(int(count), 100))
            for _ in range(n):
                db.execute(
                    "INSERT INTO glpi_cartridges (entities_id, cartridgeitems_id, printers_id, date_in, date_creation, date_mod) "
                    "VALUES (%s, %s, 0, CURDATE(), NOW(), NOW())",
                    (int(parent["entities_id"]), iid),
                )
            return {"added": n, "kind": k, "cartridgeitems_id": iid}
        if act == "install":
            if printers_id is None:
                return {"error": "printers_id is required when installing a cartridge."}
            unit = db.query_one(
                "SELECT id FROM glpi_cartridges WHERE cartridgeitems_id = %s AND printers_id = 0 AND date_out IS NULL ORDER BY id ASC LIMIT 1",
                (iid,),
            )
            if not unit:
                return {"error": f"No unused cartridges in stock for CartridgeItem #{iid}."}
            db.execute(
                "UPDATE glpi_cartridges SET printers_id = %s, date_use = CURDATE(), date_mod = NOW() WHERE id = %s",
                (int(printers_id), unit["id"]),
            )
            return {"installed": True, "cartridge_id": unit["id"], "printers_id": int(printers_id)}
        if act == "retire":
            if unit_id is None:
                return {"error": "unit_id (cartridge id) is required when retiring a cartridge."}
            sets = ["date_out = CURDATE()", "date_mod = NOW()"]
            params: list[Any] = []
            if pages is not None:
                sets.append("pages = %s")
                params.append(int(pages))
            params.append(int(unit_id))
            rowcount, _ = db.execute(f"UPDATE glpi_cartridges SET {', '.join(sets)} WHERE id = %s", params)
            return {"retired": rowcount > 0, "cartridge_id": int(unit_id)}
        return {"error": f"Unsupported cartridge action '{action}'. Choose 'add', 'install', or 'retire'."}

    if k == "consumable":
        parent = db.query_one("SELECT id, entities_id FROM glpi_consumableitems WHERE id = %s AND is_deleted = 0", (iid,))
        if not parent:
            return {"error": f"ConsumableItem #{iid} not found."}
        if act == "add":
            n = max(1, min(int(count), 100))
            for _ in range(n):
                db.execute(
                    "INSERT INTO glpi_consumables (entities_id, consumableitems_id, date_in, date_creation, date_mod) "
                    "VALUES (%s, %s, CURDATE(), NOW(), NOW())",
                    (int(parent["entities_id"]), iid),
                )
            return {"added": n, "kind": k, "consumableitems_id": iid}
        if act == "give":
            if not itemtype or items_id is None:
                return {"error": "itemtype and items_id are required when giving a consumable."}
            unit = db.query_one(
                "SELECT id FROM glpi_consumables WHERE consumableitems_id = %s AND date_out IS NULL ORDER BY id ASC LIMIT 1",
                (iid,),
            )
            if not unit:
                return {"error": f"No unused consumables in stock for ConsumableItem #{iid}."}
            db.execute(
                "UPDATE glpi_consumables SET date_out = CURDATE(), itemtype = %s, items_id = %s, date_mod = NOW() WHERE id = %s",
                (itemtype, int(items_id), unit["id"]),
            )
            return {"given": True, "consumable_id": unit["id"], "itemtype": itemtype, "items_id": int(items_id)}
        return {"error": f"Unsupported consumable action '{action}'. Choose 'add' or 'give'."}

    return {"error": f"Unsupported kind '{kind}'. Choose 'cartridge' or 'consumable'."}


def list_custom_assets(
    definition_id: int | None = None,
    system_name: str | None = None,
    search: str | None = None,
    limit: int = 30,
    **_kwargs: Any,
) -> dict[str, Any]:
    cap = max(1, min(int(limit), 100))
    definitions = db.query_all(
        "SELECT id, system_name, label, is_active FROM glpi_assets_assetdefinitions ORDER BY id ASC"
    )
    where = ["a.is_deleted = 0", "a.is_template = 0"]
    params: list[Any] = []
    if definition_id is not None:
        where.append("a.assets_assetdefinitions_id = %s")
        params.append(int(definition_id))
    if system_name:
        where.append("d.system_name = %s")
        params.append(system_name.strip())
    if search:
        like = f"%{search}%"
        where.append("(a.name LIKE %s OR a.serial LIKE %s OR a.otherserial LIKE %s)")
        params.extend([like, like, like])

    assets = db.query_all(
        "SELECT a.id, a.assets_assetdefinitions_id, d.system_name, d.label AS definition_label, "
        "a.name, a.serial, a.otherserial, a.states_id, a.locations_id, a.users_id, a.date_mod "
        "FROM glpi_assets_assets a "
        "INNER JOIN glpi_assets_assetdefinitions d ON d.id = a.assets_assetdefinitions_id "
        f"WHERE {' AND '.join(where)} ORDER BY a.id DESC LIMIT %s",
        [*params, cap],
    )
    return {"definitions": definitions, "count": len(assets), "assets": assets}


def manage_custom_asset(
    action: str,
    definition_id: int | None = None,
    asset_id: int | None = None,
    name: str | None = None,
    serial: str | None = None,
    otherserial: str | None = None,
    assets_assetmodels_id: int | None = None,
    assets_assettypes_id: int | None = None,
    states_id: int | None = None,
    locations_id: int | None = None,
    manufacturers_id: int | None = None,
    users_id: int | None = None,
    users_id_tech: int | None = None,
    entities_id: int = 0,
    comment: str | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    if act == "create":
        if definition_id is None or not name:
            return {"error": "definition_id and name are required for action='create'."}
        _, new_id = db.execute(
            "INSERT INTO glpi_assets_assets "
            "(assets_assetdefinitions_id, assets_assetmodels_id, assets_assettypes_id, name, serial, otherserial, states_id, locations_id, "
            "manufacturers_id, users_id, users_id_tech, entities_id, comment, is_deleted, is_template, date_creation, date_mod) "
            "VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 0, 0, NOW(), NOW())",
            (
                int(definition_id),
                int(assets_assetmodels_id or 0),
                int(assets_assettypes_id or 0),
                name.strip(),
                serial.strip() if serial is not None else None,
                otherserial.strip() if otherserial is not None else None,
                int(states_id or 0),
                int(locations_id or 0),
                int(manufacturers_id or 0),
                int(users_id or 0),
                int(users_id_tech or 0),
                int(entities_id),
                comment.strip() if comment is not None else None,
            ),
        )
        return {"created": True, "asset_id": new_id, "definition_id": int(definition_id), "name": name.strip()}

    if asset_id is None:
        return {"error": "asset_id is required."}
    aid = int(asset_id)

    if act == "update":
        updates: dict[str, Any] = {
            "name": name.strip() if name is not None else None,
            "serial": serial.strip() if serial is not None else None,
            "otherserial": otherserial.strip() if otherserial is not None else None,
            "assets_assetmodels_id": int(assets_assetmodels_id) if assets_assetmodels_id is not None else None,
            "assets_assettypes_id": int(assets_assettypes_id) if assets_assettypes_id is not None else None,
            "states_id": int(states_id) if states_id is not None else None,
            "locations_id": int(locations_id) if locations_id is not None else None,
            "manufacturers_id": int(manufacturers_id) if manufacturers_id is not None else None,
            "users_id": int(users_id) if users_id is not None else None,
            "users_id_tech": int(users_id_tech) if users_id_tech is not None else None,
            "comment": comment.strip() if comment is not None else None,
        }
        sets = [f"{col} = %s" for col, val in updates.items() if val is not None]
        params = [val for val in updates.values() if val is not None]
        if not sets:
            return {"error": "No fields provided to update."}
        sets.append("date_mod = NOW()")
        params.append(aid)
        rowcount, _ = db.execute(f"UPDATE glpi_assets_assets SET {', '.join(sets)} WHERE id = %s AND is_deleted = 0", params)
        if rowcount == 0:
            return {"error": f"Custom asset #{aid} not found."}
        return {"updated": True, "asset_id": aid}

    if act in ("delete", "restore"):
        flag = 1 if act == "delete" else 0
        rowcount, _ = db.execute(
            "UPDATE glpi_assets_assets SET is_deleted = %s, date_mod = NOW() WHERE id = %s",
            (flag, aid),
        )
        return {"ok": rowcount > 0, "action": act, "asset_id": aid}

    return {"error": f"Unsupported action '{action}'. Choose 'create', 'update', 'delete', or 'restore'."}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "manage_asset_connection",
            "description": "Connect or disconnect a peripheral (Monitor, Printer, Peripheral, Phone) to/from an asset (e.g. Computer).",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["connect", "disconnect"]},
                    "asset_itemtype": {"type": "string"},
                    "asset_id": {"type": "integer"},
                    "peripheral_itemtype": {"type": "string"},
                    "peripheral_id": {"type": "integer"},
                },
                "required": ["action", "asset_itemtype", "asset_id", "peripheral_itemtype", "peripheral_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_rack_item",
            "description": "Mount or unmount an asset in a GLPI Rack.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["mount", "unmount"]},
                    "rack_id": {"type": "integer"},
                    "itemtype": {"type": "string"},
                    "items_id": {"type": "integer"},
                    "position": {"type": "integer"},
                    "orientation": {"type": "integer"},
                },
                "required": ["action", "rack_id", "itemtype", "items_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_asset_contract",
            "description": "Link or unlink a GLPI Contract to/from an asset.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["link", "unlink"]},
                    "contract_id": {"type": "integer"},
                    "itemtype": {"type": "string"},
                    "items_id": {"type": "integer"},
                },
                "required": ["action", "contract_id", "itemtype", "items_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_software_installation",
            "description": "Create a SoftwareVersion, or install/uninstall a SoftwareVersion on an asset.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["create_version", "install", "uninstall"]},
                    "software_id": {"type": "integer"},
                    "version_name": {"type": "string"},
                    "softwareversions_id": {"type": "integer"},
                    "itemtype": {"type": "string"},
                    "items_id": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "date_install": {"type": "string"},
                },
                "required": ["action"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_stock_unit",
            "description": "Manage Cartridge or Consumable stock units (add stock, install cartridge on printer, retire cartridge, or give consumable).",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": ["cartridge", "consumable"]},
                    "action": {"type": "string", "enum": ["add", "install", "retire", "give"]},
                    "item_id": {"type": "integer"},
                    "unit_id": {"type": "integer"},
                    "count": {"type": "integer"},
                    "printers_id": {"type": "integer"},
                    "itemtype": {"type": "string"},
                    "items_id": {"type": "integer"},
                    "pages": {"type": "integer"},
                },
                "required": ["kind", "action", "item_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_custom_assets",
            "description": "List GLPI 11 Custom Asset definitions and their asset instances.",
            "parameters": {
                "type": "object",
                "properties": {
                    "definition_id": {"type": "integer"},
                    "system_name": {"type": "string"},
                    "search": {"type": "string"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_custom_asset",
            "description": "Create, update, soft-delete, or restore a GLPI 11 Custom Asset.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["create", "update", "delete", "restore"]},
                    "definition_id": {"type": "integer"},
                    "asset_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "serial": {"type": "string"},
                    "otherserial": {"type": "string"},
                    "assets_assetmodels_id": {"type": "integer"},
                    "assets_assettypes_id": {"type": "integer"},
                    "states_id": {"type": "integer"},
                    "locations_id": {"type": "integer"},
                    "manufacturers_id": {"type": "integer"},
                    "users_id": {"type": "integer"},
                    "users_id_tech": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "comment": {"type": "string"},
                },
                "required": ["action"],
            },
        },
    },
]

HANDLERS = {
    "manage_asset_connection": manage_asset_connection,
    "manage_rack_item": manage_rack_item,
    "manage_asset_contract": manage_asset_contract,
    "manage_software_installation": manage_software_installation,
    "manage_stock_unit": manage_stock_unit,
    "list_custom_assets": list_custom_assets,
    "manage_custom_asset": manage_custom_asset,
}

WRITE_TOOLS = {
    "manage_asset_connection",
    "manage_rack_item",
    "manage_asset_contract",
    "manage_software_installation",
    "manage_stock_unit",
    "manage_custom_asset",
}
