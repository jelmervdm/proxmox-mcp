# Release v1.0.13: Multi-Arch Images, Security Hardening & Upstream Alignment

## Summary
Version 1.0.13 introduces native multi-architecture (`linux/amd64` and `linux/arm64`) container builds and ports security, semantic router, Docker, testing, and CI hardening improvements from upstream.

## Highlights

### 1. Multi-Arch Container Support (`amd64` & `arm64`)
- Container images are now built natively on `ubuntu-latest` (`linux/amd64`) and `ubuntu-24.04-arm` (`linux/arm64`) and merged into a single multi-arch manifest list on GHCR.
- Added `.dockerignore` and `apt-get upgrade -y` in `Dockerfile` for leaner contexts and patched base runtime packages.

### 2. Client Security Hardening (`PROXMOX_READ_ONLY` & Method Allowlist)
- `api_request()` now strictly validates the HTTP method against `{"get", "post", "put", "delete"}` instead of dispatching arbitrary attributes.
- Added `PROXMOX_READ_ONLY=true` to globally block all write (`POST`/`PUT`/`DELETE`) operations across every tool and `proxmox_api_raw`.
- Added startup configuration logging in `server.py` (host, auth mode, routing, read-only, raw API, and tool count).

### 3. Semantic Router Improvements
- L2-normalized embeddings in `ToolRouter` for proper cosine similarity scoring.
- Moved `numpy` import inside `ToolRouter.__init__` and added graceful `ImportError` handling (`get_router_error()`) when `[router]` extras are not installed.
- Added configurable `ROUTER_TOP_K` (default `10`) and thread-safe locking around active routed tools.

### 4. Tool Metadata, Tests & CI Hardening
- Removed semicolons from tool descriptions and Pydantic field metadata across `qemu.py`, `lxc.py`, `backup.py`, and `storage.py`.
- Expanded regression test coverage for client method validation, read-only mode, `path`/`method` parameter forwarding, `vm_agent_exec` edge cases, and router configuration.
- Fixed `dependabot-auto-merge.yml` to verify PR author and wait for required checks, hardened `lint.yml`, `test.yml`, and `security.yml`, synced `requirements.txt` with `pyproject.toml`, and added CodeQL and OSV-Scanner workflows.

## Docker Container
Built automatically by GitHub Actions (multi-arch `linux/amd64` + `linux/arm64`):
- `ghcr.io/jelmervdm/proxmox-mcp:v1.0.13`
- `ghcr.io/jelmervdm/proxmox-mcp:latest`
