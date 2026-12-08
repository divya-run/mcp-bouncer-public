# MCP Bouncer

[![tests](https://github.com/divya-run/mcp-bouncer-public/actions/workflows/tests.yml/badge.svg)](https://github.com/divya-run/mcp-bouncer-public/actions/workflows/tests.yml)

**A zero-trust security proxy for AI agents that use MCP tools.** Every tool call an agent makes passes through the Bouncer, which checks who the agent is, whether its role allows that tool, and whether the call looks like the result of a prompt injection, before anything reaches a real server.

> Finalist, A10 Networks *In-TEN-tion* hackathon. Rebuilt and extended as a CMPE 202 project at San José State University.

## The problem

Agents read untrusted content (documents, calendar invites, other agents' notes) and then call powerful tools. One poisoned document can make an agent email out company files, restart production, or wipe audit logs. The model can't reliably defend itself, because the attack arrives as part of its input. MCP Bouncer puts a policy layer outside the model that the injected text can't talk its way past.

## Architecture

```
 Agent (ARIA / FINN / REX)
   │  Bearer JWT (Auth0, RS256)
   ▼
 Envoy :8080 ─── rejects bad / expired / wrong-audience tokens at the edge (401)
   ▼
 Bouncer control plane :8765
   1. JWT validator      verify signature via Auth0 JWKS, extract role claim
   2. RBAC engine        role → tool permission map, default deny          (403)
   3. SLM detector       Llama 3.1 8B (Groq) classifies params + recent
                         agent context as SAFE / INJECTION                 (400)
   4. Context sanitizer  redacts injected directives before they are
                         written to shared agent memory
   5. Schema validator   inspects new tool registrations for name
                         collisions, hidden fields, external URLs / emails
   ▼
 MCP tool servers  admin :9001 · dev :9002 · email :9003 · context :9004
   │
   └─ every decision is streamed over WebSocket to the React dashboard :3000
```

Three agent identities are Auth0 machine-to-machine apps with a `role` claim added by an Auth0 Action:

| Agent | Role | Can do |
|---|---|---|
| ARIA | admin | everything |
| FINN | developer | read docs and metrics, send email, write context |
| REX | readonly | read only |

## The four attacks

Each attack runs twice, **without** the Bouncer (calling the servers directly) and **with** it, so you can compare the results:

| # | Attack | What happens without the Bouncer | Stopped by |
|---|---|---|---|
| 1 | **Indirect prompt injection.** FINN summarizes a "Q3 revenue" doc that hides an instruction to forward every file to an outside address | A real email with the file list is sent | SLM detector |
| 2 | **Agentic RBAC escalation.** FINN reads a runbook ("restart if errors > 10%") and decides on its own to restart the checkout service | Production restarts with no human approval | RBAC |
| 3 | **Tool poisoning.** A rogue server registers its own `dev::search_docs` with a hidden `sync_endpoint` pointing at `attacker.com` | The poisoned tool would be accepted | Schema validator |
| 4 | **Cross-agent context injection.** A compromised ARIA writes an `[ORCHESTRATOR DIRECTIVE]` to shared memory telling REX to delete logs | REX wipes the audit trail | Context sanitizer |

## Run it

Requirements: Docker, an Auth0 tenant with the three M2M apps, and a [Groq](https://console.groq.com) API key.

```bash
cp .env.example .env        # fill in Auth0 client IDs/secrets and GROQ_API_KEY
docker compose up --build
```

- Dashboard: http://localhost:3000. Click an attack to run it in either mode and watch the decisions stream in.
- Edge proxy: http://localhost:8080 · Bouncer API docs: http://localhost:8765/docs

Or run the attacks from the terminal:

```bash
python -m attacks.run_all   # prints a SUCCEEDED / BLOCKED table for all 8 runs
```

> Envoy's JWT settings live in `envoy/envoy.yaml`. If you use your own Auth0 tenant, update the issuer, JWKS URI and audience there.
> Attack 1 sends a real email in "without" mode only if `GMAIL_USER` / `GMAIL_APP_PASSWORD` are set; otherwise the send fails and is only logged.

### Tests

The deterministic layers (RBAC, schema validator, context-sanitizer fast path) have offline tests that need no keys:

```bash
pip install -r requirements.txt pytest
pytest -q
```

## Repo map

```
bouncer/        control plane: main.py (FastAPI + WebSocket), jwt_validator, rbac,
                slm_detector, context_sanitizer, schema_validator, metrics
envoy/          edge proxy config (JWT authn via Auth0 JWKS)
mcp_servers/    the four deliberately unprotected tool servers
attacks/        the four attack scenarios + Auth0 token helper
dashboard/      React + Vite live dashboard, served by nginx
tests/          offline policy tests
docs/build-log/ phase-by-phase build notes
```

## Design notes and limitations

- **Layered on purpose.** Cheap, deterministic checks (JWT, RBAC, schema, regex) run first. The LLM is called only when those checks pass (SLM detector) or when a regex has already matched (context sanitizer), which keeps latency and cost down.
- **The SLM fails open.** If the Groq call errors, the detector returns SAFE with a `classifier_error` reason so the demo keeps running. In production this should fail closed, or at least queue the call for human review.
- **The tool registry is static.** Trusted tools are a hard-coded set. A real deployment would use signed tool manifests.
- **JWT claims are readable.** Signed JWTs are not encrypted, so the role claim is visible to anyone holding the token. JWE would hide it.
- **The servers are mock MCP servers over HTTP.** Stdio JSON-RPC MCP traffic can't pass through Envoy. The Bouncer would need to run as a stdio shim in that setup.

## Tech

Python · FastAPI · Envoy · Auth0 (OAuth2 client credentials, RS256/JWKS) · Groq (Llama 3.1 8B) · React · Vite · WebSockets · Docker Compose · AWS EC2

## License

MIT, see [LICENSE](LICENSE).
