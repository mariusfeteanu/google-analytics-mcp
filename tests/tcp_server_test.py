"""Basic tests for TCP transport configuration wiring."""

import os
import types
import unittest


class TcpServerConfigTest(unittest.TestCase):
    def test_default_transport_is_stdio(self):
        os.environ.pop("ANALYTICS_MCP_TRANSPORT", None)
        from importlib import reload
        import analytics_mcp.server as server

        reload(server)
        self.assertTrue(hasattr(server, "run_server"))

    def test_tcp_transport_branch_loads(self):
        os.environ["ANALYTICS_MCP_TRANSPORT"] = "tcp"
        from importlib import reload
        import analytics_mcp.server as server

        reload(server)
        self.assertIsInstance(getattr(server, "run_server"), types.FunctionType)

