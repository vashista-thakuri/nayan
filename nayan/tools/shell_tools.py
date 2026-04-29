"""Shell execution tool — run system commands with safety guards.

Commands are executed with a timeout and output is captured.
Potentially destructive commands require the user to pass confirm=True.
"""

from __future__ import annotations

import subprocess
import shlex

from langchain_core.tools import tool

from nayan.observability.logging import get_logger

log = get_logger(__name__)

# Commands that are always safe to run
_SAFE_PREFIXES = (
    "ls", "cat", "head", "tail", "wc", "grep", "find", "which",
    "echo", "date", "pwd", "whoami", "uname", "df", "du",
    "python --version", "node --version", "npm --version",
    "git status", "git log", "git diff", "git branch",
    "pip list", "pip show", "brew list",
)

# Commands that should never be run
_BLOCKED = ("rm -rf /", "sudo rm", "mkfs", "dd if=", ":(){", "fork bomb")


def _is_dangerous(cmd: str) -> bool:
    """Check if a command could be destructive."""
    cmd_lower = cmd.lower().strip()
    if any(blocked in cmd_lower for blocked in _BLOCKED):
        return True
    # Flag if it doesn't start with a safe prefix
    return not any(cmd_lower.startswith(prefix) for prefix in _SAFE_PREFIXES)


@tool
def run_shell_command(command: str, timeout: int = 30, confirm: bool = False) -> str:
    """Execute a shell command and return its output.

    Args:
        command: The shell command to run.
        timeout: Max execution time in seconds (default 30, max 120).
        confirm: Set to True to run potentially destructive commands.
    """
    if not command.strip():
        return "❌ Empty command."

    timeout = min(timeout, 120)

    # Safety check
    if _is_dangerous(command) and not confirm:
        return (
            f"⚠️ This command may be destructive: `{command}`\n\n"
            "Call again with `confirm=True` to execute it, or use a safer alternative."
        )

    try:
        log.info("shell_exec", command=command[:100], timeout=timeout)
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout,
            cwd=str(__import__("pathlib").Path.home()),
        )

        output = ""
        if result.stdout:
            output += result.stdout
        if result.stderr:
            output += ("\n--- stderr ---\n" + result.stderr) if output else result.stderr

        if not output:
            output = f"(no output, exit code: {result.returncode})"

        # Truncate very long output
        if len(output) > 5000:
            output = output[:5000] + f"\n\n... (truncated, {len(output)} total chars)"

        status = "✅" if result.returncode == 0 else f"⚠️ Exit code: {result.returncode}"
        return f"{status}\n```\n{output}\n```"

    except subprocess.TimeoutExpired:
        return f"⏱️ Command timed out after {timeout}s: `{command}`"
    except Exception as e:
        return f"❌ Execution failed: {e}"


TOOLS = [run_shell_command]
