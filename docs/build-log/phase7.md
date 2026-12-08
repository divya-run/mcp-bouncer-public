# Phase 7 — Docker Compose

One command starts the entire system.

## Files to add to project

```
mcp-bouncer/
├── docker-compose.yml       ← new
├── Dockerfile.python        ← new (shared Python image)
└── dashboard/
    ├── Dockerfile.dashboard ← new
    └── nginx.conf           ← new
```

## Two patches required before building

### Patch 1 — bouncer/main.py SERVER_URLS

Find this block in `bouncer/main.py`:
```python
SERVER_URLS = {
    "admin":   f"http://localhost:{os.getenv('ADMIN_SERVER_PORT', 9001)}",
    "dev":     f"http://localhost:{os.getenv('DEV_SERVER_PORT', 9002)}",
    "email":   f"http://localhost:{os.getenv('EMAIL_SERVER_PORT', 9003)}",
    "context": f"http://localhost:{os.getenv('CONTEXT_STORE_PORT', 9004)}",
}
```

Replace with:
```python
SERVER_URLS = {
    "admin":   f"http://admin-server:{os.getenv('ADMIN_SERVER_PORT', 9001)}",
    "dev":     f"http://dev-server:{os.getenv('DEV_SERVER_PORT', 9002)}",
    "email":   f"http://email-server:{os.getenv('EMAIL_SERVER_PORT', 9003)}",
    "context": f"http://context-store:{os.getenv('CONTEXT_STORE_PORT', 9004)}",
}
```

### Patch 2 — dashboard/src/App.jsx WebSocket URL

Find:
```js
const WS_URL = `ws://${window.location.hostname}:8765/ws`;
```

Replace with:
```js
const WS_URL = `ws://${window.location.hostname}/ws`;
```

(nginx handles the port routing in Docker)

## Build and run

```bash
cd mcp-bouncer
docker-compose up --build
```

First build takes 3–5 minutes (downloads images, installs deps).
Subsequent starts are fast.

## Verify

```bash
curl http://localhost:8080/health    # Envoy → Bouncer
curl http://localhost:8765/health    # Bouncer direct
curl http://localhost:3000           # Dashboard
```

Open http://localhost:3000 in your browser.

## Stop everything

```bash
docker-compose down
```

## Next

Phase 8 — Railway deployment. Push this to GitHub, connect Railway, get a public URL.
