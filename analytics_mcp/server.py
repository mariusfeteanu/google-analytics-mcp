#!/usr/bin/env python

# Copyright 2025 Google LLC All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Entry point for the Google Analytics MCP server."""

import asyncio
import os
from typing import Literal

from analytics_mcp.coordinator import mcp

# The following imports are necessary to register the tools with the `mcp`
# object, even though they are not directly used in this file.
# The `# noqa: F401` comment tells the linter to ignore the "unused import"
# warning.
from analytics_mcp.tools.admin import info  # noqa: F401
from analytics_mcp.tools.reporting import realtime  # noqa: F401
from analytics_mcp.tools.reporting import core  # noqa: F401


Transport = Literal["stdio", "tcp"]


async def _run_stdio() -> None:
    mcp.run()


async def _run_tcp() -> None:
    host = os.getenv("ANALYTICS_MCP_HOST", "0.0.0.0")
    port_str = os.getenv("ANALYTICS_MCP_PORT", "8765")
    port = int(port_str)

    request_queue: asyncio.Queue[str] = asyncio.Queue()
    response_queue: asyncio.Queue[str] = asyncio.Queue()

    async def mcp_worker() -> None:
        async def reader() -> str:
            return await request_queue.get()

        async def writer(message: str) -> None:
            await response_queue.put(message)

        await mcp.run_with_streams(reader, writer)

    async def handle_client(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        mcp_task = asyncio.create_task(mcp_worker())
        try:
            while not reader.at_eof():
                data = await reader.readline()
                if not data:
                    break
                await request_queue.put(data.decode())
                response = await response_queue.get()
                writer.write(response.encode())
                await writer.drain()
        finally:
            mcp_task.cancel()
            writer.close()
            await writer.wait_closed()

    server = await asyncio.start_server(handle_client, host=host, port=port)
    async with server:
        await server.serve_forever()


def run_server() -> None:
    transport: Transport = os.getenv("ANALYTICS_MCP_TRANSPORT", "stdio")  # type: ignore[assignment]
    if transport == "tcp":
        asyncio.run(_run_tcp())
    else:
        asyncio.run(_run_stdio())


if __name__ == "__main__":
    run_server()
