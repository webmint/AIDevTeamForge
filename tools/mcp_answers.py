#!/usr/bin/env python3
"""Start an MCP server once and see that it answers. For a release (`/release`, 5.8); not installed into projects.

    python3 tools/mcp_answers.py <server name> -- <command> [<argument> ...]

Prints the version it gives and its number of tools. Exit 1 when it does not answer within 90 seconds, or lacks a tool that
`.claude/templates/settings.template.json` allows under `mcp__<server name>__`.
"""
import json
import os
import subprocess
import sys
import threading

SETTINGS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".claude", "templates", "settings.template.json")
LIMIT = 90  # seconds


def ask(command):
    """(what the server says of itself, the names of its tools)."""
    server = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    timer = threading.Timer(LIMIT, server.kill)
    timer.start()

    def call(method, number=None, **params):
        message = {"jsonrpc": "2.0", "method": method, "params": params, **({"id": number} if number else {})}
        server.stdin.write(json.dumps(message) + "\n")
        server.stdin.flush()
        for line in server.stdout if number else ():
            answer = json.loads(line) if line.startswith("{") else {}
            if answer.get("id") == number:
                return answer["result"]
        if number:
            raise ValueError(f"no answer to {method}")

    try:
        info = call("initialize", 1, protocolVersion="2025-06-18", capabilities={}, clientInfo={"name": "release-check", "version": "1"})
        call("notifications/initialized")
        return info["serverInfo"], {tool["name"] for tool in call("tools/list", 2)["tools"]}
    finally:
        timer.cancel()
        server.stdin.close()
        try:
            server.wait(5)
        except subprocess.TimeoutExpired:
            server.kill()


def main(argv):
    if len(argv) < 3 or argv[1] != "--":
        print(__doc__, file=sys.stderr)
        return 2
    try:
        info, tools = ask(argv[2:])
    except (OSError, ValueError, KeyError) as error:
        print(f"{argv[0]}: does not answer: {error}")
        return 1
    with open(SETTINGS, encoding="utf-8") as handle:
        allowed = json.load(handle)["permissions"]["allow"]
    prefix = f"mcp__{argv[0]}__"
    missing = sorted(one[len(prefix):] for one in allowed if one.startswith(prefix) and one[len(prefix):] not in tools)
    print(f"{argv[0]}: version {info.get('version')}, {len(tools)} tools" + (f"; without {', '.join(missing)}" if missing else ""))
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
