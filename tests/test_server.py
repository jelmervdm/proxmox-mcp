"""Tests for the MCP server entry point and tool registration."""

from unittest.mock import patch


class TestServerImport:
    def test_mcp_server_loads(self):
        """Server module should import and create the MCPServer instance."""
        from proxmox_mcp.server import mcp

        assert mcp is not None
        assert mcp.name == "Proxmox MCP Server"

    async def test_all_tools_registered(self):
        """All 297 tools should be registered without duplicates."""
        from proxmox_mcp.server import mcp

        tools = await mcp.list_tools()
        assert len(tools) == 297

        raw_tool = next(t for t in tools if t.name == "proxmox_api_raw")
        assert raw_tool.annotations is not None
        wire = raw_tool.annotations.model_dump(by_alias=True, exclude_none=True)
        assert wire["destructiveHint"] is True

    async def test_no_duplicate_tool_names(self):
        """Tool names should be unique."""
        from proxmox_mcp.server import mcp

        tools = await mcp.list_tools()
        names = [t.name for t in tools]
        assert len(names) == len(set(names)), f"Duplicate tools found: {[n for n in names if names.count(n) > 1]}"


class TestToolModuleRegistration:
    """Verify each tool module's register() function runs without error."""

    def _count_tools_from_module(self, module_name: str) -> int:
        """Count @mcp.tool() decorators by importing and registering a single module."""
        import asyncio
        from mcp.server.mcpserver import MCPServer

        test_mcp = MCPServer("test")
        mod = __import__(f"proxmox_mcp.tools.{module_name}", fromlist=["register"])
        mod.register(test_mcp)
        return len(asyncio.run(test_mcp.list_tools()))

    def test_nodes_module(self):
        assert self._count_tools_from_module("nodes") == 36

    def test_qemu_module(self):
        assert self._count_tools_from_module("qemu") == 40

    def test_lxc_module(self):
        assert self._count_tools_from_module("lxc") == 25

    def test_storage_module(self):
        assert self._count_tools_from_module("storage") == 31

    def test_cluster_module(self):
        assert self._count_tools_from_module("cluster") == 49

    def test_access_module(self):
        assert self._count_tools_from_module("access") == 27

    def test_backup_module(self):
        assert self._count_tools_from_module("backup") == 11

    def test_firewall_module(self):
        assert self._count_tools_from_module("firewall") == 32

    def test_ha_module(self):
        assert self._count_tools_from_module("ha") == 14

    def test_sdn_module(self):
        assert self._count_tools_from_module("sdn") == 17

    def test_pools_module(self):
        assert self._count_tools_from_module("pools") == 14


class TestMainEntryPoint:
    def test_main_calls_mcp_run(self):
        from proxmox_mcp.server import mcp

        with patch.object(mcp, "run") as mock_run:
            from proxmox_mcp.server import main

            main()
            mock_run.assert_called_once_with(transport="stdio")


class TestToolRoutingConfig:
    """Test tool routing mode environment variable parsing."""

    def test_is_routed_mode_enabled_values(self):
        from proxmox_mcp.server import _is_routed_mode
        import os

        for val in ["true", "True", "TRUE", "1", "yes", "YES"]:
            with patch.dict(os.environ, {"TOOL_ROUTING": val}):
                assert _is_routed_mode() is True

    def test_is_routed_mode_disabled_values(self):
        from proxmox_mcp.server import _is_routed_mode
        import os

        for val in ["false", "False", "FALSE", "0", "no", "NO", ""]:
            with patch.dict(os.environ, {"TOOL_ROUTING": val}):
                assert _is_routed_mode() is False

    def test_is_routed_mode_unset(self):
        from proxmox_mcp.server import _is_routed_mode
        import os

        with patch.dict(os.environ, {}, clear=True):
            assert _is_routed_mode() is False

    def test_always_visible_tools_default(self):
        from proxmox_mcp.server import _get_always_visible_tools, _DEFAULT_CORE_VISIBLE
        import os

        with patch.dict(os.environ, {}, clear=True):
            assert _get_always_visible_tools() == _DEFAULT_CORE_VISIBLE

    def test_always_visible_tools_custom(self):
        from proxmox_mcp.server import _get_always_visible_tools
        import os

        with patch.dict(os.environ, {"ALWAYS_VISIBLE_TOOLS": "get_version,list_pools"}):
            tools = _get_always_visible_tools()
            assert "get_version" in tools
            assert "list_pools" in tools
            assert "route_tools" in tools
            assert "call_routed_tool" in tools
            assert "proxmox_api_raw" in tools

    def test_router_top_k_parsing(self):
        from proxmox_mcp.server import _router_top_k
        import os

        with patch.dict(os.environ, {}, clear=True):
            assert _router_top_k() == 10
        with patch.dict(os.environ, {"ROUTER_TOP_K": "25"}):
            assert _router_top_k() == 25
        with patch.dict(os.environ, {"ROUTER_TOP_K": "0"}):
            assert _router_top_k() == 1
        with patch.dict(os.environ, {"ROUTER_TOP_K": "not-a-number"}):
            assert _router_top_k() == 10

    def test_router_missing_dependency_handled_gracefully(self):
        import os
        import proxmox_mcp.router as router_mod

        old_router = router_mod._router
        old_error = router_mod._router_error
        try:
            router_mod._router = None
            router_mod._router_error = None
            with patch.dict(os.environ, {"TOOL_ROUTING": "true"}):
                with patch.object(router_mod, "ToolRouter", side_effect=ImportError("No module named 'fastembed'", name="fastembed")):
                    assert router_mod.get_router() is None
                    assert router_mod.get_router_error() == "fastembed is not installed"
        finally:
            router_mod._router = old_router
            router_mod._router_error = old_error


class TestRawApi:
    def test_proxmox_api_raw_disabled_by_env(self):
        from proxmox_mcp.server import proxmox_api_raw
        import os

        with patch.dict(os.environ, {"PROXMOX_DISABLE_RAW_API": "true"}):
            res = proxmox_api_raw("get", "/nodes")
            assert "disabled by PROXMOX_DISABLE_RAW_API" in res

    def test_proxmox_api_raw_forwards_path_and_method_params(self, mock_proxmox_client):
        from proxmox_mcp.server import proxmox_api_raw
        import json

        mock_proxmox_client.access.acl.put.return_value = {"ok": True}
        res = proxmox_api_raw(
            "put",
            "/access/acl",
            json.dumps({"path": "/vms/100", "roles": "PVEAuditor"}),
        )
        mock_proxmox_client.access.acl.put.assert_called_once_with(path="/vms/100", roles="PVEAuditor")
        assert json.loads(res) == {"ok": True}

        mock_proxmox_client.nodes.get.return_value = []
        proxmox_api_raw("get", "/nodes", json.dumps({"method": "custom"}))
        mock_proxmox_client.nodes.get.assert_called_once_with(method="custom")
