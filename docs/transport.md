Analytics MCP transport configuration
====================================

Overview
--------

The Analytics MCP server can communicate with clients over two transports:

- TCP socket with JSON-RPC 2.0 messages framed by newline characters
- Standard input/output

You select the transport with a CLI flag or environment variables before
starting the `analytics-mcp` entrypoint.

TCP transport (default)
-----------------------

When no explicit transport is provided, the server defaults to TCP mode.

Usage (default TCP):

```
uv run analytics-mcp
```

Or explicitly:

```
uv run analytics-mcp --transport tcp
```

In this mode the server listens on a TCP port and accepts a single client
connection per process. Requests and responses are JSON-RPC 2.0 messages,
each terminated by a newline character (`\n`).

Stdio transport
---------------

This mode matches the behaviour of earlier versions of the server.

Usage:

```
uv run analytics-mcp --transport stdio
```

In this mode the server reads JSON-RPC 2.0 requests from standard input and
writes responses to standard output. This is the mode used when the server is
run as a child process of an MCP-compatible client.

Each line sent to the server must be a complete JSON-RPC 2.0 request that
matches the MCP protocol. A typical manual interaction in stdio mode looks
like this:

1. Send an ``initialize`` request with the required ``protocolVersion``,
   ``capabilities`` and ``clientInfo`` fields.
2. After you receive the response, send ``tools/list`` or ``tools/call``
   requests.

For example, you can perform a full round-trip test as follows:

1. Start the server in stdio mode with info-level logging:

   ```
   uv run analytics-mcp --transport stdio --log-level info
   ```

2. In the same terminal, send an ``initialize`` request on a single line:

   ```
   {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"manual-tester","version":"0.0.1"}}}
   ```

3. After you see a successful JSON-RPC response for ``id":1``, send a
   ``tools/list`` request to list available tools:

   ```
   {"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}
   ```

4. To call a specific tool, use a ``tools/call`` request. For example, to
   retrieve account summaries (which include properties) using the
   ``get_account_summaries`` tool, send:

   ```
   {"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"get_account_summaries","arguments":{}}}
   ```

If a line contains invalid JSON, a method name that does not correspond to a
known MCP request (such as a bare ``"capabilities"`` method), or a request
that is sent before ``initialize`` has completed or without the required
``clientInfo`` field, the server will return a JSON-RPC error response and
log a validation error. This is expected behaviour when sending ad-hoc test
messages by hand.

Environment variables
~~~~~~~~~~~~~~~~~~~~~

- ``ANALYTICS_MCP_TRANSPORT``

  - ``tcp``: enable the TCP listener (default if unset)
  - ``stdio``: use standard input/output

- ``ANALYTICS_MCP_HOST``

  - Optional; defaults to ``0.0.0.0``
  - Network interface the server binds to when running in TCP mode.
  - ``0.0.0.0`` means "listen on all IPv4 interfaces" inside the container
    or host. In Docker, this is usually what you want so other containers on
    the same Docker network can reach the service. External exposure is still
    controlled by Docker port publishing (for example, ``-p 8765:8765``) and
    network configuration.

- ``ANALYTICS_MCP_PORT``

  - Optional; defaults to ``8765``
  - TCP port the server listens on in TCP mode.

- ``ANALYTICS_MCP_LOG_LEVEL``

  - Optional; defaults to ``WARNING``
  - Controls the root logging level for the server.
  - Valid values are ``DEBUG``, ``INFO``, ``WARNING``, ``ERROR``,
    and ``CRITICAL``.

Logging configuration
~~~~~~~~~~~~~~~~~~~~~

You can control logging either via the CLI or environment variables.

- To get more insight into what the server is doing (for example, when it
  creates Google Analytics credentials or API clients), use:

  ```
  uv run analytics-mcp --log-level info
  ```

- Or via environment variables:

  ```
  export ANALYTICS_MCP_LOG_LEVEL=INFO
  uv run analytics-mcp
  ```

The initial log line will report the effective transport and log level, and
at ``INFO`` level you'll also see messages when credentials and Google
Analytics API clients are created.

Starting the server in TCP mode
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Since TCP is the default, the simplest way to start in TCP mode is:

```
uv run analytics-mcp
```

You can also configure host and port via environment variables:

```
export ANALYTICS_MCP_HOST=0.0.0.0
export ANALYTICS_MCP_PORT=8765
uv run analytics-mcp
```

The server will start an asyncio-based TCP listener and wait for a single
client connection.

Connecting a client
~~~~~~~~~~~~~~~~~~~

Any TCP client that can send and receive newline-delimited JSON-RPC 2.0
messages can talk to the server. For example, using `nc` for a quick manual
test:

```
nc 127.0.0.1 8765
```

Then type a single-line JSON-RPC request and press Enter. For example, to
list available tools you can use a MCP-standard ``tools/list`` request:

```
{"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}}
```

Press Enter to send the request. The server will respond with a single JSON
object on one line. Requests that do not match a known MCP method or have
missing/incorrect ``params`` will result in a JSON-RPC error response
indicating invalid request parameters.

Shutdown behaviour
~~~~~~~~~~~~~~~~~~

- When the TCP client disconnects, the server cancels the background MCP
  task and closes the connection.
- To stop the server from the command line, send an interrupt signal
  (for example, ``Ctrl+C`` in the terminal running ``analytics-mcp``).
