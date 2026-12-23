# Release v1.0.15: MCP Python SDK 2.x (`MCPServer`) Migration

## Summary
Version 1.0.15 migrates `proxmox-mcp` to the `mcp` Python SDK 2.x (`MCPServer`, replacing the removed `mcp.server.fastmcp.FastMCP` module) while carrying forward the `v1.0.14` dependency security and OSV-Scanner compliance improvements.

## Highlights

### MCP Python SDK 2.x Migration
- **Migrated `FastMCP` → `MCPServer`**: Replaced `mcp.server.fastmcp.FastMCP` with `mcp.server.mcpserver.MCPServer` (and `Context`) across `server.py`, all 11 domain tool modules, and tests.
- **Canonical v2 `ToolAnnotations`**: Updated `ToolAnnotations` across all 297 tools to `mcp` 2.x snake_case keyword arguments (`read_only_hint`, `destructive_hint`, `idempotent_hint`) and added annotations to `route_tools` and `call_routed_tool`.
- **Public `MCPServer` APIs**: Updated `call_routed_tool`, `scripts/check_tdqs.py`, and `tests/test_server.py` to use `mcp.list_tools()` and `mcp.call_tool()`.
- **Updated SDK Constraint**: Bumped `mcp[cli]` to `>=2.0.0,<3.0.0` in `pyproject.toml` and `requirements.txt`.

### Carried Forward from v1.0.14 (Dependency Security & OSV-Scanner Compliance)
- **Removed Stale Lockfile**: Removed outdated `uv.lock` (last updated at `v1.0.7`) and added `uv.lock` to `.gitignore`.
- **Hardened Runtime Dependency Floors**: Raised minimum constraints to `certifi>=2026.10.18`, `idna>=3.15`, and `urllib3>=2.8.0`.
- **Hardened Dev Dependency Floors**: Raised minimum constraints to `black>=26.10.1`, `filelock>=4.3.0`, and `virtualenv>=21.14.10`.
- **Verified Clean Scans**: Confirmed OSV-Scanner, CodeQL, pip-audit, and Semgrep workflows pass cleanly on `main`.

## Docker Container
Built automatically by GitHub Actions (multi-arch `linux/amd64` + `linux/arm64`):
- `ghcr.io/jelmervdm/proxmox-mcp:v1.0.15`
- `ghcr.io/jelmervdm/proxmox-mcp:latest`
