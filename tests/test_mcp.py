"""Executa o servidor MCP de mídia do JARVIS via protocolo real (stdio) com o cliente oficial."""

import asyncio
import os
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from .conftest import ASSETS, ROOT, need


@need(ASSETS / "synthetic_16x9.mp4")
def test_media_mcp_server_over_stdio():
    async def go():
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "jarvis.mcp_servers.media_server"], cwd=str(ROOT), env=dict(os.environ)
        )
        async with stdio_client(params) as (r, w), ClientSession(r, w) as s:
            await s.initialize()
            tools = {t.name for t in (await s.list_tools()).tools}
            assert {"probe_media", "detect_scenes", "transcribe_audio"} <= tools
            res = await s.call_tool("probe_media", {"path": "assets/test/synthetic_16x9.mp4"})
            assert '"duration"' in res.content[0].text
            # Acesso fora da pasta permitida deve ser recusado (erro de ferramenta).
            try:
                bad = await s.call_tool("probe_media", {"path": "../../etc/passwd"})
                refused = bad.is_error
            except Exception:  # noqa: BLE001 - mcp 2.x pode lançar MCPError
                refused = True
            assert refused

    asyncio.run(asyncio.wait_for(go(), 120))
