# Release v1.0.14: Dependency Security & OSV-Scanner Compliance

## Summary
Version 1.0.14 removes the stale `uv.lock` file and raises minimum dependency version floors across `pyproject.toml`, `requirements.txt`, and `requirements-dev.txt` to resolve all OSV-Scanner vulnerability findings.

## Highlights
- **Removed Stale Lockfile**: Removed outdated `uv.lock` (last updated at `v1.0.7`) and added `uv.lock` to `.gitignore`.
- **Hardened Runtime Dependency Floors**: Raised minimum constraints to `certifi>=2026.10.18`, `idna>=3.15`, `mcp[cli]>=1.30.0,<2.0.0`, and `urllib3>=2.8.0`.
- **Hardened Dev Dependency Floors**: Raised minimum constraints to `black>=26.10.1`, `filelock>=4.3.0`, and `virtualenv>=21.14.10`.
- **Verified Clean Scans**: Confirmed OSV-Scanner, CodeQL, pip-audit, and Semgrep workflows pass cleanly on `main`.

## Docker Container
Built automatically by GitHub Actions (multi-arch `linux/amd64` + `linux/arm64`):
- `ghcr.io/jelmervdm/proxmox-mcp:v1.0.14`
- `ghcr.io/jelmervdm/proxmox-mcp:latest`
