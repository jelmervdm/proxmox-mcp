# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/) and this project adheres to [Semantic Versioning](https://semver.org/).

## [1.0.15] - 2026-12-22

### Changed
- **Breaking (`mcp` 2.x SDK Migration)**: Migrated from `mcp.server.fastmcp.FastMCP` to `mcp.server.mcpserver.MCPServer` (and `Context`) across `server.py`, all 11 domain tool modules, and tests.
- Updated `ToolAnnotations` across all tools to `mcp` 2.x snake_case keyword arguments (`read_only_hint`, `destructive_hint`, `idempotent_hint`) and annotated `route_tools` and `call_routed_tool`.
- Updated `call_routed_tool`, `scripts/check_tdqs.py`, and `tests/test_server.py` to use public `MCPServer` APIs (`list_tools`, `call_tool`).
- Bumped `mcp[cli]` dependency constraint to `>=2.0.0,<3.0.0` in `pyproject.toml` and `requirements.txt`.

## [1.0.14] - 2026-12-22

### Fixed
- **Dependency Security & OSV-Scanner Compliance**: Removed stale `uv.lock` (added to `.gitignore`) and raised minimum version floors across `pyproject.toml`, `requirements.txt`, and `requirements-dev.txt` (`certifi>=2026.10.18`, `idna>=3.15`, `mcp[cli]>=1.30.0,<2.0.0`, `urllib3>=2.8.0`, `black>=26.10.1`, `filelock>=4.3.0`, `virtualenv>=21.14.10`) to resolve all OSV-Scanner vulnerability findings.

## [1.0.13] - 2026-12-22

### Added
- **Multi-Arch Container Images**: Built and published `linux/amd64` and `linux/arm64` Docker images via native GitHub Actions runners (`ubuntu-latest` and `ubuntu-24.04-arm`).
- **Read-Only Mode & Method Allowlist**: Added `PROXMOX_READ_ONLY=true` to block all non-`GET` Proxmox API requests at the client layer, and restricted `api_request()` to `get`/`post`/`put`/`delete` methods.
- **Router Configuration & Startup Logging**: Added configurable `ROUTER_TOP_K` (default `10`), thread-safe active tool tracking, and startup configuration summary logging in `server.py`.
- **Docker & Security Hygiene**: Added `.dockerignore`, CodeQL (`codeql.yml`), OSV-Scanner (`osv-scanner-scheduled.yml`), and `dev` optional dependencies in `pyproject.toml`.

### Fixed
- **Semantic Router Hardening**: L2-normalized tool and query embeddings for true cosine similarity, deferred `numpy` import inside `ToolRouter`, and added graceful `ImportError` handling (`get_router_error()`).
- **Container Runtime Security Updates**: Added `apt-get upgrade -y` to `Dockerfile` to pick up Debian OS security patches on image rebuilds.
- **Tool Description Compatibility**: Removed remaining semicolons from tool descriptions and field metadata in `qemu.py`, `lxc.py`, `backup.py`, and `storage.py`.
- **CI Workflow Hardening**: Fixed `dependabot-auto-merge.yml` to check pull request author and wait for required checks, hardened `lint.yml`/`test.yml`/`security.yml` permissions and timeouts, and aligned `requirements.txt` with `pyproject.toml`.

## [1.0.12] - 2026-11-07

### Fixed
- **CI Release Permissions**: Updated `.github/workflows/docker-publish.yml` permissions to `contents: write`. Resolves HTTP 403 Forbidden (`Resource not accessible by integration`) during automatic GitHub release creation via `softprops/action-gh-release@v2`.

## [1.0.11] - 2026-11-07

### Fixed
- **API Parameter Collisions**: Converted `method` and `path` parameters in `api_request` to positional-only (`method: str, path: str, /`). Resolves fatal `TypeError` collisions when forwarding API query parameters named `path` or `method` in tools such as `update_acl`, `get_permissions`, `create_storage`, and `proxmox_api_raw`.
- **QEMU Guest Agent Argv Splitting**: Updated `vm_agent_exec` to accept `command: str | list[str]`. String commands are automatically split using POSIX shell rules (`shlex.split`), satisfying Proxmox QEMU Guest Agent array expectations while preserving list pass-through for Windows paths with backslashes.
- **Cluster Tasks Client-Side Limit**: Updated `get_cluster_tasks` to slice results client-side (`tasks[:limit]`) since the Proxmox VE `/cluster/tasks` endpoint does not accept an API query `limit` parameter.

### Added
- **Raw API Lockdown Toggle**: Added support for `PROXMOX_DISABLE_RAW_API=true` environment variable to disable the `proxmox_api_raw` escape hatch in restricted environments.

## [1.0.10] - 2026-11-07

### Fixed
- **ContextForge Gateway Secret and Credential Auto-Generation**: Extended `entrypoint.sh` fallback to cover all unconditional secrets and feature-gated credentials validated by `mcpgateway.config` (`AUTH_ENCRYPTION_SECRET`, `PLATFORM_ADMIN_PASSWORD`, `DEFAULT_USER_PASSWORD`, `BASIC_AUTH_PASSWORD` alongside `JWT_SECRET_KEY`). Resolves subsequent `mcpgateway.config.SecurityConfigurationError: auth_encryption_secret: unset placeholder (__REPLACE_ME__) rejected` and password length errors.

## [1.0.9] - 2026-11-06

### Fixed
- **ContextForge Gateway JWT Secret Validation**: Added automatic fallback in `entrypoint.sh` to generate a 256-bit cryptographically secure key (`secrets.token_hex(32)`) when `JWT_SECRET_KEY` is not provided or set to `__REPLACE_ME__`. Resolves startup failure (`mcpgateway.config.SecurityConfigurationError: jwt_secret_key: unset placeholder (__REPLACE_ME__) rejected`) from strict secret enforcement in newer `mcp-contextforge-gateway` releases.
- **Gateway Configuration**: Added `JWT_SECRET_KEY` pass-through in `docker-compose.yml` and documented usage in `.env.example`.

## [1.0.8] - 2026-11-06

### Added
- **Node Power Lifecycle**: Added `reboot_node` and `shutdown_node` tools in `nodes.py` (`POST /nodes/{node}/status` with `command: reboot|shutdown`).
- **Storage Replication CRUD**: Added `update_replication_job` (`PUT /cluster/replication/{id}`), `get_replication_log` (`GET /cluster/replication/{id}/log`), and `get_replication_status` (`GET /cluster/replication/{id}/status`) in `cluster.py`.
- **ZFS & Disk Management**: Added `destroy_zfs_pool` (`DELETE /nodes/{node}/disks/zfs/{name}`), `zfs_scrub` (`POST /nodes/{node}/disks/zfs/{name}`), `delete_lvm`, `delete_lvmthin`, and `delete_directory_storage` in `storage.py`.
- **QEMU Unlink**: Added `unlink_vm_disk` (`PUT /nodes/{node}/qemu/{vmid}/unlink`) to safely detach virtual disk images without volume deletion in `qemu.py`.
- **Dynamic Config & Extra Options**: Added `extra_config` parameter to `update_vm_config` and `update_container_config` allowing dynamic key-value / JSON updates for virtual disks, I/O limits (`mbps_wr`, `iops_wr`), secondary network interfaces (`net1`, `net2`), and mount points (`mp0`).
- **VM Recovery & Lifecycle Enhancements**: Added `overrule_shutdown` flag to `stop_vm` and `start` flag to `rollback_vm_snapshot`.
- **Router Ergonomics**: Supported exposing a curated set of 19 core operational tools directly alongside the router in routed mode, configurable via `ALWAYS_VISIBLE_TOOLS`.

## [1.0.4] - 2026-07-27

### Refactored
- **Tool Definition Quality Score (TDQS) Optimization**: Achieved **Tier A+ (5.00 / 5.0)** across all 285 registered tool definitions in 11 modules (`access`, `backup`, `cluster`, `firewall`, `ha`, `lxc`, `nodes`, `pools`, `qemu`, `sdn`, `storage`).
- **Behavioral Metadata**: Added FastMCP `ToolAnnotations` (`readOnlyHint`, `destructiveHint`, `idempotentHint`) to all `@mcp.tool()` decorators for enhanced safety awareness in AI client environments.
- **Schema Parameter Documentation**: Upgraded 100% of function parameters to Pydantic `Annotated[T, Field(description=...)]` types to guarantee comprehensive metadata generation.
- **Operational Guidelines**: Standardized tool docstrings with explicit "Use when..." context to improve LLM tool selection and prevent ambiguity.

## [1.0.3] - 2026-07-26

### Fixed
- Redirected container entrypoint `echo` startup messages to `stderr` (`>&2`). Prevents non-JSON-RPC output on `stdout` which caused stdio MCP clients (such as Antigravity) to fail initialization with `invalid character 'S' looking for beginning of value`.

## [1.0.2] - 2026-07-24

### Added
- Integrated ContextForge Gateway natively into the Docker image.
- Added `ENABLE_CONTEXTFORGE_GATEWAY` environment variable to conditionally run the gateway.
- Made the Gateway port configurable via `GATEWAY_PORT` (defaults to 8000).

## [1.0.1] - 2026-07-24

### Fixed
- Fixed an import error in IBM ContextForge by removing a semicolon from the `create_vm` tool docstring.
- Added GitHub Actions workflow to publish the Docker image to GitHub Container Registry (GHCR).

## [0.1.0] - 2026-03-23

### Added

- Initial release with 286 MCP tools covering the full Proxmox VE API
- Node management (status, config, networking, services, tasks, disks, hardware)
- QEMU VM lifecycle (create, clone, migrate, snapshots, cloud-init, QEMU agent)
- LXC container management (create, clone, migrate, snapshots, templates)
- Storage management (datacenter config, volumes, LVM/ZFS/directory)
- Cluster operations (status, config, Ceph, replication, metrics, notifications)
- Access control (users, groups, roles, ACL, API tokens, auth domains)
- Backup management (vzdump, scheduled jobs, file restore)
- Firewall rules (cluster, node, VM, and container level)
- High Availability (resources, groups, migration)
- SDN (VNets, zones, controllers, IPAM)
- Resource pools and ACME certificate management
- Generic `proxmox_api_raw` escape-hatch tool for arbitrary API calls
- Docker support with docker-compose
- API token and password authentication
