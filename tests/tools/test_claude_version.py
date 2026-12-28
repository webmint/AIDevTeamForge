"""tools/claude-version.sh with a `claude` of its own on the PATH."""
import os
import re
import subprocess
import tempfile
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SCRIPT = os.path.join(REPO, "tools", "claude-version.sh")


def read(*parts):
    with open(os.path.join(REPO, *parts), encoding="utf-8") as handle:
        return handle.read()


class ClaudeVersion(unittest.TestCase):
    def said(self, body):
        with tempfile.TemporaryDirectory() as folder:
            if body is not None:
                path = os.path.join(folder, "claude")
                with open(path, "w", encoding="utf-8") as handle:
                    handle.write("#!/bin/sh\n" + body)
                os.chmod(path, 0o755)
            done = subprocess.run(["/bin/bash", SCRIPT], capture_output=True, text=True, timeout=30, env={"PATH": folder + ":/usr/bin:/bin"})
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return done.stdout

    def test_an_older_version_is_named(self):
        for version in ("2.1.351", "2.1.99", "2.0.400", "1.9.900"):
            self.assertIn("Claude Code %s is older than 2.1.352" % version, self.said('echo "%s (Claude Code)"' % version))

    def test_silent_when_new_enough_or_unknown(self):
        for body in ('echo "2.1.352 (Claude Code)"', 'echo "2.1.1000 (Claude Code)"', 'echo "2.2.0"', 'echo "3.0.0"', "echo hello", "exit 1", None):
            self.assertEqual(self.said(body), "", body)

    def test_the_documents_state_the_same_version(self):
        minimum = re.search(r"^MINIMUM=(\S+)", read("tools", "claude-version.sh"), re.M).group(1)
        self.assertIn("Claude Code %s or newer" % minimum, read("README.md"))
        self.assertIn("Claude Code %s or newer" % minimum, read("docs", "install-update-files.md"))


if __name__ == "__main__":
    unittest.main()
