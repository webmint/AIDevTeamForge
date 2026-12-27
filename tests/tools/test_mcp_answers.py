"""tools/mcp_answers.py against a small server of its own."""
import os
import subprocess
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SERVER = """
import json, sys
print("starting")
sys.stdout.flush()
for line in sys.stdin:
    one = json.loads(line)
    if "id" in one:
        result = {"serverInfo": {"version": "1.2.3"}} if one["method"] == "initialize" else {"tools": [{"name": name} for name in %r]}
        print(json.dumps({"jsonrpc": "2.0", "id": one["id"], "result": result}), flush=True)
"""


class McpAnswers(unittest.TestCase):
    def run_it(self, code):
        done = subprocess.run([sys.executable, "-B", os.path.join(REPO, "tools", "mcp_answers.py"), "context7", "--", sys.executable, "-c", code],
                              capture_output=True, text=True, timeout=60)
        return done.returncode, done.stdout

    def test_it_answers(self):
        self.assertEqual(self.run_it(SERVER % (["query-docs", "resolve-library-id", "new"],)), (0, "context7: version 1.2.3, 3 tools\n"))

    def test_an_allowed_tool_is_gone(self):
        self.assertEqual(self.run_it(SERVER % (["query-docs"],)), (1, "context7: version 1.2.3, 1 tools; without resolve-library-id\n"))

    def test_no_answer(self):
        code, out = self.run_it("pass")
        self.assertEqual((code, "does not answer" in out), (1, True), out)


if __name__ == "__main__":
    unittest.main()
