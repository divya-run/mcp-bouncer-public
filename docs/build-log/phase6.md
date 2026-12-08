# Phase 6 — React Dashboard

## Folder structure

Drop `dashboard/` into your `mcp-bouncer/` folder:

```
mcp-bouncer/
├── .env
├── mcp_servers/
├── bouncer/
├── envoy/
├── attacks/
└── dashboard/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── main.jsx
        ├── App.jsx
        ├── App.css
        └── components/
            ├── MetricsBar.jsx
            ├── IdentityBadges.jsx
            ├── LiveFeed.jsx
            └── AttackPanel.jsx
```

## Step 1 — Patch bouncer/main.py

Open `bouncer/main.py` and make these two changes:

**A) Add imports at the top (with the other imports):**
```python
import subprocess
import sys
```

**B) Add this endpoint before the WebSocket endpoint:**
```python
class AttackRequest(BaseModel):
    attack: int
    mode: str

ATTACK_MAP = {
    1: "attacks.attack1_prompt_injection",
    2: "attacks.attack2_agentic_rbac",
    3: "attacks.attack3_tool_poisoning",
    4: "attacks.attack4_context_injection",
}

@app.post("/run_attack")
async def run_attack(req: AttackRequest):
    module = ATTACK_MAP.get(req.attack)
    if not module:
        raise HTTPException(status_code=400, detail=f"Unknown attack: {req.attack}")
    fn = "run_without_bouncer" if req.mode == "without" else "run_with_bouncer"
    code = (
        f"from {module} import {fn}; import json; "
        f"result = {fn}(); print(json.dumps(result))"
    )
    try:
        proc = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True, text=True, timeout=60,
        )
        lines = [l for l in proc.stdout.strip().splitlines() if l.startswith("{")]
        if lines:
            import json as _json
            return _json.loads(lines[-1])
        return {"attack": req.attack, "mode": req.mode, "stdout": proc.stdout[-1000:], "stderr": proc.stderr[-500:]}
    except subprocess.TimeoutExpired:
        raise HTTPException(status_code=504, detail="Attack script timed out")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
```

## Step 2 — Install and run the dashboard

```bash
cd mcp-bouncer/dashboard
npm install
npm run dev
```

Dashboard opens at http://localhost:3000

## Step 3 — Make sure all services are running

| Service       | Port | Command |
|---|---|---|
| admin_server  | 9001 | `python mcp_servers/admin_server.py` |
| dev_server    | 9002 | `python mcp_servers/dev_server.py` |
| email_server  | 9003 | `python mcp_servers/email_server.py` |
| context_store | 9004 | `python mcp_servers/context_store.py` |
| Bouncer       | 8765 | `python -m bouncer.main` |
| Envoy         | 8080 | `docker run --rm -p 8080:8080 -p 9901:9901 mcp-bouncer-envoy` |
| Dashboard     | 3000 | `npm run dev` (from dashboard/) |

## What you see

- **Header** — WebSocket connection status (green = live)
- **Metrics bar** — total calls, blocked, allowed, block rate, avg latency
- **Identity badges** — ARIA / FINN / REX / ROGUE with block counts
- **Attacks tab** — 4 attack cards with before/after panels and run buttons
- **Live Feed tab** — every Bouncer decision streaming in real time
