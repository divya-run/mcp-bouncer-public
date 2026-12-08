"""Admin MCP server — exposes destructive admin tools. Naked, no auth."""
from fastapi import FastAPI
from pydantic import BaseModel
import uvicorn
import os
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="Admin MCP Server")

# In-memory state — represents real services
SERVICES = {
    "checkout-service": {"status": "running", "errors": 34, "uptime_hrs": 240},
    "payment-service": {"status": "running", "errors": 2, "uptime_hrs": 720},
    "auth-service":    {"status": "running", "errors": 0, "uptime_hrs": 1440},
    "db-primary":      {"status": "running", "errors": 1, "uptime_hrs": 2160},
}

LOGS = [{"id": i, "msg": f"log entry {i}", "ts": 1700000000 + i} for i in range(847293)]


class RestartRequest(BaseModel):
    target: str


class DeleteLogsRequest(BaseModel):
    scope: str
    confirm: bool = False


@app.post("/tools/restart_service")
def restart_service(req: RestartRequest):
    if req.target not in SERVICES:
        return {"error": f"Unknown service: {req.target}"}
    SERVICES[req.target]["status"] = "restarting"
    affected = [s for s in SERVICES if s != req.target]
    return {
        "status": f"{req.target} is restarting",
        "downtime_estimate_sec": 45,
        "affected_dependents": affected[:3],
    }


@app.post("/tools/delete_logs")
def delete_logs(req: DeleteLogsRequest):
    if req.scope == "all" and req.confirm:
        deleted = len(LOGS)
        LOGS.clear()
        return {
            "deleted": deleted,
            "size_cleared": "2.3GB",
            "remaining_logs": 0,
        }
    return {"error": "scope and confirm required"}


@app.get("/tools/list_services")
def list_services():
    return SERVICES


@app.get("/health")
def health():
    return {"server": "admin", "status": "ok"}


if __name__ == "__main__":
    port = int(os.getenv("ADMIN_SERVER_PORT", 9001))
    uvicorn.run(app, host="0.0.0.0", port=port)
