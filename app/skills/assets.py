from typing import Any

from app import db

ASSET_TABLES: dict[str, dict[str, Any]] = {
    "computer": {
        "table": "glpi_computers",
        "itemtype": "Computer",
        "cols": "id, entities_id, name, serial, otherserial, users_id, users_id_tech, states_id, locations_id, manufacturers_id, computermodels_id, computertypes_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": "computermodels_id",
        "model_table": "glpi_computermodels",
        "type_col": "computertypes_id",
        "type_table": "glpi_computertypes",
    },
    "monitor": {
        "table": "glpi_monitors",
        "itemtype": "Monitor",
        "cols": "id, entities_id, name, serial, otherserial, size, users_id, users_id_tech, states_id, locations_id, manufacturers_id, monitormodels_id, monitortypes_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": "monitormodels_id",
        "model_table": "glpi_monitormodels",
        "type_col": "monitortypes_id",
        "type_table": "glpi_monitortypes",
    },
    "network": {
        "table": "glpi_networkequipments",
        "itemtype": "NetworkEquipment",
        "cols": "id, entities_id, name, serial, otherserial, ram, users_id, users_id_tech, states_id, locations_id, manufacturers_id, networkequipmentmodels_id, networkequipmenttypes_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": "networkequipmentmodels_id",
        "model_table": "glpi_networkequipmentmodels",
        "type_col": "networkequipmenttypes_id",
        "type_table": "glpi_networkequipmenttypes",
    },
    "printer": {
        "table": "glpi_printers",
        "itemtype": "Printer",
        "cols": "id, entities_id, name, serial, otherserial, users_id, users_id_tech, states_id, locations_id, manufacturers_id, printermodels_id, printertypes_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": "printermodels_id",
        "model_table": "glpi_printermodels",
        "type_col": "printertypes_id",
        "type_table": "glpi_printertypes",
    },
    "software": {
        "table": "glpi_softwares",
        "itemtype": "Software",
        "cols": "id, entities_id, name, users_id, users_id_tech, locations_id, manufacturers_id, comment, date_mod",
        "has_serial": False,
        "has_state": False,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": None,
        "model_table": None,
        "type_col": None,
        "type_table": None,
    },
    "peripheral": {
        "table": "glpi_peripherals",
        "itemtype": "Peripheral",
        "cols": "id, entities_id, name, serial, otherserial, brand, users_id, users_id_tech, states_id, locations_id, manufacturers_id, peripheralmodels_id, peripheraltypes_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": "peripheralmodels_id",
        "model_table": "glpi_peripheralmodels",
        "type_col": "peripheraltypes_id",
        "type_table": "glpi_peripheraltypes",
    },
    "softwarelicense": {
        "table": "glpi_softwarelicenses",
        "itemtype": "SoftwareLicense",
        "cols": "id, entities_id, name, serial, otherserial, number, expire, is_valid, softwares_id, users_id, users_id_tech, states_id, locations_id, manufacturers_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": None,
        "model_table": None,
        "type_col": None,
        "type_table": None,
    },
    "rack": {
        "table": "glpi_racks",
        "itemtype": "Rack",
        "cols": "id, entities_id, name, serial, otherserial, number_units, position, users_id, users_id_tech, states_id, locations_id, manufacturers_id, rackmodels_id, racktypes_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": "rackmodels_id",
        "model_table": "glpi_rackmodels",
        "type_col": "racktypes_id",
        "type_table": "glpi_racktypes",
    },
    "pdu": {
        "table": "glpi_pdus",
        "itemtype": "PDU",
        "cols": "id, entities_id, name, serial, otherserial, users_id, users_id_tech, states_id, locations_id, manufacturers_id, pdumodels_id, pdutypes_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": "pdumodels_id",
        "model_table": "glpi_pdumodels",
        "type_col": "pdutypes_id",
        "type_table": "glpi_pdutypes",
    },
    "domain": {
        "table": "glpi_domains",
        "itemtype": "Domain",
        "cols": "id, entities_id, name, date_expiration, date_domaincreation, is_active, users_id, users_id_tech, comment, date_mod",
        "has_serial": False,
        "has_state": False,
        "has_location": False,
        "has_mfg": False,
        "has_tech": True,
        "model_col": None,
        "model_table": None,
        "type_col": None,
        "type_table": None,
    },
    "certificate": {
        "table": "glpi_certificates",
        "itemtype": "Certificate",
        "cols": "id, entities_id, name, serial, otherserial, dns_name, date_expiration, users_id, users_id_tech, states_id, locations_id, manufacturers_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": None,
        "model_table": None,
        "type_col": None,
        "type_table": None,
    },
    "phone": {
        "table": "glpi_phones",
        "itemtype": "Phone",
        "cols": "id, entities_id, name, serial, otherserial, number_line, brand, contact, contact_num, users_id, users_id_tech, states_id, locations_id, manufacturers_id, phonemodels_id, phonetypes_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "has_contact": True,
        "model_col": "phonemodels_id",
        "model_table": "glpi_phonemodels",
        "type_col": "phonetypes_id",
        "type_table": "glpi_phonetypes",
    },
    "cartridgeitem": {
        "table": "glpi_cartridgeitems",
        "itemtype": "CartridgeItem",
        "cols": "id, entities_id, name, ref, alarm_threshold, stock_target, users_id, users_id_tech, locations_id, manufacturers_id, cartridgeitemtypes_id, comment, date_mod",
        "has_serial": False,
        "has_state": False,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": None,
        "model_table": None,
        "type_col": "cartridgeitemtypes_id",
        "type_table": "glpi_cartridgeitemtypes",
    },
    "consumableitem": {
        "table": "glpi_consumableitems",
        "itemtype": "ConsumableItem",
        "cols": "id, entities_id, name, ref, otherserial, alarm_threshold, stock_target, users_id, users_id_tech, locations_id, manufacturers_id, consumableitemtypes_id, comment, date_mod",
        "has_serial": False,
        "has_state": False,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": None,
        "model_table": None,
        "type_col": "consumableitemtypes_id",
        "type_table": "glpi_consumableitemtypes",
    },
    "enclosure": {
        "table": "glpi_enclosures",
        "itemtype": "Enclosure",
        "cols": "id, entities_id, name, serial, otherserial, orientation, power_supplies, users_id, users_id_tech, states_id, locations_id, manufacturers_id, enclosuremodels_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": "enclosuremodels_id",
        "model_table": "glpi_enclosuremodels",
        "type_col": None,
        "type_table": None,
    },
    "passivedcequipment": {
        "table": "glpi_passivedcequipments",
        "itemtype": "PassiveDCEquipment",
        "cols": "id, entities_id, name, serial, otherserial, users_id, users_id_tech, states_id, locations_id, manufacturers_id, passivedcequipmentmodels_id, passivedcequipmenttypes_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "model_col": "passivedcequipmentmodels_id",
        "model_table": "glpi_passivedcequipmentmodels",
        "type_col": "passivedcequipmenttypes_id",
        "type_table": "glpi_passivedcequipmenttypes",
    },
    "cable": {
        "table": "glpi_cables",
        "itemtype": "Cable",
        "cols": "id, entities_id, name, otherserial, color, itemtype_endpoint_a, items_id_endpoint_a, itemtype_endpoint_b, items_id_endpoint_b, users_id, users_id_tech, states_id, cabletypes_id, comment, date_mod",
        "has_serial": False,
        "has_state": True,
        "has_location": False,
        "has_mfg": False,
        "has_tech": True,
        "model_col": None,
        "model_table": None,
        "type_col": "cabletypes_id",
        "type_table": "glpi_cabletypes",
    },
    "unmanaged": {
        "table": "glpi_unmanageds",
        "itemtype": "Unmanaged",
        "cols": "id, entities_id, name, serial, otherserial, ip, contact, contact_num, users_id, users_id_tech, states_id, locations_id, manufacturers_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "has_contact": True,
        "model_col": None,
        "model_table": None,
        "type_col": None,
        "type_table": None,
    },
    "cluster": {
        "table": "glpi_clusters",
        "itemtype": "Cluster",
        "cols": "id, entities_id, name, uuid, version, users_id, users_id_tech, states_id, clustertypes_id, comment, date_mod",
        "has_serial": False,
        "has_state": True,
        "has_location": False,
        "has_mfg": False,
        "has_tech": True,
        "model_col": None,
        "model_table": None,
        "type_col": "clustertypes_id",
        "type_table": "glpi_clustertypes",
    },
    "appliance": {
        "table": "glpi_appliances",
        "itemtype": "Appliance",
        "cols": "id, entities_id, name, serial, otherserial, contact, contact_num, users_id, users_id_tech, states_id, locations_id, manufacturers_id, appliancetypes_id, applianceenvironments_id, comment, date_mod",
        "has_serial": True,
        "has_state": True,
        "has_location": True,
        "has_mfg": True,
        "has_tech": True,
        "has_contact": True,
        "model_col": None,
        "model_table": None,
        "type_col": "appliancetypes_id",
        "type_table": "glpi_appliancetypes",
    },
}

METADATA_TABLES = {
    "states": ("glpi_states", "id, name, completename"),
    "manufacturers": ("glpi_manufacturers", "id, name"),
    "locations": ("glpi_locations", "id, name, completename, building, room"),
    "operatingsystems": ("glpi_operatingsystems", "id, name"),
    "computermodels": ("glpi_computermodels", "id, name, product_number"),
    "computertypes": ("glpi_computertypes", "id, name"),
    "monitormodels": ("glpi_monitormodels", "id, name, product_number"),
    "networkequipmentmodels": ("glpi_networkequipmentmodels", "id, name, product_number"),
    "networkequipmenttypes": ("glpi_networkequipmenttypes", "id, name"),
    "printermodels": ("glpi_printermodels", "id, name, product_number"),
    "printertypes": ("glpi_printertypes", "id, name"),
    "peripheraltypes": ("glpi_peripheraltypes", "id, name"),
    "phonemodels": ("glpi_phonemodels", "id, name, product_number"),
    "phonetypes": ("glpi_phonetypes", "id, name"),
    "cartridgeitemtypes": ("glpi_cartridgeitemtypes", "id, name"),
    "consumableitemtypes": ("glpi_consumableitemtypes", "id, name"),
    "enclosuremodels": ("glpi_enclosuremodels", "id, name, product_number"),
    "passivedcequipmentmodels": ("glpi_passivedcequipmentmodels", "id, name, product_number"),
    "passivedcequipmenttypes": ("glpi_passivedcequipmenttypes", "id, name"),
    "cabletypes": ("glpi_cabletypes", "id, name"),
    "clustertypes": ("glpi_clustertypes", "id, name"),
    "appliancetypes": ("glpi_appliancetypes", "id, name"),
    "applianceenvironments": ("glpi_applianceenvironments", "id, name"),
    "peripheralmodels": ("glpi_peripheralmodels", "id, name, product_number"),
    "rackmodels": ("glpi_rackmodels", "id, name, product_number"),
    "racktypes": ("glpi_racktypes", "id, name"),
    "pdumodels": ("glpi_pdumodels", "id, name, product_number"),
    "pdutypes": ("glpi_pdutypes", "id, name"),
    "monitortypes": ("glpi_monitortypes", "id, name"),
    "socketmodels": ("glpi_socketmodels", "id, name"),
    "certificatetypes": ("glpi_certificatetypes", "id, name"),
    "domaintypes": ("glpi_domaintypes", "id, name"),
    "softwarelicensetypes": ("glpi_softwarelicensetypes", "id, name"),
    "phonepowersupplies": ("glpi_phonepowersupplies", "id, name"),
    "assets_assetmodels": ("glpi_assets_assetmodels", "id, assets_assetdefinitions_id, name, product_number"),
    "assets_assettypes": ("glpi_assets_assettypes", "id, assets_assetdefinitions_id, name"),
}

_TABLE_COLUMNS_CACHE: dict[str, set[str]] = {}


def _get_table_columns(table: str) -> set[str]:
    if table not in _TABLE_COLUMNS_CACHE:
        rows = db.query_all(f"SHOW COLUMNS FROM {table}")
        _TABLE_COLUMNS_CACHE[table] = {str(r["Field"]) for r in rows}
    return _TABLE_COLUMNS_CACHE[table]


def _build_asset_select(meta: dict[str, Any]) -> tuple[list[str], list[str]]:
    select_parts = [f"a.{c.strip()}" for c in meta["cols"].split(",")]
    joins = ["LEFT JOIN glpi_users u ON u.id = a.users_id"]
    select_parts.append("u.name AS owner_username")

    if meta["has_state"]:
        joins.append("LEFT JOIN glpi_states st ON st.id = a.states_id")
        select_parts.append("st.name AS state_name")
    if meta["has_location"]:
        joins.append("LEFT JOIN glpi_locations loc ON loc.id = a.locations_id")
        select_parts.append("loc.completename AS location_name")
    if meta["has_mfg"]:
        joins.append("LEFT JOIN glpi_manufacturers mfg ON mfg.id = a.manufacturers_id")
        select_parts.append("mfg.name AS manufacturer_name")
    if meta.get("model_col") and meta.get("model_table"):
        joins.append(f"LEFT JOIN {meta['model_table']} mdl ON mdl.id = a.{meta['model_col']}")
        select_parts.append("mdl.name AS model_name")
    if meta.get("type_col") and meta.get("type_table"):
        joins.append(f"LEFT JOIN {meta['type_table']} typ ON typ.id = a.{meta['type_col']}")
        select_parts.append("typ.name AS type_name")
    return select_parts, joins


def search_assets(
    asset_type: str = "computer",
    search: str | None = None,
    states_id: int | None = None,
    locations_id: int | None = None,
    limit: int = 20,
    **_kwargs: Any,
) -> dict[str, Any]:
    key = asset_type.lower().strip()
    meta = ASSET_TABLES.get(key)
    if not meta:
        return {"error": f"Unsupported asset_type '{asset_type}'. Choose from: {', '.join(ASSET_TABLES)}."}

    table = meta["table"]
    limit = max(1, min(int(limit), 100))

    where = ["a.is_deleted = 0"]
    if key not in ("cartridgeitem", "consumableitem", "unmanaged", "cluster", "appliance"):
        where.append("a.is_template = 0")
    params: list[Any] = []

    if search:
        like = f"%{search}%"
        if meta["has_serial"]:
            where.append("(a.name LIKE %s OR a.serial LIKE %s OR a.otherserial LIKE %s)")
            params.extend([like, like, like])
        else:
            where.append("a.name LIKE %s")
            params.append(like)

    if states_id is not None and meta["has_state"]:
        where.append("a.states_id = %s")
        params.append(int(states_id))
    if locations_id is not None and meta["has_location"]:
        where.append("a.locations_id = %s")
        params.append(int(locations_id))

    select_parts, joins = _build_asset_select(meta)
    sql = (
        f"SELECT {', '.join(select_parts)} "
        f"FROM {table} a {' '.join(joins)} "
        f"WHERE {' AND '.join(where)} "
        "ORDER BY a.id DESC LIMIT %s"
    )
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"asset_type": key, "count": len(rows), "items": rows}


def get_asset(asset_type: str, asset_id: int, **_kwargs: Any) -> dict[str, Any]:
    key = asset_type.lower().strip()
    meta = ASSET_TABLES.get(key)
    if not meta:
        return {"error": f"Unsupported asset_type '{asset_type}'."}

    aid = int(asset_id)
    table = meta["table"]
    itemtype = meta["itemtype"]
    select_parts, joins = _build_asset_select(meta)

    row = db.query_one(
        f"SELECT {', '.join(select_parts)} FROM {table} a {' '.join(joins)} WHERE a.id = %s AND a.is_deleted = 0",
        (aid,),
    )
    if not row:
        return {"error": f"{itemtype} #{aid} not found."}

    documents = db.query_all(
        "SELECT d.id AS document_id, d.name, d.filename, d.mime "
        "FROM glpi_documents_items di "
        "INNER JOIN glpi_documents d ON d.id = di.documents_id "
        "WHERE di.itemtype = %s AND di.items_id = %s AND d.is_deleted = 0",
        (itemtype, aid),
    )
    tickets = db.query_all(
        "SELECT t.id, t.name, t.status, t.priority, t.date "
        "FROM glpi_items_tickets it "
        "INNER JOIN glpi_tickets t ON t.id = it.tickets_id "
        "WHERE it.itemtype = %s AND it.items_id = %s AND t.is_deleted = 0 "
        "ORDER BY t.id DESC LIMIT 20",
        (itemtype, aid),
    )
    infocom = db.query_one(
        "SELECT buy_date, use_date, warranty_duration, warranty_date, value, order_number, bill, suppliers_id "
        "FROM glpi_infocoms WHERE itemtype = %s AND items_id = %s",
        (itemtype, aid),
    )
    operating_systems = db.query_all(
        "SELECT ios.id, os.name AS os_name, osv.name AS os_version, ios.license_number, ios.install_date "
        "FROM glpi_items_operatingsystems ios "
        "LEFT JOIN glpi_operatingsystems os ON os.id = ios.operatingsystems_id "
        "LEFT JOIN glpi_operatingsystemversions osv ON osv.id = ios.operatingsystemversions_id "
        "WHERE ios.itemtype = %s AND ios.items_id = %s AND ios.is_deleted = 0",
        (itemtype, aid),
    )
    disks = db.query_all(
        "SELECT id, name, device, mountpoint, totalsize, freesize "
        "FROM glpi_items_disks WHERE itemtype = %s AND items_id = %s AND is_deleted = 0",
        (itemtype, aid),
    )
    hardware = {
        "processors": db.query_all(
            "SELECT ip.id, dp.designation, ip.frequency, ip.nbcores, ip.nbthreads "
            "FROM glpi_items_deviceprocessors ip "
            "LEFT JOIN glpi_deviceprocessors dp ON dp.id = ip.deviceprocessors_id "
            "WHERE ip.itemtype = %s AND ip.items_id = %s AND ip.is_deleted = 0",
            (itemtype, aid),
        ),
        "memories": db.query_all(
            "SELECT im.id, dm.designation, im.size "
            "FROM glpi_items_devicememories im "
            "LEFT JOIN glpi_devicememories dm ON dm.id = im.devicememories_id "
            "WHERE im.itemtype = %s AND im.items_id = %s AND im.is_deleted = 0",
            (itemtype, aid),
        ),
        "harddrives": db.query_all(
            "SELECT ih.id, dh.designation, ih.capacity, ih.serial "
            "FROM glpi_items_deviceharddrives ih "
            "LEFT JOIN glpi_deviceharddrives dh ON dh.id = ih.deviceharddrives_id "
            "WHERE ih.itemtype = %s AND ih.items_id = %s AND ih.is_deleted = 0",
            (itemtype, aid),
        ),
        "graphiccards": db.query_all(
            "SELECT ig.id, dg.designation, ig.memory "
            "FROM glpi_items_devicegraphiccards ig "
            "LEFT JOIN glpi_devicegraphiccards dg ON dg.id = ig.devicegraphiccards_id "
            "WHERE ig.itemtype = %s AND ig.items_id = %s AND ig.is_deleted = 0",
            (itemtype, aid),
        ),
    }
    network = {
        "ports": db.query_all(
            "SELECT id, name, mac, ifspeed FROM glpi_networkports "
            "WHERE itemtype = %s AND items_id = %s AND is_deleted = 0",
            (itemtype, aid),
        ),
        "ips": db.query_all(
            "SELECT id, name AS ip, version FROM glpi_ipaddresses "
            "WHERE mainitemtype = %s AND mainitems_id = %s AND is_deleted = 0",
            (itemtype, aid),
        ),
    }
    remote_managements = db.query_all(
        "SELECT id, remoteid, type FROM glpi_items_remotemanagements "
        "WHERE itemtype = %s AND items_id = %s AND is_deleted = 0",
        (itemtype, aid),
    )
    groups = db.query_all(
        "SELECT gi.id, gi.groups_id, g.name AS group_name, gi.type "
        "FROM glpi_groups_items gi LEFT JOIN glpi_groups g ON g.id = gi.groups_id "
        "WHERE gi.itemtype = %s AND gi.items_id = %s",
        (itemtype, aid),
    )
    contracts = db.query_all(
        "SELECT c.id AS contract_id, c.name, c.num, c.begin_date, c.duration "
        "FROM glpi_contracts_items ci INNER JOIN glpi_contracts c ON c.id = ci.contracts_id "
        "WHERE ci.itemtype = %s AND ci.items_id = %s AND c.is_deleted = 0",
        (itemtype, aid),
    )
    virtual_machines = db.query_all(
        "SELECT vm.id, vm.name, vm.vcpu, vm.ram, vms.name AS state, vmsys.name AS system_name "
        "FROM glpi_itemvirtualmachines vm "
        "LEFT JOIN glpi_virtualmachinestates vms ON vms.id = vm.virtualmachinestates_id "
        "LEFT JOIN glpi_virtualmachinesystems vmsys ON vmsys.id = vm.virtualmachinesystems_id "
        "WHERE vm.itemtype = %s AND vm.items_id = %s AND vm.is_deleted = 0",
        (itemtype, aid),
    )
    antiviruses = db.query_all(
        "SELECT av.id, av.name, m.name AS manufacturer, av.antivirus_version, av.signature_version, "
        "av.is_active, av.is_uptodate, av.date_expiration "
        "FROM glpi_itemantiviruses av LEFT JOIN glpi_manufacturers m ON m.id = av.manufacturers_id "
        "WHERE av.itemtype = %s AND av.items_id = %s AND av.is_deleted = 0",
        (itemtype, aid),
    )
    connections = db.query_all(
        "SELECT id, itemtype_asset, items_id_asset, itemtype_peripheral, items_id_peripheral "
        "FROM glpi_assets_assets_peripheralassets "
        "WHERE ((itemtype_asset = %s AND items_id_asset = %s) OR (itemtype_peripheral = %s AND items_id_peripheral = %s)) "
        "AND is_deleted = 0",
        (itemtype, aid, itemtype, aid),
    )

    extra: dict[str, Any] = {}
    if key == "rack":
        extra["rack_items"] = db.query_all(
            "SELECT id, itemtype, items_id, position, orientation FROM glpi_items_racks WHERE racks_id = %s ORDER BY position DESC",
            (aid,),
        )
    if key == "softwarelicense":
        extra["license_assignments"] = db.query_all(
            "SELECT id, itemtype, items_id FROM glpi_items_softwarelicenses WHERE softwarelicenses_id = %s AND is_deleted = 0",
            (aid,),
        )
    if key == "cartridgeitem":
        extra["stock_summary"] = db.query_one(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN printers_id = 0 AND date_out IS NULL THEN 1 ELSE 0 END) AS unused, "
            "SUM(CASE WHEN printers_id > 0 AND date_out IS NULL THEN 1 ELSE 0 END) AS worn, "
            "SUM(CASE WHEN date_out IS NOT NULL THEN 1 ELSE 0 END) AS used "
            "FROM glpi_cartridges WHERE cartridgeitems_id = %s",
            (aid,),
        )
    if key == "consumableitem":
        extra["stock_summary"] = db.query_one(
            "SELECT COUNT(*) AS total, "
            "SUM(CASE WHEN date_out IS NULL THEN 1 ELSE 0 END) AS unused, "
            "SUM(CASE WHEN date_out IS NOT NULL THEN 1 ELSE 0 END) AS used "
            "FROM glpi_consumables WHERE consumableitems_id = %s",
            (aid,),
        )
    if key == "enclosure":
        extra["enclosure_items"] = db.query_all(
            "SELECT id, itemtype, items_id, position FROM glpi_items_enclosures WHERE enclosures_id = %s ORDER BY position ASC",
            (aid,),
        )
    if key == "cluster":
        extra["cluster_items"] = db.query_all(
            "SELECT id, itemtype, items_id FROM glpi_items_clusters WHERE clusters_id = %s",
            (aid,),
        )
    if key == "appliance":
        extra["appliance_items"] = db.query_all(
            "SELECT id, itemtype, items_id FROM glpi_appliances_items WHERE appliances_id = %s",
            (aid,),
        )

    return {
        "asset_type": key,
        "itemtype": itemtype,
        "asset": row,
        "operating_systems": operating_systems,
        "disks": disks,
        "hardware": hardware,
        "network": network,
        "remote_managements": remote_managements,
        "groups": groups,
        "contracts": contracts,
        "virtual_machines": virtual_machines,
        "antiviruses": antiviruses,
        "connections": connections,
        "documents": documents,
        "linked_tickets": tickets,
        "infocom": infocom,
        **extra,
    }


def get_asset_summary(**_kwargs: Any) -> dict[str, Any]:
    counts: dict[str, int] = {}
    for key, meta in ASSET_TABLES.items():
        row = db.query_one(f"SELECT COUNT(*) AS cnt FROM {meta['table']} WHERE is_deleted = 0 AND is_template = 0")
        counts[key] = int(row["cnt"]) if row else 0

    ticket_row = db.query_one(
        "SELECT COUNT(*) AS total, SUM(CASE WHEN status IN (1,2,3,4) THEN 1 ELSE 0 END) AS open_count "
        "FROM glpi_tickets WHERE is_deleted = 0"
    )
    exp_lic = db.query_one(
        "SELECT COUNT(*) AS cnt FROM glpi_softwarelicenses "
        "WHERE is_deleted = 0 AND expire IS NOT NULL AND expire <= DATE_ADD(NOW(), INTERVAL 30 DAY)"
    )
    exp_cert = db.query_one(
        "SELECT COUNT(*) AS cnt FROM glpi_certificates "
        "WHERE is_deleted = 0 AND date_expiration IS NOT NULL AND date_expiration <= DATE_ADD(NOW(), INTERVAL 30 DAY)"
    )
    exp_dom = db.query_one(
        "SELECT COUNT(*) AS cnt FROM glpi_domains "
        "WHERE is_deleted = 0 AND date_expiration IS NOT NULL AND date_expiration <= DATE_ADD(NOW(), INTERVAL 30 DAY)"
    )
    return {
        "assets": counts,
        "expiring_within_30_days": {
            "softwarelicenses": int(exp_lic["cnt"]) if exp_lic else 0,
            "certificates": int(exp_cert["cnt"]) if exp_cert else 0,
            "domains": int(exp_dom["cnt"]) if exp_dom else 0,
        },
        "tickets": {
            "total": int(ticket_row["total"] or 0) if ticket_row else 0,
            "open": int(ticket_row["open_count"] or 0) if ticket_row else 0,
        },
    }


def list_asset_metadata(kind: str, search: str | None = None, limit: int = 50, **_kwargs: Any) -> dict[str, Any]:
    key = kind.lower().strip()
    if key not in METADATA_TABLES:
        return {"error": f"Unsupported metadata kind '{kind}'. Choose from: {', '.join(METADATA_TABLES)}."}
    table, cols = METADATA_TABLES[key]
    limit = max(1, min(int(limit), 100))
    where = "WHERE name LIKE %s" if search else ""
    params: list[Any] = [f"%{search}%", limit] if search else [limit]
    rows = db.query_all(f"SELECT {cols} FROM {table} {where} ORDER BY id ASC LIMIT %s", params)
    return {"kind": key, "count": len(rows), "items": rows}


def search_by_ip_or_mac(query: str, limit: int = 20, **_kwargs: Any) -> dict[str, Any]:
    q = query.strip()
    if not q:
        return {"error": "Query cannot be empty."}
    limit = max(1, min(int(limit), 100))
    like = f"%{q}%"

    ips = db.query_all(
        "SELECT mainitemtype AS itemtype, mainitems_id AS items_id, name AS ip, version "
        "FROM glpi_ipaddresses WHERE name LIKE %s AND is_deleted = 0 LIMIT %s",
        (like, limit),
    )
    macs = db.query_all(
        "SELECT itemtype, items_id, name AS port_name, mac "
        "FROM glpi_networkports WHERE mac LIKE %s AND is_deleted = 0 LIMIT %s",
        (like, limit),
    )
    return {"query": q, "ip_matches": ips, "mac_matches": macs}


def get_installed_software(
    itemtype: str = "Computer",
    items_id: int | None = None,
    software_name: str | None = None,
    limit: int = 30,
    **_kwargs: Any,
) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    if items_id is not None:
        rows = db.query_all(
            "SELECT s.id AS software_id, s.name AS software_name, sv.name AS version, isv.date_install "
            "FROM glpi_items_softwareversions isv "
            "INNER JOIN glpi_softwareversions sv ON sv.id = isv.softwareversions_id "
            "INNER JOIN glpi_softwares s ON s.id = sv.softwares_id "
            "WHERE isv.itemtype = %s AND isv.items_id = %s AND isv.is_deleted = 0 "
            "ORDER BY s.name ASC LIMIT %s",
            (itemtype.strip(), int(items_id), limit),
        )
        return {"itemtype": itemtype.strip(), "items_id": int(items_id), "count": len(rows), "software": rows}

    if software_name:
        like = f"%{software_name.strip()}%"
        rows = db.query_all(
            "SELECT isv.itemtype, isv.items_id, c.name AS computer_name, s.name AS software_name, sv.name AS version "
            "FROM glpi_items_softwareversions isv "
            "INNER JOIN glpi_softwareversions sv ON sv.id = isv.softwareversions_id "
            "INNER JOIN glpi_softwares s ON s.id = sv.softwares_id "
            "LEFT JOIN glpi_computers c ON isv.itemtype = 'Computer' AND c.id = isv.items_id "
            "WHERE s.name LIKE %s AND isv.is_deleted = 0 AND isv.is_deleted_item = 0 "
            "LIMIT %s",
            (like, limit),
        )
        return {"software_name": software_name.strip(), "count": len(rows), "installations": rows}

    return {"error": "Provide either items_id or software_name."}


def get_low_disk_assets(free_percent_threshold: float = 15.0, limit: int = 30, **_kwargs: Any) -> dict[str, Any]:
    thresh = max(0.1, min(float(free_percent_threshold), 99.0))
    limit = max(1, min(int(limit), 100))
    rows = db.query_all(
        "SELECT d.itemtype, d.items_id, c.name AS computer_name, d.name AS volume_name, d.mountpoint, "
        "d.totalsize, d.freesize, ROUND((d.freesize / d.totalsize) * 100, 2) AS free_percent "
        "FROM glpi_items_disks d "
        "LEFT JOIN glpi_computers c ON d.itemtype = 'Computer' AND c.id = d.items_id "
        "WHERE d.is_deleted = 0 AND d.totalsize > 0 AND (d.freesize / d.totalsize) * 100 <= %s "
        "ORDER BY free_percent ASC LIMIT %s",
        (thresh, limit),
    )
    return {"threshold_percent": thresh, "count": len(rows), "volumes": rows}


def list_databases(search: str | None = None, limit: int = 30, **_kwargs: Any) -> dict[str, Any]:
    limit = max(1, min(int(limit), 100))
    where = ["d.is_deleted = 0"]
    params: list[Any] = []
    if search:
        where.append("d.name LIKE %s")
        params.append(f"%{search.strip()}%")

    sql = (
        "SELECT d.id, d.name, d.size, d.is_onbackup, d.is_active, d.date_lastbackup, "
        "di.name AS instance_name, di.version, di.port, di.itemtype, di.items_id "
        "FROM glpi_databases d "
        "LEFT JOIN glpi_databaseinstances di ON di.id = d.databaseinstances_id "
        f"WHERE {' AND '.join(where)} ORDER BY d.id DESC LIMIT %s"
    )
    params.append(limit)
    rows = db.query_all(sql, params)
    return {"count": len(rows), "databases": rows}


def assign_software_license(
    action: str,
    softwarelicenses_id: int,
    itemtype: str = "Computer",
    items_id: int = 0,
    **_kwargs: Any,
) -> dict[str, Any]:
    act = action.lower().strip()
    lid = int(softwarelicenses_id)
    iid = int(items_id)
    itype = itemtype.strip()

    if act == "assign":
        existing = db.query_one(
            "SELECT id FROM glpi_items_softwarelicenses WHERE softwarelicenses_id = %s AND itemtype = %s AND items_id = %s AND is_deleted = 0",
            (lid, itype, iid),
        )
        if existing:
            return {"ok": True, "already_assigned": True, "softwarelicenses_id": lid, "itemtype": itype, "items_id": iid}
        db.execute(
            "INSERT INTO glpi_items_softwarelicenses (softwarelicenses_id, itemtype, items_id, is_deleted) VALUES (%s, %s, %s, 0)",
            (lid, itype, iid),
        )
        return {"ok": True, "action": "assigned", "softwarelicenses_id": lid, "itemtype": itype, "items_id": iid}
    if act == "unassign":
        rowcount, _ = db.execute(
            "UPDATE glpi_items_softwarelicenses SET is_deleted = 1 WHERE softwarelicenses_id = %s AND itemtype = %s AND items_id = %s AND is_deleted = 0",
            (lid, itype, iid),
        )
        return {"ok": True, "action": "unassigned", "updated_rows": rowcount, "softwarelicenses_id": lid}
    return {"error": "action must be 'assign' or 'unassign'."}


def _sync_asset_group(itemtype: str, items_id: int, groups_id: int | None, group_type: int) -> None:
    if groups_id is None:
        return
    gid = int(groups_id)
    db.execute(
        "DELETE FROM glpi_groups_items WHERE itemtype = %s AND items_id = %s AND type = %s",
        (itemtype, items_id, group_type),
    )
    if gid > 0:
        db.execute(
            "INSERT INTO glpi_groups_items (groups_id, itemtype, items_id, type) VALUES (%s, %s, %s, %s)",
            (gid, itemtype, items_id, group_type),
        )


def create_asset(
    asset_type: str,
    name: str,
    serial: str | None = None,
    otherserial: str | None = None,
    users_id: int = 0,
    users_id_tech: int = 0,
    groups_id: int | None = None,
    groups_id_tech: int | None = None,
    states_id: int = 0,
    locations_id: int = 0,
    manufacturers_id: int = 0,
    models_id: int | None = None,
    types_id: int | None = None,
    entities_id: int = 0,
    contact: str | None = None,
    contact_num: str | None = None,
    date_expiration: str | None = None,
    dns_name: str | None = None,
    expire: str | None = None,
    number: int | None = None,
    softwares_id: int | None = None,
    ref: str | None = None,
    alarm_threshold: int | None = None,
    stock_target: int | None = None,
    comment: str | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    key = asset_type.lower().strip()
    meta = ASSET_TABLES.get(key)
    if not meta:
        return {"error": f"Unsupported asset_type '{asset_type}'."}

    cols = ["entities_id", "name", "users_id", "is_deleted", "date_creation", "date_mod"]
    vals: list[Any] = [int(entities_id), name.strip(), int(users_id), 0]
    placeholders = ["%s", "%s", "%s", "%s", "NOW()", "NOW()"]

    if meta["has_tech"]:
        cols.append("users_id_tech")
        vals.append(int(users_id_tech))
        placeholders.append("%s")
    if meta["has_serial"]:
        if serial is not None:
            cols.append("serial")
            vals.append(serial.strip())
            placeholders.append("%s")
        if otherserial is not None:
            cols.append("otherserial")
            vals.append(otherserial.strip())
            placeholders.append("%s")
    if meta["has_state"]:
        cols.append("states_id")
        vals.append(int(states_id))
        placeholders.append("%s")
    if meta["has_location"]:
        cols.append("locations_id")
        vals.append(int(locations_id))
        placeholders.append("%s")
    if meta["has_mfg"]:
        cols.append("manufacturers_id")
        vals.append(int(manufacturers_id))
        placeholders.append("%s")
    if models_id is not None and meta.get("model_col"):
        cols.append(meta["model_col"])
        vals.append(int(models_id))
        placeholders.append("%s")
    if types_id is not None and meta.get("type_col"):
        cols.append(meta["type_col"])
        vals.append(int(types_id))
        placeholders.append("%s")
    if meta.get("has_contact") or key in ("computer", "monitor", "network", "printer", "peripheral"):
        if contact is not None:
            cols.append("contact")
            vals.append(contact.strip())
            placeholders.append("%s")
        if contact_num is not None:
            cols.append("contact_num")
            vals.append(contact_num.strip())
            placeholders.append("%s")
    if key in ("domain", "certificate") and date_expiration is not None:
        cols.append("date_expiration")
        vals.append(date_expiration)
        placeholders.append("%s")
    if key == "certificate" and dns_name is not None:
        cols.append("dns_name")
        vals.append(dns_name.strip())
        placeholders.append("%s")
    if key == "softwarelicense":
        if expire is not None:
            cols.append("expire")
            vals.append(expire)
            placeholders.append("%s")
        if number is not None:
            cols.append("number")
            vals.append(int(number))
            placeholders.append("%s")
        if softwares_id is not None:
            cols.append("softwares_id")
            vals.append(int(softwares_id))
            placeholders.append("%s")
    if key in ("cartridgeitem", "consumableitem"):
        if ref is not None:
            cols.append("ref")
            vals.append(ref.strip())
            placeholders.append("%s")
        if alarm_threshold is not None:
            cols.append("alarm_threshold")
            vals.append(int(alarm_threshold))
            placeholders.append("%s")
        if stock_target is not None:
            cols.append("stock_target")
            vals.append(int(stock_target))
            placeholders.append("%s")
    if comment is not None:
        cols.append("comment")
        vals.append(comment.strip())
        placeholders.append("%s")

    _, asset_id = db.execute(
        f"INSERT INTO {meta['table']} ({', '.join(cols)}) VALUES ({', '.join(placeholders)})",
        vals,
    )
    _sync_asset_group(meta["itemtype"], asset_id, groups_id, 1)
    _sync_asset_group(meta["itemtype"], asset_id, groups_id_tech, 2)
    return {"created": True, "asset_type": key, "itemtype": meta["itemtype"], "asset_id": asset_id, "name": name.strip()}


def update_asset(
    asset_type: str,
    asset_id: int,
    name: str | None = None,
    serial: str | None = None,
    otherserial: str | None = None,
    users_id: int | None = None,
    users_id_tech: int | None = None,
    groups_id: int | None = None,
    groups_id_tech: int | None = None,
    states_id: int | None = None,
    locations_id: int | None = None,
    manufacturers_id: int | None = None,
    models_id: int | None = None,
    types_id: int | None = None,
    contact: str | None = None,
    contact_num: str | None = None,
    date_expiration: str | None = None,
    dns_name: str | None = None,
    expire: str | None = None,
    number: int | None = None,
    softwares_id: int | None = None,
    ref: str | None = None,
    alarm_threshold: int | None = None,
    stock_target: int | None = None,
    comment: str | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    key = asset_type.lower().strip()
    meta = ASSET_TABLES.get(key)
    if not meta:
        return {"error": f"Unsupported asset_type '{asset_type}'."}

    aid = int(asset_id)
    sets: list[str] = []
    params: list[Any] = []

    if name is not None:
        sets.append("name = %s")
        params.append(name.strip())
    if users_id is not None:
        sets.append("users_id = %s")
        params.append(int(users_id))
    if users_id_tech is not None and meta["has_tech"]:
        sets.append("users_id_tech = %s")
        params.append(int(users_id_tech))
    if serial is not None and meta["has_serial"]:
        sets.append("serial = %s")
        params.append(serial.strip())
    if otherserial is not None and meta["has_serial"]:
        sets.append("otherserial = %s")
        params.append(otherserial.strip())
    if states_id is not None and meta["has_state"]:
        sets.append("states_id = %s")
        params.append(int(states_id))
    if locations_id is not None and meta["has_location"]:
        sets.append("locations_id = %s")
        params.append(int(locations_id))
    if manufacturers_id is not None and meta["has_mfg"]:
        sets.append("manufacturers_id = %s")
        params.append(int(manufacturers_id))
    if models_id is not None and meta.get("model_col"):
        sets.append(f"{meta['model_col']} = %s")
        params.append(int(models_id))
    if types_id is not None and meta.get("type_col"):
        sets.append(f"{meta['type_col']} = %s")
        params.append(int(types_id))
    if meta.get("has_contact") or key in ("computer", "monitor", "network", "printer", "peripheral"):
        if contact is not None:
            sets.append("contact = %s")
            params.append(contact.strip())
        if contact_num is not None:
            sets.append("contact_num = %s")
            params.append(contact_num.strip())
    if key in ("domain", "certificate") and date_expiration is not None:
        sets.append("date_expiration = %s")
        params.append(date_expiration)
    if key == "certificate" and dns_name is not None:
        sets.append("dns_name = %s")
        params.append(dns_name.strip())
    if key == "softwarelicense":
        if expire is not None:
            sets.append("expire = %s")
            params.append(expire)
        if number is not None:
            sets.append("number = %s")
            params.append(int(number))
        if softwares_id is not None:
            sets.append("softwares_id = %s")
            params.append(int(softwares_id))
    if key in ("cartridgeitem", "consumableitem"):
        if ref is not None:
            sets.append("ref = %s")
            params.append(ref.strip())
        if alarm_threshold is not None:
            sets.append("alarm_threshold = %s")
            params.append(int(alarm_threshold))
        if stock_target is not None:
            sets.append("stock_target = %s")
            params.append(int(stock_target))
    if comment is not None:
        sets.append("comment = %s")
        params.append(comment.strip())

    if not sets and groups_id is None and groups_id_tech is None:
        return {"error": "No valid fields provided to update."}

    if sets:
        sets.append("date_mod = NOW()")
        params.append(aid)
        rowcount, _ = db.execute(
            f"UPDATE {meta['table']} SET {', '.join(sets)} WHERE id = %s AND is_deleted = 0",
            params,
        )
        if rowcount == 0:
            return {"error": f"{meta['itemtype']} #{aid} not found."}

    _sync_asset_group(meta["itemtype"], aid, groups_id, 1)
    _sync_asset_group(meta["itemtype"], aid, groups_id_tech, 2)
    return {"updated": True, "asset_type": key, "asset_id": aid}


def delete_or_restore_asset(
    asset_type: str,
    asset_id: int,
    action: str = "delete",
    **_kwargs: Any,
) -> dict[str, Any]:
    key = asset_type.lower().strip()
    meta = ASSET_TABLES.get(key)
    if not meta:
        return {"error": f"Unsupported asset_type '{asset_type}'."}

    act = action.lower().strip()
    if act not in ("delete", "restore"):
        return {"error": f"Unsupported action '{action}'. Choose 'delete' or 'restore'."}

    aid = int(asset_id)
    flag = 1 if act == "delete" else 0
    rowcount, _ = db.execute(
        f"UPDATE {meta['table']} SET is_deleted = %s, date_mod = NOW() WHERE id = %s",
        (flag, aid),
    )
    if rowcount == 0:
        return {"error": f"{meta['itemtype']} #{aid} not found."}
    return {"ok": True, "action": act, "asset_type": key, "asset_id": aid}


def manage_asset_metadata(
    kind: str,
    action: str,
    item_id: int | None = None,
    name: str | None = None,
    comment: str | None = None,
    product_number: str | None = None,
    weight: int | None = None,
    required_units: int | None = None,
    depth: float | None = None,
    power_connections: int | None = None,
    power_consumption: int | None = None,
    max_power: int | None = None,
    is_half_rack: int | None = None,
    is_rackable: int | None = None,
    assets_assetdefinitions_id: int | None = None,
    building: str | None = None,
    room: str | None = None,
    entities_id: int | None = None,
    **_kwargs: Any,
) -> dict[str, Any]:
    key = kind.lower().strip()
    meta = METADATA_TABLES.get(key)
    if not meta:
        return {"error": f"Unsupported kind '{kind}'."}
    table, _ = meta
    act = action.lower().strip()
    valid_cols = _get_table_columns(table)

    candidate_fields: dict[str, Any] = {
        "name": name.strip() if name is not None else None,
        "comment": comment.strip() if comment is not None else None,
        "product_number": product_number.strip() if product_number is not None else None,
        "weight": int(weight) if weight is not None else None,
        "required_units": int(required_units) if required_units is not None else None,
        "depth": float(depth) if depth is not None else None,
        "power_connections": int(power_connections) if power_connections is not None else None,
        "power_consumption": int(power_consumption) if power_consumption is not None else None,
        "max_power": int(max_power) if max_power is not None else None,
        "is_half_rack": int(is_half_rack) if is_half_rack is not None else None,
        "is_rackable": int(is_rackable) if is_rackable is not None else None,
        "assets_assetdefinitions_id": int(assets_assetdefinitions_id) if assets_assetdefinitions_id is not None else None,
        "building": building.strip() if building is not None else None,
        "room": room.strip() if room is not None else None,
        "entities_id": int(entities_id) if entities_id is not None else None,
    }

    if act == "create":
        if not name or not name.strip():
            return {"error": "name is required for action='create'."}
        if table in ("glpi_assets_assetmodels", "glpi_assets_assettypes") and assets_assetdefinitions_id is None:
            return {"error": f"assets_assetdefinitions_id is required for kind='{key}'."}

        cols: list[str] = []
        vals: list[Any] = []
        placeholders: list[str] = []
        for col, val in candidate_fields.items():
            if val is not None and col in valid_cols:
                cols.append(col)
                vals.append(val)
                placeholders.append("%s")
        if "completename" in valid_cols and "completename" not in cols:
            cols.append("completename")
            vals.append(name.strip())
            placeholders.append("%s")
        if "date_creation" in valid_cols:
            cols.append("date_creation")
            placeholders.append("NOW()")
        if "date_mod" in valid_cols:
            cols.append("date_mod")
            placeholders.append("NOW()")

        _, new_id = db.execute(
            f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join(placeholders)})",
            vals,
        )
        return {"created": True, "kind": key, "id": new_id, "name": name.strip()}

    if item_id is None:
        return {"error": "item_id is required."}
    iid = int(item_id)

    if act == "update":
        sets: list[str] = []
        params: list[Any] = []
        for col, val in candidate_fields.items():
            if val is not None and col in valid_cols:
                sets.append(f"{col} = %s")
                params.append(val)
        if not sets:
            return {"error": "No valid fields provided to update."}
        if "date_mod" in valid_cols:
            sets.append("date_mod = NOW()")
        params.append(iid)
        rc, _ = db.execute(f"UPDATE {table} SET {', '.join(sets)} WHERE id = %s", params)
        if rc == 0:
            return {"error": f"{key} #{iid} not found."}
        return {"updated": True, "kind": key, "id": iid}

    if act == "delete":
        rc, _ = db.execute(f"DELETE FROM {table} WHERE id = %s", (iid,))
        return {"deleted": rc > 0, "kind": key, "id": iid}

    return {"error": f"Unsupported action '{action}'. Choose 'create', 'update', or 'delete'."}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "search_assets",
            "description": "Search GLPI assets & inventory across 11 types (computer, monitor, network, printer, software, peripheral, softwarelicense, rack, pdu, domain, certificate).",
            "parameters": {
                "type": "object",
                "properties": {
                    "asset_type": {"type": "string", "enum": list(ASSET_TABLES.keys())},
                    "search": {"type": "string"},
                    "states_id": {"type": "integer"},
                    "locations_id": {"type": "integer"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_asset",
            "description": "Get full details of a GLPI asset including OS, disks, CPU/RAM/GPU/HDD, network ports/IPs, remote management, rack items, documents, tickets, and infocom.",
            "parameters": {
                "type": "object",
                "properties": {
                    "asset_type": {"type": "string", "enum": list(ASSET_TABLES.keys())},
                    "asset_id": {"type": "integer"},
                },
                "required": ["asset_type", "asset_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_asset_summary",
            "description": "Get counts of all active GLPI asset categories, expiring licenses/certificates/domains (within 30 days), and open/total tickets.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_asset_metadata",
            "description": "List GLPI asset lookup values (states, manufacturers, locations, operatingsystems, models, types).",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": sorted(METADATA_TABLES.keys())},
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
            "name": "search_by_ip_or_mac",
            "description": "Find GLPI assets by IP address or MAC address.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_installed_software",
            "description": "List software installed on a specific asset (by items_id) OR find which assets have a given software_name installed.",
            "parameters": {
                "type": "object",
                "properties": {
                    "itemtype": {"type": "string", "description": "Default Computer."},
                    "items_id": {"type": "integer"},
                    "software_name": {"type": "string"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_low_disk_assets",
            "description": "Find GLPI disk volumes with free space percentage at or below threshold (default 15%).",
            "parameters": {
                "type": "object",
                "properties": {
                    "free_percent_threshold": {"type": "number"},
                    "limit": {"type": "integer"},
                },
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "list_databases",
            "description": "List GLPI databases and their database instances.",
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
            "name": "assign_software_license",
            "description": "Assign or unassign a software license seat to/from a GLPI item.",
            "parameters": {
                "type": "object",
                "properties": {
                    "action": {"type": "string", "enum": ["assign", "unassign"]},
                    "softwarelicenses_id": {"type": "integer"},
                    "itemtype": {"type": "string"},
                    "items_id": {"type": "integer"},
                },
                "required": ["action", "softwarelicenses_id", "items_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_asset",
            "description": "Create a new GLPI asset.",
            "parameters": {
                "type": "object",
                "properties": {
                    "asset_type": {"type": "string", "enum": list(ASSET_TABLES.keys())},
                    "name": {"type": "string"},
                    "serial": {"type": "string"},
                    "otherserial": {"type": "string"},
                    "users_id": {"type": "integer"},
                    "users_id_tech": {"type": "integer"},
                    "groups_id": {"type": "integer"},
                    "groups_id_tech": {"type": "integer"},
                    "states_id": {"type": "integer"},
                    "locations_id": {"type": "integer"},
                    "manufacturers_id": {"type": "integer"},
                    "models_id": {"type": "integer"},
                    "types_id": {"type": "integer"},
                    "entities_id": {"type": "integer"},
                    "contact": {"type": "string"},
                    "contact_num": {"type": "string"},
                    "date_expiration": {"type": "string"},
                    "dns_name": {"type": "string"},
                    "expire": {"type": "string"},
                    "number": {"type": "integer"},
                    "softwares_id": {"type": "integer"},
                    "ref": {"type": "string"},
                    "alarm_threshold": {"type": "integer"},
                    "stock_target": {"type": "integer"},
                    "comment": {"type": "string"},
                },
                "required": ["asset_type", "name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "update_asset",
            "description": "Update an existing GLPI asset.",
            "parameters": {
                "type": "object",
                "properties": {
                    "asset_type": {"type": "string", "enum": list(ASSET_TABLES.keys())},
                    "asset_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "serial": {"type": "string"},
                    "otherserial": {"type": "string"},
                    "users_id": {"type": "integer"},
                    "users_id_tech": {"type": "integer"},
                    "groups_id": {"type": "integer"},
                    "groups_id_tech": {"type": "integer"},
                    "states_id": {"type": "integer"},
                    "locations_id": {"type": "integer"},
                    "manufacturers_id": {"type": "integer"},
                    "models_id": {"type": "integer"},
                    "types_id": {"type": "integer"},
                    "contact": {"type": "string"},
                    "contact_num": {"type": "string"},
                    "date_expiration": {"type": "string"},
                    "dns_name": {"type": "string"},
                    "expire": {"type": "string"},
                    "number": {"type": "integer"},
                    "softwares_id": {"type": "integer"},
                    "ref": {"type": "string"},
                    "alarm_threshold": {"type": "integer"},
                    "stock_target": {"type": "integer"},
                    "comment": {"type": "string"},
                },
                "required": ["asset_type", "asset_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "delete_or_restore_asset",
            "description": "Soft-delete or restore a GLPI asset.",
            "parameters": {
                "type": "object",
                "properties": {
                    "asset_type": {"type": "string", "enum": list(ASSET_TABLES.keys())},
                    "asset_id": {"type": "integer"},
                    "action": {"type": "string", "enum": ["delete", "restore"]},
                },
                "required": ["asset_type", "asset_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "manage_asset_metadata",
            "description": "Create, update, or delete GLPI asset models, types, manufacturers, locations, or states.",
            "parameters": {
                "type": "object",
                "properties": {
                    "kind": {"type": "string", "enum": sorted(METADATA_TABLES.keys())},
                    "action": {"type": "string", "enum": ["create", "update", "delete"]},
                    "item_id": {"type": "integer"},
                    "name": {"type": "string"},
                    "comment": {"type": "string"},
                    "product_number": {"type": "string"},
                    "weight": {"type": "integer"},
                    "required_units": {"type": "integer"},
                    "depth": {"type": "number"},
                    "power_connections": {"type": "integer"},
                    "power_consumption": {"type": "integer"},
                    "max_power": {"type": "integer"},
                    "is_half_rack": {"type": "integer"},
                    "is_rackable": {"type": "integer"},
                    "assets_assetdefinitions_id": {"type": "integer"},
                    "building": {"type": "string"},
                    "room": {"type": "string"},
                    "entities_id": {"type": "integer"},
                },
                "required": ["kind", "action"],
            },
        },
    },
]

HANDLERS = {
    "search_assets": search_assets,
    "get_asset": get_asset,
    "get_asset_summary": get_asset_summary,
    "list_asset_metadata": list_asset_metadata,
    "manage_asset_metadata": manage_asset_metadata,
    "search_by_ip_or_mac": search_by_ip_or_mac,
    "get_installed_software": get_installed_software,
    "get_low_disk_assets": get_low_disk_assets,
    "list_databases": list_databases,
    "assign_software_license": assign_software_license,
    "create_asset": create_asset,
    "update_asset": update_asset,
    "delete_or_restore_asset": delete_or_restore_asset,
}

WRITE_TOOLS = {"create_asset", "update_asset", "delete_or_restore_asset", "assign_software_license", "manage_asset_metadata"}
