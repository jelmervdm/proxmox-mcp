"""Offline semantic router Recall@K evaluation for proxmox-mcp."""

import os

import pytest

from proxmox_mcp.server import mcp

GOLDEN_QUERIES = [
    ("list all nodes in the Proxmox cluster", "list_nodes"),
    ("get CPU and memory status of a Proxmox node", "get_node_status"),
    ("list all QEMU virtual machines on a node", "list_vms"),
    ("start a stopped virtual machine", "start_vm"),
    ("stop a running virtual machine", "stop_vm"),
    ("clone an existing virtual machine", "clone_vm"),
    ("take a snapshot of a virtual machine", "create_vm_snapshot"),
    ("execute a shell command inside a VM using QEMU guest agent", "vm_agent_exec"),
    ("list all LXC containers on a node", "list_containers"),
    ("list configured storage pools across the cluster", "list_storage"),
    ("check Proxmox cluster quorum and health status", "get_cluster_status"),
    ("list cluster-level firewall rules", "list_cluster_firewall_rules"),
    ("list high availability HA managed resources", "list_ha_resources"),
    ("list resource pools", "list_pools"),
    ("list Proxmox access control users", "list_users"),
    ("update ACL permissions on a VM or path", "update_acl"),
    ("list software-defined networking SDN VNets", "list_sdn_vnets"),
    ("list storage replication jobs", "list_replication_jobs"),
]

TOP_K = 10
MIN_RECALL = 0.85


@pytest.mark.asyncio
async def test_router_recall_at_k():
    """Verify semantic tool routing surfaces expected tools within top-K across 297 tools."""
    pytest.importorskip("fastembed")
    from proxmox_mcp.router import ToolRouter

    try:
        router = ToolRouter()
    except Exception as exc:
        if os.environ.get("CI") or os.environ.get("REQUIRE_ROUTER_EVAL"):
            raise
        pytest.skip(f"FastEmbed model unavailable offline: {exc}")

    tools = await mcp.list_tools()
    router.index([(t.name, (t.description or t.name)[:200]) for t in tools])

    hits = 0
    misses = []
    for query, expected in GOLDEN_QUERIES:
        results = router.search(query, top_k=TOP_K)
        if expected in results:
            hits += 1
        else:
            misses.append((query, expected, results))

    recall = hits / len(GOLDEN_QUERIES)
    assert recall >= MIN_RECALL, (
        f"Router Recall@{TOP_K} = {recall:.0%} ({hits}/{len(GOLDEN_QUERIES)}) "
        f"< {MIN_RECALL:.0%}; misses: {misses}"
    )
