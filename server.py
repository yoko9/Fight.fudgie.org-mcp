import json
import os

import httpx
from fastmcp import FastMCP

BASE = "https://fight.fudgie.org/search/api"
MAX_CHARS = 12000  # hard cap per tool result, keeps token use small

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://fight.fudgie.org/search/about/",
}

mcp = FastMCP("fudgie-fight")


def _get(path: str, params: dict | None = None) -> str:
    params = {k: v for k, v in (params or {}).items() if v not in (None, "")}
    try:
        r = httpx.get(
            f"{BASE}{path}",
            params=params,
            headers=HEADERS,
            timeout=60,
            follow_redirects=True,
        )
        r.raise_for_status()
        text = json.dumps(r.json(), ensure_ascii=False)
    except Exception as e:
        return f"error: {e}"
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + f"... [truncated, {len(text)} chars total; narrow with show/date/limit]"
    return text


@mcp.tool()
def search_transcripts(
    q: str,
    shows: str = "",
    mode: str = "keyword",
    exact: bool = False,
    order: str = "recent",
    start_date: str = "",
    end_date: str = "",
    limit: int = 10,
    offset: int = 0,
) -> str:
    """Search podcast/video transcripts on fight.fudgie.org (keyword or semantic).
    q: terms or a remembered line. shows: comma-separated show ids (e.g. 'nf' for America First,
    'aj' Alex Jones, 'jr' Rogan; use list_shows for ids). mode: 'keyword' or 'semantic'
    (semantic ignores exact/offset). order: 'episode', 'recent' or 'score'.
    Dates: YYYY-MM-DD. Narrow with shows/dates first, keep limit small."""
    return _get(
        "/search/",
        {
            "q": q,
            "s": shows,
            "mode": mode,
            "exact": "on" if exact else None,
            "order": order,
            "start_date": start_date,
            "end_date": end_date,
            "limit": limit,
            "offset": offset if mode == "keyword" else None,
        },
    )


@mcp.tool()
def list_shows() -> str:
    """List all shows with their ids (use ids in search_transcripts 'shows')."""
    return _get("/shows/", {"limit": 1000})


@mcp.tool()
def list_episodes(show_id: str, limit: int = 20) -> str:
    """List recent episodes of one show."""
    return _get(f"/shows/{show_id}/episodes/", {"limit": limit})


@mcp.tool()
def get_episode(show_id: str, episode_id: str) -> str:
    """Get one episode (metadata, and transcript if the API returns it). Output is capped."""
    return _get(f"/shows/{show_id}/episodes/{episode_id}/")


if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))
