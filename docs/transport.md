Analytics MCP transport configuration
====================================

Overview
--------

The Analytics MCP server can communicate with clients over two transports:

- Standard input/output (default)
- TCP socket with JSON-RPC 2.0 messages framed by newline characters

You select the transport with environment variables before starting the
`analytics-mcp` entrypoint.

Stdio transport
---------------

This is the default transport and matches the behaviour of earlier versions
of the server.

Usage:

.. code-block:: bash

   export ANALYTICS_MCP_TRANSPORT=stdio  # optional; this is the default
   analytics-mcp

In this mode the server reads JSON-RPC 2.0 requests from standard input and
writes responses to standard output. This is the mode used when the server is
run as a child process of an MCP-compatible client.

TCP transport
-------------

In TCP mode the server listens on a host and port and accepts a single client
connection per process. Requests and responses are JSON-RPC 2.0 messages,
each terminated by a newline character (``\n``).

Environment variables
~~~~~~~~~~~~~~~~~~~~~

- ``ANALYTICS_MCP_TRANSPORT``

  - ``stdio``: use standard input/output (default)
  - ``tcp``: enable the TCP listener

- ``ANALYTICS_MCP_HOST``

  - Optional; defaults to ``0.0.0.0``
  - Network interface the server binds to when running in TCP mode.

- ``ANALYTICS_MCP_PORT``

  - Optional; defaults to ``8765``
  - TCP port the server listens on in TCP mode.

Starting the server in TCP mode
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Example:

.. code-block:: bash

   export ANALYTICS_MCP_TRANSPORT=tcp
   export ANALYTICS_MCP_HOST=0.0.0.0
   export ANALYTICS_MCP_PORT=8765
   analytics-mcp

The server will start an asyncio-based TCP listener and wait for a single
client connection.

Connecting a client
~~~~~~~~~~~~~~~~~~~

Any TCP client that can send and receive newline-delimited JSON-RPC 2.0
messages can talk to the server. For example, using ``nc`` for a quick manual
test:

.. code-block:: bash

   nc 127.0.0.1 8765

Then type a single-line JSON-RPC request and press Enter, for example
requesting capabilities (the exact method name depends on your MCP client):

.. code-block:: json

   {"jsonrpc": "2.0", "id": 1, "method": "capabilities"}

Press Enter to send the request. The server will respond with a single JSON
object on one line.

Shutdown behaviour
~~~~~~~~~~~~~~~~~~

- When the TCP client disconnects, the server cancels the background MCP
  task and closes the connection.
- To stop the server from the command line, send an interrupt signal
  (for example, ``Ctrl+C`` in the terminal running ``analytics-mcp``).

