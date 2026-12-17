from typing import Any, Callable

from app.skills import assets, documents, itil, management, sql, tickets, users

_MODULES = [tickets, assets, users, sql, documents, itil, management]

ALL_TOOL_DEFINITIONS: list[dict[str, Any]] = []
ALL_HANDLERS: dict[str, Callable[..., dict[str, Any]]] = {}
WRITE_TOOLS: set[str] = set()

for _mod in _MODULES:
    ALL_TOOL_DEFINITIONS.extend(_mod.TOOL_DEFINITIONS)
    ALL_HANDLERS.update(_mod.HANDLERS)
    WRITE_TOOLS.update(_mod.WRITE_TOOLS)

ALL_SKILL_NAMES = sorted(ALL_HANDLERS.keys())


def get_tools(enable_db_write: bool) -> list[dict[str, Any]]:
    if enable_db_write:
        return ALL_TOOL_DEFINITIONS
    return [
        tool
        for tool in ALL_TOOL_DEFINITIONS
        if tool["function"]["name"] not in WRITE_TOOLS
    ]


def execute_tool(name: str, arguments: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    handler = ALL_HANDLERS.get(name)
    if handler is None:
        return {"error": f"Unknown skill '{name}'."}

    if name in WRITE_TOOLS and not context.get("enable_db_write", False):
        return {"error": f"Skill '{name}' is disabled because Allow AI Database Write Actions is off."}

    try:
        return handler(**arguments, context=context)
    except Exception as exc:
        return {"error": f"Skill '{name}' failed: {exc}"}
