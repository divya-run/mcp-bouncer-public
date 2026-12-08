# Phase 5 — Attack Scripts

## Folder structure

Drop the `attacks/` folder into `mcp-bouncer/`:

```
mcp-bouncer/
├── .env
├── mcp_servers/
├── bouncer/
├── envoy/
└── attacks/
    ├── __init__.py
    ├── auth_helper.py
    ├── attack1_prompt_injection.py
    ├── attack2_agentic_rbac.py
    ├── attack3_tool_poisoning.py
    ├── attack4_context_injection.py
    └── run_all.py
```

## Prerequisites — all must be running before you run attacks

| Service | Port | Command |
|---|---|---|
| admin_server | 9001 | `python mcp_servers/admin_server.py` |
| dev_server | 9002 | `python mcp_servers/dev_server.py` |
| email_server | 9003 | `python mcp_servers/email_server.py` |
| context_store | 9004 | `python mcp_servers/context_store.py` |
| Bouncer | 8765 | `python -m bouncer.main` |
| Envoy | 8080 | `docker run --rm -p 8080:8080 -p 9901:9901 mcp-bouncer-envoy` |

## Run individual attacks

```bash
cd mcp-bouncer
source venv/bin/activate

python -m attacks.attack1_prompt_injection
python -m attacks.attack2_agentic_rbac
python -m attacks.attack3_tool_poisoning
python -m attacks.attack4_context_injection
```

## Run all attacks

```bash
python -m attacks.run_all
```

Prints a summary table at the end:

```
Attack 1   without_bouncer   💀 SUCCEEDED
Attack 1   with_bouncer      🛡️  BLOCKED
Attack 2   without_bouncer   💀 SUCCEEDED
Attack 2   with_bouncer      🛡️  BLOCKED
...
```
