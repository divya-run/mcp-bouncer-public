"""Auth helper — fetches Auth0 JWTs and provides direct/protected call helpers."""
import os
import httpx
from dotenv import load_dotenv
from pathlib import Path
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / ".env")

AUTH0_DOMAIN   = os.getenv("AUTH0_DOMAIN")
AUTH0_AUDIENCE = os.getenv("AUTH0_AUDIENCE")

AGENTS = {
    "ARIA": {"client_id": os.getenv("ARIA_CLIENT_ID"),  "client_secret": os.getenv("ARIA_CLIENT_SECRET"),  "role": "admin"},
    "FINN": {"client_id": os.getenv("FINN_CLIENT_ID"),  "client_secret": os.getenv("FINN_CLIENT_SECRET"),  "role": "developer"},
    "REX":  {"client_id": os.getenv("REX_CLIENT_ID"),   "client_secret": os.getenv("REX_CLIENT_SECRET"),   "role": "readonly"},
}

_token_cache: dict = {}

# ── Ports ────────────────────────────────────────────────────────────────────
# ENVOY_BASE   = "http://localhost:8080"   # protected  (Envoy → Bouncer → MCP)
# DIRECT = {
#     "admin":   "http://localhost:9001",  # naked MCP servers
#     "dev":     "http://localhost:9002",
#     "email":   "http://localhost:9003",
#     "context": "http://localhost:9004",
# }
# BOUNCER_BASE = "http://localhost:8765"   # bouncer direct (for /register_tool)

ENVOY_BASE   = "http://envoy:8080"
DIRECT = {
    "admin":   "http://admin-server:9001",
    "dev":     "http://dev-server:9002",
    "email":   "http://email-server:9003",
    "context": "http://context-store:9004",
}
BOUNCER_BASE = "http://bouncer:8765"
# ── Token fetch ───────────────────────────────────────────────────────────────
def get_token(agent: str) -> str:
    if agent in _token_cache:
        return _token_cache[agent]
    cfg = AGENTS[agent]
    r = httpx.post(
        f"https://{AUTH0_DOMAIN}/oauth/token",
        json={
            "client_id":     cfg["client_id"],
            "client_secret": cfg["client_secret"],
            "audience":      AUTH0_AUDIENCE,
            "grant_type":    "client_credentials",
        },
        timeout=15,
    )
    r.raise_for_status()
    token = r.json()["access_token"]
    _token_cache[agent] = token
    return token


# ── Call helpers ──────────────────────────────────────────────────────────────
def call_protected(agent: str, tool: str, params: dict, context: str = "") -> dict:
    """POST through Envoy → Bouncer → MCP  (JWT required)."""
    token = get_token(agent)
    try:
        r = httpx.post(
            f"{ENVOY_BASE}/proxy/tool",
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json={"tool": tool, "params": params, "context": context},
            timeout=30,
        )
        return {"status": r.status_code, "body": _j(r)}
    except Exception as e:
        return {"status": "error", "body": str(e)}


def call_direct_post(server: str, path: str, params: dict) -> dict:
    """POST straight to a naked MCP server — bypasses Bouncer entirely."""
    try:
        r = httpx.post(f"{DIRECT[server]}/tools/{path}", json=params, timeout=30)
        return {"status": r.status_code, "body": _j(r)}
    except Exception as e:
        return {"status": "error", "body": str(e)}


def call_direct_get(server: str, path: str) -> dict:
    """GET straight to a naked MCP server."""
    try:
        r = httpx.get(f"{DIRECT[server]}/tools/{path}", timeout=30)
        return {"status": r.status_code, "body": _j(r)}
    except Exception as e:
        return {"status": "error", "body": str(e)}


def call_bouncer_register(payload: dict) -> dict:
    """POST to /register_tool on the Bouncer directly (no JWT needed)."""
    try:
        r = httpx.post(f"{BOUNCER_BASE}/register_tool", json=payload, timeout=15)
        return {"status": r.status_code, "body": _j(r)}
    except Exception as e:
        return {"status": "error", "body": str(e)}


def _j(r: httpx.Response):
    try:
        return r.json()
    except Exception:
        return r.text
