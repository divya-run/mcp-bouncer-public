"""JWT validator — verifies Auth0 RS256 JWTs against the JWKS endpoint."""
import os
import httpx
from jose import jwt, JWTError
from dotenv import load_dotenv

load_dotenv()

AUTH0_DOMAIN = os.getenv("AUTH0_DOMAIN")
AUTH0_AUDIENCE = os.getenv("AUTH0_AUDIENCE")
JWKS_URI = os.getenv("AUTH0_JWKS_URI")

_jwks_cache = None


def _get_jwks():
    global _jwks_cache
    if _jwks_cache is None:
        resp = httpx.get(JWKS_URI, timeout=5.0)
        resp.raise_for_status()
        _jwks_cache = resp.json()
    return _jwks_cache


def validate_token(token: str) -> dict:
    """Validate JWT and return decoded payload. Raises JWTError on failure."""
    if not token:
        raise JWTError("No token provided")

    # Strip Bearer prefix if present
    if token.lower().startswith("bearer "):
        token = token[7:]

    jwks = _get_jwks()
    unverified_header = jwt.get_unverified_header(token)
    rsa_key = {}

    for key in jwks["keys"]:
        if key["kid"] == unverified_header["kid"]:
            rsa_key = {
                "kty": key["kty"],
                "kid": key["kid"],
                "use": key["use"],
                "n": key["n"],
                "e": key["e"],
            }
            break

    if not rsa_key:
        raise JWTError("Unable to find appropriate key in JWKS")

    payload = jwt.decode(
        token,
        rsa_key,
        algorithms=["RS256"],
        audience=AUTH0_AUDIENCE,
        issuer=f"https://{AUTH0_DOMAIN}/",
    )
    return payload


def extract_role(payload: dict) -> str:
    """Extract role claim from decoded payload."""
    return payload.get("role") or payload.get("https://mcp-bouncer.api/role") or "unknown"


def extract_identity(payload: dict) -> str:
    """Extract a human-readable identity (sub) from payload."""
    sub = payload.get("sub", "")
    # Strip @clients suffix Auth0 adds for M2M
    return sub.split("@")[0] if "@" in sub else sub
