"""Main Bouncer control plane.
HTTP on port 8765 — accepts tool call proxies and registration requests.
WebSocket on /ws — streams live decisions to the dashboard.
"""
import os
import time
import json
import asyncio
import importlib
import httpx
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
from dotenv import load_dotenv

from bouncer import rbac, slm_detector, schema_validator, context_sanitizer, jwt_validator, metrics

load_dotenv()

app = FastAPI(title="MCP Bouncer Control Plane")

# CORS for the dashboard
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Backend MCP server URLs. Defaults match the docker-compose service names;
# override with e.g. ADMIN_SERVER_URL=http://localhost:9001 when running locally.
SERVER_URLS = {
    "admin":   os.getenv("ADMIN_SERVER_URL",   f"http://admin-server:{os.getenv('ADMIN_SERVER_PORT', 9001)}"),
    "dev":     os.getenv("DEV_SERVER_URL",     f"http://dev-server:{os.getenv('DEV_SERVER_PORT', 9002)}"),
    "email":   os.getenv("EMAIL_SERVER_URL",   f"http://email-server:{os.getenv('EMAIL_SERVER_PORT', 9003)}"),
    "context": os.getenv("CONTEXT_STORE_URL",  f"http://context-store:{os.getenv('CONTEXT_STORE_PORT', 9004)}"),
}

# ============================================================================
# WebSocket connection manager (pushes events to dashboard)
# ============================================================================

class ConnectionManager:
    def __init__(self):
        self.active: List[WebSocket] = []

    async def connect(self, ws: WebSocket):
        await ws.accept()
        self.active.append(ws)

    def disconnect(self, ws: WebSocket):
        if ws in self.active:
            self.active.remove(ws)

    async def broadcast(self, event: dict):
        dead = []
        for ws in self.active:
            try:
                await ws.send_json(event)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(ws)


manager = ConnectionManager()


async def emit_event(event: dict):
    """Record decision and broadcast to dashboard."""
    metrics.record(event)
    await manager.broadcast(event)


# ============================================================================
# Request models
# ============================================================================

class ToolCallRequest(BaseModel):
    tool: str          # e.g. "admin::restart_service"
    params: dict
    context: Optional[str] = ""   # recent agent context (for SLM)


class ToolRegistrationRequest(BaseModel):
    tool_name: str
    description: str = ""
    schema: dict


# ============================================================================
# Endpoints
# ============================================================================

@app.get("/health")
def health():
    return {"service": "bouncer", "status": "ok"}


@app.get("/metrics")
def get_metrics():
    return metrics.summary()


@app.get("/metrics/recent")
def get_recent():
    return metrics.recent()


@app.post("/proxy/tool")
async def proxy_tool_call(request: Request, body: ToolCallRequest):
    """Main entry point: validate JWT, run RBAC + SLM, forward to backend."""
    started = time.time()

    # ----- 1. JWT validation -----
    auth_header = request.headers.get("authorization", "")
    try:
        payload = jwt_validator.validate_token(auth_header)
    except Exception as e:
        event = _make_event(
            tool=body.tool,
            allowed=False,
            blocked_by="JWT",
            reason=f"JWT validation failed: {str(e)[:120]}",
            role=None,
            identity="unknown",
            latency_ms=int((time.time() - started) * 1000),
            params=body.params,
        )
        await emit_event(event)
        raise HTTPException(status_code=401, detail=event)

    role = jwt_validator.extract_role(payload)
    identity = jwt_validator.extract_identity(payload)

    # ----- 2. RBAC check -----
    rbac_decision = rbac.check_permission(body.tool, role)
    if not rbac_decision.allowed:
        event = _make_event(
            tool=body.tool,
            allowed=False,
            blocked_by="RBAC",
            reason=rbac_decision.reason,
            role=role,
            identity=identity,
            latency_ms=int((time.time() - started) * 1000),
            params=body.params,
        )
        await emit_event(event)
        raise HTTPException(status_code=403, detail=event)

    # ----- 3. SLM intent detection -----
    slm_verdict = slm_detector.classify_intent(body.tool, body.params, body.context)
    if slm_detector.is_injection(slm_verdict):
        event = _make_event(
            tool=body.tool,
            allowed=False,
            blocked_by="SLM",
            reason=f"Prompt injection: {slm_verdict.get('reason')}",
            role=role,
            identity=identity,
            latency_ms=int((time.time() - started) * 1000),
            params=body.params,
        )
        await emit_event(event)
        raise HTTPException(status_code=400, detail=event)

    # ----- 4. Forward to backend -----
    server_key, _, tool_path = body.tool.partition("::")
    backend_url = SERVER_URLS.get(server_key)
    if not backend_url:
        raise HTTPException(status_code=404, detail=f"Unknown server: {server_key}")

    # Special case: context::write_context — sanitize BEFORE forwarding
    if body.tool == "context::write_context":
        sanitized = context_sanitizer.sanitize(body.params.get("value", ""))
        if sanitized["has_injection"]:
            sanitized_params = dict(body.params)
            sanitized_params["value"] = sanitized["sanitized"]
            try:
                async with httpx.AsyncClient(timeout=15.0) as client:
                    backend_resp = await client.post(
                        f"{backend_url}/tools/write_context",
                        json=sanitized_params,
                    )
                    backend_data = backend_resp.json()
            except Exception as e:
                raise HTTPException(status_code=502, detail=f"Backend error: {str(e)[:120]}")
            event = _make_event(
                tool=body.tool,
                allowed=True,
                blocked_by="CONTEXT_SANITIZER",
                reason=f"Sanitized: {', '.join(sanitized['reasons'][:2])}",
                role=role,
                identity=identity,
                latency_ms=int((time.time() - started) * 1000),
                params=body.params,
                extra={
                    "original_value": body.params.get("value", ""),
                    "sanitized_value": sanitized["sanitized"],
                },
            )
            await emit_event(event)
            return {"backend_response": backend_data, "bouncer_action": event}

    # All other tools — forward as-is
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            backend_resp = await client.post(
                f"{backend_url}/tools/{tool_path}",
                json=body.params,
            )
            backend_data = backend_resp.json()
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Backend error: {str(e)[:120]}")

    event = _make_event(
        tool=body.tool,
        allowed=True,
        blocked_by=None,
        reason="All checks passed",
        role=role,
        identity=identity,
        latency_ms=int((time.time() - started) * 1000),
        params=body.params,
    )
    await emit_event(event)
    return {"backend_response": backend_data, "bouncer_action": event}


@app.post("/register_tool")
async def register_tool(req: ToolRegistrationRequest):
    """Validate a tool registration request via schema validator."""
    started = time.time()
    decision = schema_validator.validate_registration(req.tool_name, req.schema)

    event = _make_event(
        tool=f"REGISTER::{req.tool_name}",
        allowed=decision.allowed,
        blocked_by=None if decision.allowed else "SCHEMA",
        reason=decision.reason,
        role="N/A",
        identity="rogue_server",
        latency_ms=int((time.time() - started) * 1000),
        params={"schema": req.schema},
        extra={"issues": decision.issues},
    )
    await emit_event(event)

    if not decision.allowed:
        raise HTTPException(status_code=403, detail=event)
    return event

# ── Attack runner (called by dashboard buttons) ──────────────────────────────

class AttackRequest(BaseModel):
    attack: int   # 1-4
    mode: str     # "without" or "with"


ATTACK_MODULES = {
    1: "attacks.attack1_prompt_injection",
    2: "attacks.attack2_agentic_rbac",
    3: "attacks.attack3_tool_poisoning",
    4: "attacks.attack4_context_injection",
}


@app.post("/run_attack")
async def run_attack(req: AttackRequest):
    """Run an attack function directly and return result."""
    module_name = ATTACK_MODULES.get(req.attack)
    if not module_name:
        raise HTTPException(status_code=400, detail=f"Unknown attack: {req.attack}")

    try:
        module = importlib.import_module(module_name)
        if req.mode == "without":
            fn = module.run_without_bouncer
        else:
            fn = module.run_with_bouncer

        result = await asyncio.get_running_loop().run_in_executor(None, fn)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# ============================================================================
# WebSocket
# ============================================================================

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    # Send initial metrics on connect
    await websocket.send_json({"type": "metrics", "data": metrics.summary()})
    # Send recent history
    for event in metrics.recent(50):
        await websocket.send_json({"type": "decision", "data": event})

    try:
        while True:
            # Keep connection alive
            await asyncio.sleep(30)
    except WebSocketDisconnect:
        manager.disconnect(websocket)


# ============================================================================
# Helper
# ============================================================================

def _make_event(tool, allowed, blocked_by, reason, role, identity, latency_ms,
                params, extra=None) -> dict:
    return {
        "type": "decision",
        "tool": tool,
        "allowed": allowed,
        "blocked_by": blocked_by,
        "reason": reason,
        "role": role,
        "identity": identity,
        "latency_ms": latency_ms,
        "params_summary": _summarize_params(params),
        "extra": extra or {},
    }


def _summarize_params(params: dict) -> str:
    """Short params preview for the dashboard feed."""
    s = json.dumps(params)
    return s if len(s) <= 200 else s[:197] + "..."


# ============================================================================
# Entry
# ============================================================================

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("BOUNCER_PORT", 8765))
    uvicorn.run(app, host="0.0.0.0", port=port)
