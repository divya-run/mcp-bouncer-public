# Phase 3 — Bouncer Control Plane

The security proxy itself. Runs on port 8765 (HTTP) and exposes a WebSocket at `/ws` for the dashboard.

## Files

```
bouncer/
├── main.py                # FastAPI app — HTTP + WebSocket
├── jwt_validator.py       # Auth0 JWT validation via JWKS
├── rbac.py                # Role → tool permission map
├── slm_detector.py        # Llama-based intent classifier
├── schema_validator.py    # Tool registration field inspection
├── context_sanitizer.py   # Strips injections from context store writes
└── metrics.py             # Decision tracking for dashboard
```

## Setup

This builds on Phase 2. You should already have:
- `mcp-bouncer/` folder
- `venv/` activated
- `.env` filled in with Auth0 + Groq values
- 4 MCP servers running

### Install Phase 3

Drop the `bouncer/` folder from this zip into your existing `mcp-bouncer/` folder.

### Run the Bouncer

In a 5th terminal tab (with `venv` activated):

```bash
cd mcp-bouncer
python -m bouncer.main
```

You should see:
```
Uvicorn running on http://0.0.0.0:8765
```

### Verify it's alive

```bash
curl http://localhost:8765/health
# {"service":"bouncer","status":"ok"}

curl http://localhost:8765/metrics
# {"total_calls":0, "blocked":0, ...}
```

## How it processes a request

```
POST /proxy/tool
  Authorization: Bearer <JWT>
  body: {"tool": "admin::restart_service", "params": {...}}

  ↓ JWT validator (signature, expiry, audience, issuer)
  ↓ RBAC (role claim → tool permission map)
  ↓ SLM detector (Llama classifies params for injection)
  ↓ Forward to backend MCP server
  ↓ Record decision + broadcast over WebSocket
```

For `context::write_context` the sanitizer scans the value and replaces injections with `[REDACTED BY BOUNCER]` before storing.

For `POST /register_tool`, the schema validator inspects fields for malicious patterns.

## Dashboard WebSocket

Connect to `ws://localhost:8765/ws` — receives `{"type": "decision", "data": {...}}` for every tool call processed.

## Next

Phase 4 — Envoy edge proxy that sits in front of the Bouncer for JWT validation at the network edge.
