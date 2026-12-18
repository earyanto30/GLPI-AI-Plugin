from typing import Any

from app import db

ALLOWED_ITEMTYPES = {
    "Ticket": "glpi_tickets",
    "Computer": "glpi_computers",
    "Monitor": "glpi_monitors",
    "NetworkEquipment": "glpi_networkequipments",
    "Printer": "glpi_printers",
    "Software": "glpi_softwares",
    "Peripheral": "glpi_peripherals",
    "SoftwareLicense": "glpi_softwarelicenses",
    "Rack": "glpi_racks",
    "PDU": "glpi_pdus",
    "Domain": "glpi_domains",
    "Certificate": "glpi_certificates",
    "Contract": "glpi_contracts",
    "Project": "glpi_projects",
    "ProjectTask": "glpi_projecttasks",
    "Phone": "glpi_phones",
    "CartridgeItem": "glpi_cartridgeitems",
    "ConsumableItem": "glpi_consumableitems",
    "Enclosure": "glpi_enclosures",
    "PassiveDCEquipment": "glpi_passivedcequipments",
    "Cable": "glpi_cables",
    "Unmanaged": "glpi_unmanageds",
    "Cluster": "glpi_clusters",
    "Appliance": "glpi_appliances",
    "Problem": "glpi_problems",
    "Change": "glpi_changes",
    "User": "glpi_users",
}


def list_documents(search: str | None = None, limit: int = 20, **_kwargs: Any) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    where = ["is_deleted = 0"]
    params: list[Any] = []
    if search:
        like = f"%{search}%"
        where.append("(name LIKE %s OR filename LIKE %s)")
        params.extend([like, like])

    sql = (
        "SELECT id, entities_id, name, filename, mime, filesize, users_id, tickets_id, date_creation "
        f"FROM glpi_documents WHERE {' AND '.join(where)} ORDER BY id DESC LIMIT %s"
    )
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"count": len(rows), "documents": rows}


def attach_document(
    document_id: int,
    itemtype: str,
    items_id: int,
    is_private: bool = False,
    context: dict[str, Any] | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    doc_id = int(document_id)
    target_id = int(items_id)
    clean_type = itemtype.strip()

    if clean_type not in ALLOWED_ITEMTYPES:
        return {
            "error": f"Unsupported itemtype '{clean_type}'. Allowed: {', '.join(sorted(ALLOWED_ITEMTYPES.keys()))}."
        }

    doc = db.query_one(
        "SELECT id, name, filename, entities_id, tickets_id FROM glpi_documents WHERE id = %s AND is_deleted = 0",
        (doc_id,),
    )
    if not doc:
        return {"error": f"Document #{doc_id} not found."}

    target_table = ALLOWED_ITEMTYPES[clean_type]
    target = db.query_one(
        f"SELECT id, entities_id FROM {target_table} WHERE id = %s AND is_deleted = 0",
        (target_id,),
    )
    if not target:
        return {"error": f"{clean_type} #{target_id} not found."}

    existing = db.query_one(
        "SELECT id FROM glpi_documents_items WHERE documents_id = %s AND itemtype = %s AND items_id = %s",
        (doc_id, clean_type, target_id),
    )
    if existing:
        return {
            "attached": True,
            "already_linked": True,
            "document_id": doc_id,
            "itemtype": clean_type,
            "items_id": target_id,
            "link_id": existing["id"],
        }

    uid = int((context or {}).get("user_id") or 0)
    entities_id = int(target.get("entities_id") or doc.get("entities_id") or 0)

    _, link_id = db.execute(
        "INSERT INTO glpi_documents_items "
        "(documents_id, items_id, itemtype, entities_id, is_recursive, users_id, is_private, date, date_creation, date_mod) "
        "VALUES (%s, %s, %s, %s, 0, %s, %s, NOW(), NOW(), NOW())",
        (doc_id, target_id, clean_type, entities_id, uid, 1 if is_private else 0),
    )

    if clean_type == "Ticket" and int(doc.get("tickets_id") or 0) == 0:
        db.execute("UPDATE glpi_documents SET tickets_id = %s WHERE id = %s", (target_id, doc_id))

    return {
        "attached": True,
        "document_id": doc_id,
        "filename": doc.get("filename") or doc.get("name"),
        "itemtype": clean_type,
        "items_id": target_id,
        "link_id": link_id,
    }


def get_item_documents(itemtype: str, items_id: int, **_kwargs: Any) -> dict[str, Any]:
    clean_type = itemtype.strip()
    if clean_type not in ALLOWED_ITEMTYPES:
        return {"error": f"Unsupported itemtype '{clean_type}'."}
    rows = db.query_all(
        "SELECT d.id AS document_id, d.name, d.filename, d.mime, d.filesize, di.is_private, di.date_creation "
        "FROM glpi_documents_items di "
        "INNER JOIN glpi_documents d ON d.id = di.documents_id "
        "WHERE di.itemtype = %s AND di.items_id = %s AND d.is_deleted = 0 "
        "ORDER BY d.id DESC",
        (clean_type, int(items_id)),
    )
    return {"itemtype": clean_type, "items_id": int(items_id), "count": len(rows), "documents": rows}


def detach_document(document_id: int, itemtype: str, items_id: int, **_kwargs: Any) -> dict[str, Any]:
    clean_type = itemtype.strip()
    if clean_type not in ALLOWED_ITEMTYPES:
        return {"error": f"Unsupported itemtype '{clean_type}'."}
    rowcount, _ = db.execute(
        "DELETE FROM glpi_documents_items WHERE documents_id = %s AND itemtype = %s AND items_id = %s",
        (int(document_id), clean_type, int(items_id)),
    )
    return {"detached": rowcount > 0, "deleted_rows": rowcount, "document_id": int(document_id), "itemtype": clean_type, "items_id": int(items_id)}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "list_documents",
            "description": "List uploaded GLPI documents/images.",
            "parameters": {
                "type": "object",
                "properties": {
                    "search": {"type": "string", "description": "Filter by document name or filename."},
                    "limit": {"type": "integer", "description": "Max rows (default 20, max 100)."},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "attach_document",
            "description": "Attach an uploaded GLPI Document (by document_id) to a Ticket or another GLPI item (Computer, Monitor, NetworkEquipment, Printer, Software, Problem, Change, User).",
            "parameters": {
                "type": "object",
                "properties": {
                    "document_id": {"type": "integer", "description": "The GLPI Document ID."},
                    "itemtype": {
                        "type": "string",
                        "enum": sorted(ALLOWED_ITEMTYPES.keys()),
                        "description": "Target GLPI item type.",
                    },
                    "items_id": {"type": "integer", "description": "Target item ID (e.g., ticket ID)."},
                    "is_private": {"type": "boolean", "description": "Whether the attachment is private (default false)."},
                },
                "required": ["document_id", "itemtype", "items_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_item_documents",
            "description": "List all GLPI documents attached to a specific item.",
            "parameters": {
                "type": "object",
                "properties": {
                    "itemtype": {"type": "string", "enum": sorted(ALLOWED_ITEMTYPES.keys())},
                    "items_id": {"type": "integer"},
                },
                "required": ["itemtype", "items_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "detach_document",
            "description": "Detach a GLPI document from an item.",
            "parameters": {
                "type": "object",
                "properties": {
                    "document_id": {"type": "integer"},
                    "itemtype": {"type": "string", "enum": sorted(ALLOWED_ITEMTYPES.keys())},
                    "items_id": {"type": "integer"},
                },
                "required": ["document_id", "itemtype", "items_id"],
            },
        },
    },
]

HANDLERS = {
    "list_documents": list_documents,
    "attach_document": attach_document,
    "get_item_documents": get_item_documents,
    "detach_document": detach_document,
}

WRITE_TOOLS = {"attach_document", "detach_document"}
