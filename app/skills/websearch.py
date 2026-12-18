from typing import Any

from ddgs import DDGS


def web_search(query: str, max_results: int = 5, **_kwargs: Any) -> dict[str, Any]:
    q = query.strip()
    if not q:
        return {"error": "Search query cannot be empty."}

    cap = max(1, min(int(max_results), 10))
    last_err: Exception | None = None

    for backend in ("bing", "yahoo", "auto"):
        try:
            raw_results = DDGS(timeout=10).text(q, max_results=cap, backend=backend)
            if not raw_results:
                continue
            items = [
                {
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                }
                for r in raw_results
            ]
            if items:
                return {"query": q, "backend": backend, "count": len(items), "results": items}
        except Exception as exc:
            last_err = exc
            continue

    if last_err is not None:
        return {"error": f"Web search failed: {last_err}"}
    return {"query": q, "count": 0, "results": []}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for GLPI documentation, IT troubleshooting, CVEs, error codes, or vendor/hardware manuals. Always cite source URLs in your reply.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Search query string."},
                    "max_results": {"type": "integer", "description": "Max results (1-10, default 5)."},
                },
                "required": ["query"],
            },
        },
    }
]

HANDLERS = {"web_search": web_search}
WRITE_TOOLS: set[str] = set()
WEB_TOOLS: set[str] = {"web_search"}
