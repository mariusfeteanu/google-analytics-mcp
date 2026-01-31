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

import argparse
import asyncio
import os
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
import logging

from analytics_mcp.coordinator import mcp

# The following imports are necessary to register the tools with the `mcp`
# object, even though they are not directly used in this file.
# The `# noqa: F401` comment tells the linter to ignore the "unused import"
# warning.
from analytics_mcp.tools.admin import info  # noqa: F401
from analytics_mcp.tools.reporting import realtime  # noqa: F401
from analytics_mcp.tools.reporting import core  # noqa: F401


Transport = Literal["stdio", "tcp"]


LOG_LEVELS = ("DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL")


def _run_stdio() -> None:
    """Run the MCP server over stdio.

    This is a thin wrapper around FastMCP.run using the default stdio
    transport. It deliberately avoids creating or managing an asyncio event
    loop directly so that FastMCP can control the anyio/asyncio lifecycle
    internally.
    """

    mcp.run("stdio")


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


def run_server(transport: Transport | None = None, log_level: str | None = None) -> None:
    """Run the server using the given transport.

    Order of precedence for selecting the transport:

    1. Explicit ``transport`` argument (CLI flag or caller).
    2. ``ANALYTICS_MCP_TRANSPORT`` environment variable.
    3. Default to ``"tcp"``.
    """

    if transport is None:
        env_transport = os.getenv("ANALYTICS_MCP_TRANSPORT")
        if env_transport in ("stdio", "tcp"):
            transport = env_transport  # type: ignore[assignment]
        else:
            transport = "tcp"

    if log_level is None:
        log_level = os.getenv("ANALYTICS_MCP_LOG_LEVEL", "WARNING").upper()
    if log_level not in LOG_LEVELS:
        log_level = "WARNING"

    logging.basicConfig(level=getattr(logging, log_level))
    logging.getLogger(__name__).info(
        "Starting server with transport=%s log_level=%s", transport, log_level
    )

    if transport == "tcp":
        asyncio.run(_run_tcp())
    else:
        _run_stdio()


def _parse_args() -> tuple[Transport | None, str | None]:
    parser = argparse.ArgumentParser(description="Google Analytics MCP server")
    parser.add_argument(
        "--transport",
        choices=["stdio", "tcp"],
        help=(
            "Transport to use: 'tcp' (network JSON-RPC over TCP) or "
            "'stdio' (JSON-RPC over standard input/output). "
            "Defaults to TCP unless overridden by ANALYTICS_MCP_TRANSPORT."
        ),
    )
    parser.add_argument(
        "--log-level",
        choices=[level.lower() for level in LOG_LEVELS],
        help=(
            "Logging level for the analytics MCP server. "
            "Overrides ANALYTICS_MCP_LOG_LEVEL. Defaults to 'warning'."
        ),
    )
    args = parser.parse_args()
    return args.transport, (args.log_level.upper() if args.log_level else None)


def main() -> None:
    """Console entry point for the analytics MCP server."""

    env_path = Path(".env")
    if env_path.is_file():
        load_dotenv(env_path)

    transport, log_level = _parse_args()
    run_server(transport=transport, log_level=log_level)


if __name__ == "__main__":
    main()
