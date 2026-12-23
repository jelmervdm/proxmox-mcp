"""Proxmox MCP Server — exposes Proxmox VE management as MCP tools."""

from __future__ import annotations

import logging
import os
import threading
from typing import Annotated, Any

from pydantic import Field
from mcp.server.mcpserver import Context, MCPServer
from mcp.types import ToolAnnotations

from proxmox_mcp.tools import (
    access,
    backup,
    cluster,
    firewall,
    ha,
    lxc,
    nodes,
    pools,
    qemu,
    sdn,
    storage,
)
from proxmox_mcp.client import api_request, format_response

logger = logging.getLogger(__name__)

mcp = MCPServer(
    "Proxmox MCP Server",
    instructions="Manage Proxmox VE clusters, nodes, VMs, containers, storage, networking, and more.",
)

# Register all domain-specific tool modules
access.register(mcp)
backup.register(mcp)
cluster.register(mcp)
firewall.register(mcp)
ha.register(mcp)
lxc.register(mcp)
nodes.register(mcp)
pools.register(mcp)
qemu.register(mcp)
sdn.register(mcp)
storage.register(mcp)


# ── Generic escape-hatch tool ────────────────────────────────────────


@mcp.tool(annotations=ToolAnnotations(destructive_hint=True, read_only_hint=False, idempotent_hint=False))
def proxmox_api_raw(
    method: Annotated[str, Field(description="HTTP method: 'get', 'post', 'put', or 'delete'.")],
    path: Annotated[str, Field(description="API path (e.g. '/nodes/pve1/qemu/100/status/current').")],
    params: Annotated[str, Field(description="JSON string of parameters (e.g. '{\"memory\": 4096}').")] = "{}",
) -> str:
    """Make an arbitrary Proxmox API call for any endpoint not covered by specific tools.

    Use when performing raw Proxmox VE API queries or operations not available in high-level tools.

    Args:
        method: HTTP method: 'get', 'post', 'put', 'delete'.
        path: API path (e.g. '/nodes/pve1/qemu/100/status/current').
        params: JSON string of parameters (e.g. '{"memory": 4096}').
    """
    import json as _json

    if _env_flag("PROXMOX_DISABLE_RAW_API"):
        return "Raw Proxmox API access is disabled by PROXMOX_DISABLE_RAW_API."

    parsed: dict = {}
    if params and params != "{}":
        parsed = _json.loads(params)
    return format_response(api_request(method, path, **parsed))


# ── Semantic tool routing ────────────────────────────────────────────

# Core operational tools exposed directly alongside the router in routed mode
_DEFAULT_CORE_VISIBLE = {
    "route_tools",
    "call_routed_tool",
    "proxmox_api_raw",
    "get_cluster_status",
    "list_nodes",
    "get_node_status",
    "list_vms",
    "get_vm_status",
    "update_vm_config",
    "start_vm",
    "stop_vm",
    "shutdown_vm",
    "reboot_vm",
    "list_node_tasks",
    "get_task_status",
    "stop_task",
    "list_replication_jobs",
    "get_replication_job",
    "update_replication_job",
}
_active_tools: dict[str, Any] = {}  # name → Tool object
_active_tools_lock = threading.Lock()
_router_indexed = False


def _env_flag(name: str, default: str = "") -> bool:
    return os.environ.get(name, default).lower() in ("true", "1", "yes")


def _router_top_k() -> int:
    raw_value = os.environ.get("ROUTER_TOP_K", "10")
    try:
        return max(1, int(raw_value))
    except ValueError:
        logger.warning("Invalid ROUTER_TOP_K=%r; using 10", raw_value)
        return 10


def _get_always_visible_tools() -> set[str]:
    """Return set of tools visible in routed mode, configurable via ALWAYS_VISIBLE_TOOLS."""
    env_tools = os.environ.get("ALWAYS_VISIBLE_TOOLS")
    if env_tools:
        custom = {t.strip() for t in env_tools.split(",") if t.strip()}
        return custom | {"route_tools", "call_routed_tool", "proxmox_api_raw"}
    return _DEFAULT_CORE_VISIBLE


def _is_routed_mode() -> bool:
    return _env_flag("TOOL_ROUTING")


def _all_tools() -> list[Any]:
    """Return every registered tool (bypasses filtering)."""
    tm = mcp._tool_manager  # type: ignore[attr-defined]
    return list(tm._tools.values())  # type: ignore[attr-defined]


def _ensure_router_indexed() -> None:
    """Lazily initialise the router and build the embedding index."""
    global _router_indexed
    if _router_indexed:
        return

    try:
        from proxmox_mcp.router import get_router
    except ImportError as exc:
        logger.warning("Tool routing unavailable: %s", exc)
        return

    router = get_router()
    if router is None:
        return

    all_tools = _all_tools()
    tool_pairs = [(t.name, (t.description or t.name)[:200]) for t in all_tools]
    router.index(tool_pairs)
    _router_indexed = True


def _filtered_list_tools() -> list[Any]:
    """Return only the always-visible tools (static or configured)."""
    tm = mcp._tool_manager  # type: ignore[attr-defined]
    visible = _get_always_visible_tools()
    return [t for t in tm._tools.values() if t.name in visible]  # type: ignore[attr-defined]


def _tool_summary(tool: Any) -> str:
    """Compact one-line summary: name(params) — description."""
    params = tool.parameters or {}
    props = params.get("properties", {})
    required = set(params.get("required", []))
    parts = []
    for pname, pinfo in props.items():
        if pname == "ctx":
            continue
        typ = pinfo.get("type", "any")
        suffix = "" if pname in required else "?"
        parts.append(f"{pname}: {typ}{suffix}")
    sig = ", ".join(parts)
    desc = (tool.description or "").split("\n")[0][:120]
    return f"{tool.name}({sig}) — {desc}"


def route_tools(
    query: Annotated[
        str,
        Field(description="Natural-language description of what you want to do (e.g. 'list all VMs on a node')."),
    ],
) -> str:
    """Find tools relevant to your task. Call this FIRST, then use call_routed_tool to invoke them.

    Returns a list of matching tool names with their parameters. Pass the
    exact tool name and a JSON arguments object to call_routed_tool.

    Args:
        query: Natural-language description of what you want to do (e.g. "list all VMs on a node").
    """
    global _active_tools

    if not _is_routed_mode():
        return "Tool routing is not enabled. All tools are already visible."

    _ensure_router_indexed()

    try:
        from proxmox_mcp.router import get_router, get_router_error
    except ImportError as exc:
        return f"Router failed to initialise. Install proxmox-mcp-server[router] to use TOOL_ROUTING. ({exc})"

    router = get_router()
    if router is None:
        detail = get_router_error()
        if detail:
            return f"Router failed to initialise. Install proxmox-mcp-server[router] to use TOOL_ROUTING. ({detail})"
        return "Router failed to initialise."

    results = router.search(query, top_k=_router_top_k())

    # Build name → tool mapping for the activated set
    tm = mcp._tool_manager  # type: ignore[attr-defined]
    active_tools = {
        name: tm._tools[name]  # type: ignore[attr-defined]
        for name in results
        if name in tm._tools  # type: ignore[attr-defined]
    }
    with _active_tools_lock:
        _active_tools = active_tools

    logger.info("route_tools(%r) → %d tools activated", query, len(active_tools))

    lines = [f"Found {len(active_tools)} tools. Use call_routed_tool(name, arguments) to invoke one:\n"]
    for tool in active_tools.values():
        lines.append(f"  {_tool_summary(tool)}")
    return "\n".join(lines)


async def call_routed_tool(
    name: Annotated[str, Field(description="Exact tool name returned by route_tools (e.g. 'list_vms').")],
    arguments: Annotated[
        str, Field(description="JSON object string of arguments (e.g. '{\"node\": \"proxmox1\"}').")
    ] = "{}",
    ctx: Context | None = None,
) -> str:
    """Invoke a tool returned by route_tools.

    Args:
        name: Exact tool name from route_tools output (e.g. "list_vms").
        arguments: JSON object of arguments (e.g. '{"node": "proxmox1"}').
    """
    import json as _json

    if not _is_routed_mode():
        return "Tool routing is not enabled."

    visible = _get_always_visible_tools()
    if name in visible:
        return f"Cannot call '{name}' through this tool. Call it directly."

    with _active_tools_lock:
        is_active = name in _active_tools

    if not is_active:
        return f"Tool '{name}' is not active. Call route_tools first to find available tools."

    try:
        parsed = _json.loads(arguments) if arguments and arguments != "{}" else {}
    except _json.JSONDecodeError as e:
        return f"Invalid JSON arguments: {e}"

    result = await mcp.call_tool(name, parsed, context=ctx)
    if hasattr(result, "content"):
        texts = [c.text for c in result.content if hasattr(c, "text")]
        if texts:
            return "\n".join(texts)

    return str(result)


def _install_routing_hooks() -> None:
    """Patch MCPServer's tool manager so core/visible tools are listed in routed mode."""
    if not _is_routed_mode():
        logger.info("Tool routing disabled — all %d tools visible", len(mcp._tool_manager._tools))  # type: ignore[attr-defined]
        return

    visible_count = len(_get_always_visible_tools())
    logger.info("Tool routing enabled — %d core tools visible", visible_count)
    mcp.tool(annotations=ToolAnnotations(read_only_hint=True))(route_tools)
    mcp.tool(annotations=ToolAnnotations(read_only_hint=False))(call_routed_tool)
    tm = mcp._tool_manager  # type: ignore[attr-defined]
    tm.list_tools = _filtered_list_tools  # type: ignore[method-assign]


# ── Entrypoint ───────────────────────────────────────────────────────


def main() -> None:
    """Run the MCP server (stdio transport)."""
    logging.basicConfig(level=logging.INFO)
    _install_routing_hooks()
    logger.info(
        "Starting Proxmox MCP server host=%s auth=%s routing=%s read_only=%s raw_api=%s tools=%d",
        os.environ.get("PROXMOX_HOST", "<unset>"),
        "token" if os.environ.get("PROXMOX_TOKEN_NAME") and os.environ.get("PROXMOX_TOKEN_VALUE") else "password" if os.environ.get("PROXMOX_PASSWORD") else "unset",
        _is_routed_mode(),
        _env_flag("PROXMOX_READ_ONLY"),
        "disabled" if _env_flag("PROXMOX_DISABLE_RAW_API") else "enabled",
        len(mcp._tool_manager._tools),  # type: ignore[attr-defined]
    )
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
