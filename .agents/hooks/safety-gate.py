#!/usr/bin/env python3
"""PreToolUse safety gate for Scan My Social Antigravity workflows.

Blocks destructive git operations, direct pushes to main, force pushes,
and automated PR merges or issue closures during agent execution.
"""

from __future__ import annotations

import json
import re
import shlex
import sys


def deny(reason: str) -> None:
    print(json.dumps({"decision": "deny", "reason": reason}))
    sys.exit(0)


def allow() -> None:
    print(json.dumps({"decision": "allow"}))
    sys.exit(0)


def split_commands(cmd: str) -> list[str]:
    """Split a shell command line into individual command segments."""
    return [part.strip() for part in re.split(r"(?:&&|\|\||;|\n)", cmd) if part.strip()]


def check_segment(segment: str) -> str | None:
    try:
        tokens = shlex.split(segment)
    except ValueError:
        tokens = segment.split()

    if not tokens:
        return None

    # Strip leading env var assignments like FOO=bar
    while tokens and "=" in tokens[0] and not tokens[0].startswith("-"):
        tokens.pop(0)
    if not tokens:
        return None

    binary = tokens[0].rsplit("/", 1)[-1]
    args = tokens[1:]

    if binary == "git" and args:
        sub = args[0]
        rest = args[1:]
        if sub == "push":
            if any(a in ("-f", "--force", "--force-with-lease") or a.startswith("--force=") for a in rest):
                return "Force-pushing is blocked by Scan My Social safety policy."
            for arg in rest:
                if arg in ("main", "master") or arg.endswith(":main") or arg.endswith(":master"):
                    return "Direct pushes to main/master are blocked; push an agent/issue-<n>-<slug> branch and open a PR."
        elif sub == "reset" and "--hard" in rest:
            return "git reset --hard is blocked to prevent discarding uncommitted work."
        elif sub == "clean" and any(a.startswith("-") and "f" in a for a in rest):
            return "git clean -f is blocked to prevent deleting untracked workspace files."

    if binary == "gh" and len(args) >= 2:
        pair = (args[0], args[1])
        if pair == ("pr", "merge"):
            return "Automated PR merging is blocked; PRs require human review and merge."
        if pair == ("issue", "close"):
            return "Direct issue closing is blocked; link PR with 'Closes #<issue>' instead."

    return None


def main() -> None:
    raw = sys.stdin.read().strip()
    if not raw:
        allow()
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError:
        allow()

    tool_call = payload.get("toolCall") or {}
    if tool_call.get("name") != "run_command":
        allow()

    cmd = (tool_call.get("args") or {}).get("CommandLine") or ""
    for segment in split_commands(cmd):
        reason = check_segment(segment)
        if reason:
            deny(reason)

    allow()


if __name__ == "__main__":
    main()
