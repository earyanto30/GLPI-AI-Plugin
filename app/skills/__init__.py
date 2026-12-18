from typing import Any, Callable

from app.skills import assets, assets_extra, documents, itil, management, projects, sql, tickets, tickets_extra, users, websearch

_MODULES = [tickets, tickets_extra, assets, assets_extra, users, sql, documents, itil, projects, management, websearch]

ALL_TOOL_DEFINITIONS: list[dict[str, Any]] = []
ALL_HANDLERS: dict[str, Callable[..., dict[str, Any]]] = {}
WRITE_TOOLS: set[str] = set()
WEB_TOOLS: set[str] = set()

for _mod in _MODULES:
    ALL_TOOL_DEFINITIONS.extend(_mod.TOOL_DEFINITIONS)
    ALL_HANDLERS.update(_mod.HANDLERS)
    WRITE_TOOLS.update(_mod.WRITE_TOOLS)
    WEB_TOOLS.update(getattr(_mod, "WEB_TOOLS", set()))

ALL_SKILL_NAMES = sorted(ALL_HANDLERS.keys())


def get_tools(enable_db_write: bool, enable_web_search: bool = False) -> list[dict[str, Any]]:
    tools = []
    for tool in ALL_TOOL_DEFINITIONS:
        name = tool["function"]["name"]
        if name in WRITE_TOOLS and not enable_db_write:
            continue
        if name in WEB_TOOLS and not enable_web_search:
            continue
        tools.append(tool)
    return tools


def execute_tool(name: str, arguments: dict[str, Any], context: dict[str, Any]) -> dict[str, Any]:
    handler = ALL_HANDLERS.get(name)
    if handler is None:
        return {"error": f"Unknown skill '{name}'."}

    if name in WRITE_TOOLS and not context.get("enable_db_write", False):
        return {"error": f"Skill '{name}' is disabled because Allow AI Database Write Actions is off."}

    if name in WEB_TOOLS and not context.get("enable_web_search", False):
        return {"error": f"Skill '{name}' is disabled because Web Search is off."}

    try:
        return handler(**arguments, context=context)
    except Exception as exc:
        return {"error": f"Skill '{name}' failed: {exc}"}
