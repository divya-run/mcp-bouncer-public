# Phase 4 — Envoy Edge Proxy

Envoy sits in front of the Bouncer and validates JWTs at the network edge.
Bad/missing tokens get a `401` immediately — they never reach Python.

## Files

```
envoy/
├── envoy.yaml      # JWT validation + routing config
└── Dockerfile      # Wraps Envoy with the config baked in
```

## Setup

### 1. Make sure Docker Desktop is running on your Mac

If you don't have it: https://www.docker.com/products/docker-desktop

### 2. Drop the `envoy/` folder into your `mcp-bouncer/` directory

Your structure should now look like:

```
mcp-bouncer/
├── .env
├── requirements.txt
├── mcp_servers/
├── bouncer/
└── envoy/           ← Phase 4, just added
```

### 3. Build and run Envoy

From inside the `mcp-bouncer/` folder:

```bash
docker build -t mcp-bouncer-envoy ./envoy
docker run --rm -p 8080:8080 -p 9901:9901 mcp-bouncer-envoy
```

You should see a wall of Envoy startup logs ending with something like:

```
[info] starting main dispatch loop
```

Leave this terminal running. Envoy is now listening on port 8080.

### 4. Verify it works

In a new terminal:

```bash
# Health check passes through (no JWT required)
curl http://localhost:8080/health

# Metrics passes through too
curl http://localhost:8080/metrics

# Tool call WITHOUT a JWT — should be rejected by Envoy
curl -X POST http://localhost:8080/proxy/tool \
  -H "Content-Type: application/json" \
  -d '{"tool":"dev::list_documents","params":{}}'

# Expected: HTTP 401 — Jwt is missing
```

To test with a real JWT, get a token first using your ARIA / FINN / REX credentials:

```bash
TOKEN=$(curl -s -X POST https://dev-7n4as8vr57aedowz.us.auth0.com/oauth/token \
  -H "Content-Type: application/json" \
  -d '{
    "client_id": "<YOUR_CLIENT_ID>",
    "client_secret": "<YOUR_CLIENT_SECRET>",
    "audience": "https://mcp-bouncer.api",
    "grant_type": "client_credentials"
  }' | python -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

curl -X POST http://localhost:8080/proxy/tool \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"tool":"dev::list_documents","params":{}}'
```

If the JWT is valid, Envoy forwards to Bouncer, which forwards to dev_server, and you get back the document list.

## What changed

Before Phase 4: agents call Bouncer directly on `:8765`.
After Phase 4: agents call Envoy on `:8080` and Envoy forwards to Bouncer on `:8765`.

`host.docker.internal` is how the Envoy container reaches the Bouncer running on your Mac.

## Next

Phase 5 — Attack scripts. The 4 attacks, each with `run_without_bouncer()` and `run_with_bouncer()`.
