"""MCP protocol conformance and schema hygiene tests for proxmox-mcp."""

import json

import anyio
import pytest
from mcp.client.session import ClientSession
from mcp.shared.memory import create_client_server_memory_streams

from proxmox_mcp.server import mcp

# Generous regression ceiling for serialized tools/list JSON (297 tools, currently ~250 KB)
MAX_SCHEMA_BYTES = 350_000
FORBIDDEN_INTERNAL_PARAMS = {"client", "ctx", "context"}


async def _wire_conformance_session():
    async with create_client_server_memory_streams() as (client_streams, server_streams):
        client_read, client_write = client_streams
        server_read, server_write = server_streams
        async with anyio.create_task_group() as tg:
            tg.start_soon(
                mcp._lowlevel_server.run,
                server_read,
                server_write,
                mcp._lowlevel_server.create_initialization_options(),
            )
            async with ClientSession(client_read, client_write) as session:
                init_res = await session.initialize()
                tools_res = await session.list_tools()
                unknown_res = await session.call_tool("__nonexistent_tool__", {})
            tg.cancel_scope.cancel()
    return init_res, tools_res.tools, unknown_res


@pytest.mark.asyncio
async def test_mcp_wire_protocol_conformance():
    """Verify JSON-RPC initialize, tools/list, and tools/call error semantics over wire."""
    init_res, tools, unknown_res = await _wire_conformance_session()

    assert init_res.server_info.name == "Proxmox MCP Server"
    assert init_res.protocol_version
    assert len(tools) == 297
    assert unknown_res.is_error is True


@pytest.mark.asyncio
async def test_tool_schema_hygiene_and_token_budget():
    """Verify strict schema hygiene, zero leaked internal params, and token budget."""
    tools = await mcp.list_tools()
    names = [t.name for t in tools]
    assert len(names) == len(set(names)), "Duplicate tool names detected"

    serialized = [t.model_dump(by_alias=True, exclude_none=True) for t in tools]
    total_bytes = sum(len(json.dumps(item)) for item in serialized)
    assert total_bytes <= MAX_SCHEMA_BYTES, (
        f"Serialized tools/list schema size ({total_bytes:,} bytes) exceeds budget "
        f"({MAX_SCHEMA_BYTES:,} bytes)"
    )

    for item in serialized:
        name = item["name"]
        assert item.get("description") and len(item["description"].strip()) >= 15, (
            f"Tool '{name}' has missing or overly short description"
        )
        schema = item.get("inputSchema", {})
        assert schema.get("type") == "object", f"Tool '{name}' inputSchema must be object"

        props = schema.get("properties", {})
        leaked = FORBIDDEN_INTERNAL_PARAMS.intersection(props)
        assert not leaked, f"Tool '{name}' leaked internal parameters: {sorted(leaked)}"

        for param_name, param_info in props.items():
            assert param_info.get("description"), (
                f"Tool '{name}' parameter '{param_name}' is missing a description"
            )

        annotations = item.get("annotations")
        assert annotations, f"Tool '{name}' is missing ToolAnnotations"
        assert (
            "readOnlyHint" in annotations or "destructiveHint" in annotations
        ), f"Tool '{name}' annotations must specify readOnlyHint or destructiveHint"
