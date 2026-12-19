"""Exercise the installed sandbox and protocol without logging chat content."""
import json
from pathlib import Path
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]


class MCPTest(unittest.TestCase):
    def setUp(self):
        self.proc = subprocess.Popen([str(ROOT / "wetrace-mcp")], stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.close_server)
        self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "test", "version": "1"}})
        self.proc.stdin.write('{"jsonrpc":"2.0","method":"notifications/initialized"}\n')

    def close_server(self):
        self.proc.stdin.close()
        self.proc.wait(timeout=5)
        self.proc.stdout.close()

    def request(self, method, params):
        data = {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
        self.proc.stdin.write(json.dumps(data) + "\n")
        self.proc.stdin.flush()
        return json.loads(self.proc.stdout.readline())

    def call(self, name, **args):
        response = self.request("tools/call", {"name": name, "arguments": args})
        self.assertIn("result", response.keys())
        self.assertFalse(response["result"]["isError"], name)
        return json.loads(response["result"]["content"][0]["text"])

    def test_guards(self):
        tools = self.request("tools/list", {})["result"]["tools"]
        self.assertEqual({t["name"] for t in tools}, {"status", "sessions", "contacts", "messages", "search", "stats"})
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools))
        for name, args in [("send", {}), ("export", {}), ("snapshot", {}), ("cache", {}),
                           ("sessions", {"path": "/tmp"}), ("messages", {}),
                           ("contacts", {"limit": True}), ("sessions", {"limit": 51})]:
            result = self.request("tools/call", {"name": name, "arguments": args})
            self.assertEqual(result["error"]["code"], -32602)

    def test_reads(self):
        self.assertTrue(self.call("status")["capabilities"]["sessions"])
        self.assertTrue(self.call("contacts", limit=1)["contacts"])
        sessions = self.call("sessions", limit=10)["sessions"]
        self.assertTrue(sessions)
        self.assertNotIn("summary", sessions[0].keys())
        talker = next(row["username"] for row in sessions if row["chat_type"] in ("private", "group"))
        self.assertTrue(self.call("messages", talker=talker, limit=1)["messages"])
        self.assertIn("summary", self.call("stats", talker=talker, max_messages=5).keys())
        self.assertIn("search", self.call("search", keyword="的", limit=1).keys())


if __name__ == "__main__":
    unittest.main()
