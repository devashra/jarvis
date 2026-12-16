"""Verifica todos os servidores MCP de .mcp.json (inicialização, ferramentas, chamada real).

Uso: uv run python scripts/check_mcp_servers.py
"""

import asyncio
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(name, cmd, args, call=None):
    params = StdioServerParameters(
        command=cmd,
        args=args,
        cwd=str(__import__("pathlib").Path(__file__).resolve().parent.parent),
        env=dict(__import__("os").environ),
    )
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as s:
            await s.initialize()
            tools = [t.name for t in (await s.list_tools()).tools]
            res = None
            if call:
                out = await s.call_tool(call[0], call[1])
                res = (out.content[0].text if out.content else "")[:160]
            print(f"OK {name}: {len(tools)} tools {tools[:6]} | call={res}")


async def main():
    cfg = json.load(open(str(__import__("pathlib").Path(__file__).resolve().parent.parent / ".mcp.json")))["mcpServers"]
    calls = {
        "jarvis-media": ("probe_media", {"path": "assets/test/synthetic_16x9.mp4"}),
        "filesystem": ("list_allowed_directories", {}),
        "git": ("git_status", {"repo_path": str(__import__("pathlib").Path(__file__).resolve().parent.parent)}),
    }
    for n, c in cfg.items():
        try:
            await asyncio.wait_for(check(n, c["command"], c["args"], calls.get(n)), 180)
        except Exception as e:
            print("FAIL", n, repr(getattr(e, "exceptions", [e])[0])[:400])


asyncio.run(main())
