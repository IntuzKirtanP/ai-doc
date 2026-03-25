#!/usr/bin/env python3
"""
MCP Server for Doc Agent.
Tools: connect_repo, list_connections, generate_docs, get_pending_updates, apply_doc_update, reject_doc_update, get_doc.
Run from doc-agent root: PYTHONPATH=. python -m mcp_server
"""

import asyncio
import json
import os
import sys
from pathlib import Path

# Ensure backend is importable
_root = Path(__file__).resolve().parents[1]
if str(_root) not in sys.path:
    sys.path.insert(0, str(_root))

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool
from typing import Any, Sequence


app = Server("doc-agent")


def _api_base() -> str:
    return os.environ.get("DOC_AGENT_API_URL", "http://127.0.0.1:8000")


async def _call_api(method: str, path: str, json_body: Any = None) -> dict:
    try:
        import httpx
        async with httpx.AsyncClient(timeout=60.0) as client:
            if method == "GET":
                r = await client.get(_api_base() + path)
            elif method == "POST" and json_body is not None:
                r = await client.post(_api_base() + path, json=json_body)
            elif method == "POST":
                r = await client.post(_api_base() + path)
            else:
                return {"success": False, "error": "Unsupported method"}
            return r.json() if r.headers.get("content-type", "").startswith("application/json") else {"text": r.text}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="connect_repo",
            description="Register a repository connection. provider: github|gitlab|bitbucket|azure_devops. token_ref: optional env var name for PAT.",
            inputSchema={
                "type": "object",
                "properties": {
                    "provider": {"type": "string", "description": "Git provider", "enum": ["github", "gitlab", "bitbucket", "azure_devops"]},
                    "repo_url": {"type": "string", "description": "Clone URL of the repo"},
                    "branch": {"type": "string", "description": "Branch to track", "default": "main"},
                    "token_ref": {"type": "string", "description": "Optional env var name for token"},
                },
                "required": ["provider", "repo_url"],
            },
        ),
        Tool(
            name="list_connections",
            description="List all connected repositories.",
            inputSchema={"type": "object", "properties": {}, "required": []},
        ),
        Tool(
            name="sync_repo",
            description="Clone or update the repo for a connection (idempotent).",
            inputSchema={
                "type": "object",
                "properties": {"connection_id": {"type": "string", "description": "Connection ID"}},
                "required": ["connection_id"],
            },
        ),
        Tool(
            name="scan_modules",
            description="Run module discovery on the cloned repo and save module map.",
            inputSchema={
                "type": "object",
                "properties": {"connection_id": {"type": "string"}},
                "required": ["connection_id"],
            },
        ),
        Tool(
            name="generate_docs",
            description="Generate documentation for all scanned modules (developer + client). Run sync and scan first.",
            inputSchema={
                "type": "object",
                "properties": {"connection_id": {"type": "string"}},
                "required": ["connection_id"],
            },
        ),
        Tool(
            name="get_pending_updates",
            description="List pending doc update suggestions for review.",
            inputSchema={
                "type": "object",
                "properties": {"connection_id": {"type": "string"}},
                "required": ["connection_id"],
            },
        ),
        Tool(
            name="apply_doc_update",
            description="Apply a pending doc update suggestion by ID.",
            inputSchema={
                "type": "object",
                "properties": {
                    "connection_id": {"type": "string"},
                    "update_id": {"type": "string"},
                },
                "required": ["connection_id", "update_id"],
            },
        ),
        Tool(
            name="reject_doc_update",
            description="Reject a pending doc update suggestion.",
            inputSchema={
                "type": "object",
                "properties": {
                    "connection_id": {"type": "string"},
                    "update_id": {"type": "string"},
                },
                "required": ["connection_id", "update_id"],
            },
        ),
        Tool(
            name="get_doc",
            description="Get doc content for a module. variant: developer|client.",
            inputSchema={
                "type": "object",
                "properties": {
                    "connection_id": {"type": "string"},
                    "module_id": {"type": "string"},
                    "variant": {"type": "string", "enum": ["developer", "client"], "default": "developer"},
                },
                "required": ["connection_id", "module_id"],
            },
        ),
        Tool(
            name="check_updates",
            description="Run change detection and create pending doc suggestions (after push).",
            inputSchema={
                "type": "object",
                "properties": {
                    "connection_id": {"type": "string"},
                    "old_commit": {"type": "string"},
                    "new_commit": {"type": "string"},
                },
                "required": ["connection_id"],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: Any) -> Sequence[TextContent]:
    try:
        if name == "connect_repo":
            body = {"provider": arguments["provider"], "repo_url": arguments["repo_url"]}
            body["branch"] = arguments.get("branch", "main")
            if arguments.get("token_ref"):
                body["token_ref"] = arguments["token_ref"]
            out = await _call_api("POST", "/connections", json_body=body)
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        if name == "list_connections":
            out = await _call_api("GET", "/connections")
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        if name == "sync_repo":
            cid = arguments["connection_id"]
            out = await _call_api("POST", f"/connections/{cid}/sync")
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        if name == "scan_modules":
            cid = arguments["connection_id"]
            out = await _call_api("POST", f"/connections/{cid}/scan")
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        if name == "generate_docs":
            cid = arguments["connection_id"]
            out = await _call_api("POST", f"/connections/{cid}/generate-docs")
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        if name == "get_pending_updates":
            cid = arguments["connection_id"]
            out = await _call_api("GET", f"/connections/{cid}/pending-updates")
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        if name == "apply_doc_update":
            cid, uid = arguments["connection_id"], arguments["update_id"]
            out = await _call_api("POST", f"/connections/{cid}/pending-updates/{uid}/apply")
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        if name == "reject_doc_update":
            cid, uid = arguments["connection_id"], arguments["update_id"]
            out = await _call_api("POST", f"/connections/{cid}/pending-updates/{uid}/reject")
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        if name == "get_doc":
            cid, mid = arguments["connection_id"], arguments["module_id"]
            variant = arguments.get("variant", "developer")
            out = await _call_api("GET", f"/connections/{cid}/docs/{mid}?variant={variant}")
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        if name == "check_updates":
            cid = arguments["connection_id"]
            path = f"/connections/{cid}/check-updates?"
            if arguments.get("old_commit"):
                path += f"old_commit={arguments['old_commit']}&"
            if arguments.get("new_commit"):
                path += f"new_commit={arguments['new_commit']}"
            out = await _call_api("POST", path.rstrip("?"))
            return [TextContent(type="text", text=json.dumps(out, indent=2))]
        return [TextContent(type="text", text=json.dumps({"error": f"Unknown tool: {name}"}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"success": False, "error": str(e)}))]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await app.run(read_stream, write_stream, app.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
